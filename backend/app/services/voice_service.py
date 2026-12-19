"""
Voice processing service.
Handles speech-to-text (Whisper) and text-to-speech (ElevenLabs).
"""
import asyncio
import hashlib
import logging
import uuid
from pathlib import Path
from typing import Optional, Tuple

from app import config
from app.utils.audio import normalize_audio, probe_duration
from app.utils.errors import UpstreamServiceError
from app.utils.metrics import observe_upstream

logger = logging.getLogger(__name__)


class SpeechToTextService:
    """Converts audio files to text using the OpenAI Whisper API."""

    def __init__(self, openai_api_key: str, model: str = "whisper-1"):
        self.openai_api_key = openai_api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        """Lazy-load the async OpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
            except ImportError as exc:
                raise ImportError("openai package not installed") from exc
            self._client = AsyncOpenAI(
                api_key=self.openai_api_key,
                max_retries=config.LLM_MAX_RETRIES,
                timeout=config.UPSTREAM_TIMEOUT_SECONDS,
            )
        return self._client

    async def transcribe_audio(
        self, file_path: Path, language: Optional[str] = None
    ) -> Tuple[str, str, float]:
        """Transcribe audio, auto-detecting language unless one is supplied."""
        normalized_path = file_path
        created_normalized = False
        try:
            size = await asyncio.to_thread(lambda: file_path.stat().st_size)
            if size > config.STT_MAX_SIZE_BYTES:
                raise ValueError(
                    f"Audio file too large. Maximum size: "
                    f"{config.STT_MAX_SIZE_BYTES // (1024 * 1024)}MB"
                )

            duration = await probe_duration(file_path)
            if duration > config.STT_MAX_DURATION_SECONDS:
                raise ValueError(
                    f"Audio is too long. Maximum duration: "
                    f"{config.STT_MAX_DURATION_SECONDS} seconds"
                )

            normalized_path = await normalize_audio(file_path)
            created_normalized = normalized_path != file_path
            if not duration:
                duration = await probe_duration(normalized_path)

            forced_language = language or config.STT_LANGUAGE or None
            kwargs = {"language": forced_language} if forced_language else {}

            audio_bytes = await asyncio.to_thread(normalized_path.read_bytes)
            try:
                async with observe_upstream("openai", "whisper_transcription"):
                    response = await self.client.audio.transcriptions.create(
                        model=self.model,
                        file=(normalized_path.name, audio_bytes),
                        response_format="verbose_json",
                        **kwargs,
                    )
            except Exception as exc:
                logger.error("Whisper transcription failed: %s", exc)
                raise UpstreamServiceError(
                    "Speech-to-text provider failed. Please retry shortly.",
                    service="whisper",
                    status_code=503,
                ) from exc

            text = response.text
            detected_language = getattr(response, "language", None) or forced_language or "unknown"
            response_duration = getattr(response, "duration", None)
            logger.info("Transcribed %s characters", len(text))
            return text, detected_language, float(response_duration or duration or 0.0)

        except (ValueError, UpstreamServiceError):
            raise
        except Exception as exc:
            logger.error("Error transcribing audio: %s", exc)
            raise UpstreamServiceError(
                "Speech-to-text provider failed. Please retry shortly.",
                service="whisper",
                status_code=503,
            ) from exc
        finally:
            if created_normalized:
                await asyncio.to_thread(normalized_path.unlink, True)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    @staticmethod
    def _get_audio_duration(file_path: Path) -> float:
        from app.utils.audio import probe_duration_sync

        return probe_duration_sync(file_path)

    @staticmethod
    def validate_audio_file(file_path: Path, max_size: int = 25 * 1024 * 1024) -> bool:
        if not file_path.exists():
            return False
        file_size = file_path.stat().st_size
        if file_size > max_size:
            logger.warning("Audio file too large: %s bytes", file_size)
            return False
        return True


class TextToSpeechService:
    """Converts text to speech using the ElevenLabs API with a local cache."""

    def __init__(
        self,
        api_key: str,
        voice_id: str = "21m00Tcm4TlvDq8ikWAM",
        model: str = None,
    ):
        self.api_key = api_key
        self.voice_id = voice_id
        self.model = model or config.ELEVENLABS_MODEL

    def _cache_path(self, text: str, output_path: Path, language: Optional[str]) -> Path:
        digest = hashlib.sha256(
            f"{self.voice_id}:{self.model}:{language or ''}:{text}".encode("utf-8")
        ).hexdigest()[:32]
        return output_path.parent / f"tts_{digest}.mp3"

    async def _request_audio(self, text: str, language: Optional[str]) -> bytes:
        import httpx

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        data = {
            "text": text,
            "model_id": self.model,
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
        }
        try:
            async with observe_upstream("elevenlabs", "text_to_speech"):
                async with httpx.AsyncClient(timeout=config.TTS_TIMEOUT_SECONDS) as client:
                    response = await client.post(url, json=data, headers=headers)
        except httpx.TimeoutException as exc:
            raise UpstreamServiceError(
                "Text-to-speech timed out. Please retry.",
                service="elevenlabs",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(
                "Text-to-speech provider is unreachable. Please retry shortly.",
                service="elevenlabs",
                status_code=503,
            ) from exc

        if response.status_code == 429:
            raise UpstreamServiceError(
                "Text-to-speech quota exceeded. Please try again later.",
                service="elevenlabs",
                status_code=429,
            )
        if response.status_code in {401, 403}:
            logger.error("ElevenLabs rejected the configured credentials")
            raise UpstreamServiceError(
                "Text-to-speech is not configured correctly.",
                service="elevenlabs",
                status_code=503,
            )
        if response.status_code != 200:
            logger.error("ElevenLabs API error: %s", response.status_code)
            raise UpstreamServiceError(
                "Text-to-speech provider failed. Please retry shortly.",
                service="elevenlabs",
                status_code=503,
            )
        return response.content

    async def synthesize_speech(
        self,
        text: str,
        output_path: Path,
        language: Optional[str] = None,
    ) -> Tuple[Path, float]:
        """Synthesize text, reusing a hash-named cached clip when available."""
        try:
            await asyncio.to_thread(lambda: output_path.parent.mkdir(parents=True, exist_ok=True))
            if not self.api_key:
                raise UpstreamServiceError(
                    "Text-to-speech is not configured.", service="elevenlabs", status_code=503
                )

            target = (
                self._cache_path(text, output_path, language)
                if config.TTS_CACHE_ENABLED
                else output_path
            )
            if target.exists() and target.stat().st_size > 0:
                duration = await probe_duration(target)
                logger.info("TTS cache hit (%s chars)", len(text))
                return target, duration

            logger.info("Synthesizing speech (%s characters)", len(text))
            audio_bytes = await self._request_audio(text, language)

            tmp_path = output_path.parent / f".tmp_{uuid.uuid4().hex}.mp3"
            try:
                await asyncio.to_thread(tmp_path.write_bytes, audio_bytes)
                await asyncio.to_thread(tmp_path.replace, target)
            finally:
                if tmp_path.exists():
                    tmp_path.unlink(missing_ok=True)

            duration = await probe_duration(target)
            logger.info("Synthesized %s bytes of speech", len(audio_bytes))
            return target, duration

        except UpstreamServiceError:
            raise
        except Exception as exc:
            logger.error("Error synthesizing speech: %s", exc)
            raise UpstreamServiceError(
                "Text-to-speech provider failed. Please retry shortly.",
                service="elevenlabs",
                status_code=503,
            ) from exc

    @staticmethod
    def _get_audio_duration(file_path: Path) -> float:
        from app.utils.audio import probe_duration_sync

        return probe_duration_sync(file_path)

    @staticmethod
    def validate_text(text: str, max_length: int = 2000) -> bool:
        if not text or not text.strip():
            return False
        if len(text) > max_length:
            logger.warning("Text too long: %s characters", len(text))
            return False
        return True
