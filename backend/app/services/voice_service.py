"""
Voice processing service.
Handles speech-to-text and text-to-speech conversions.
"""
import asyncio
import logging
from pathlib import Path
from typing import Tuple

from app import config
from app.utils.errors import UpstreamServiceError

logger = logging.getLogger(__name__)


class SpeechToTextService:
    """
    Converts audio files to text using OpenAI Whisper API.
    """

    def __init__(self, openai_api_key: str, model: str = "whisper-1"):
        """
        Initialize speech-to-text service.
        
        Args:
            openai_api_key: OpenAI API key
            model: Whisper model name
        """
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

    async def transcribe_audio(self, file_path: Path) -> Tuple[str, str, float]:
        """
        Transcribe audio file to text.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Tuple of (text, language, duration)
        """
        try:
            logger.info(f"Transcribing audio: {file_path}")

            # Read off the event loop, then transcribe without forcing a language
            # so Whisper can auto-detect.
            audio_bytes = await asyncio.to_thread(file_path.read_bytes)
            try:
                response = await self.client.audio.transcriptions.create(
                    model=self.model,
                    file=(file_path.name, audio_bytes),
                    response_format="verbose_json",
                )
            except Exception as exc:
                logger.error(f"Error transcribing audio: {exc}")
                raise UpstreamServiceError(
                    "Speech-to-text provider failed. Please retry shortly.",
                    service="whisper",
                    status_code=503,
                ) from exc

            text = response.text
            language = getattr(response, "language", None) or "unknown"
            duration = getattr(response, "duration", None)
            if duration is None:
                duration = await asyncio.to_thread(self._get_audio_duration, file_path)

            logger.info(f"Successfully transcribed audio: {len(text)} characters")
            return text, language, float(duration or 0.0)

        except UpstreamServiceError:
            raise
        except Exception as e:
            logger.error(f"Error transcribing audio: {str(e)}")
            raise

    async def close(self) -> None:
        """Release the underlying OpenAI/HTTP client."""
        if self._client is not None:
            await self._client.close()
            self._client = None

    @staticmethod
    def _get_audio_duration(file_path: Path) -> float:
        """
        Get duration of audio file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            import librosa
            y, sr = librosa.load(file_path)
            duration = librosa.get_duration(y=y, sr=sr)
            return float(duration)
        except Exception:
            logger.warning("Could not determine audio duration")
            return 0.0

    @staticmethod
    def validate_audio_file(file_path: Path, max_size: int = 25 * 1024 * 1024) -> bool:
        """
        Validate audio file.
        Whisper API supports files up to 25MB.
        
        Args:
            file_path: Path to audio file
            max_size: Maximum file size in bytes
            
        Returns:
            True if valid, False otherwise
        """
        if not file_path.exists():
            return False

        file_size = file_path.stat().st_size
        if file_size > max_size:
            logger.warning(f"Audio file too large: {file_size} bytes")
            return False

        return True


class TextToSpeechService:
    """
    Converts text to speech using ElevenLabs API.
    Alternatively, can use other TTS services.
    """

    def __init__(
        self,
        api_key: str,
        voice_id: str = "21m00Tcm4TlvDq8ikWAM",
        model: str = None,
    ):
        """
        Initialize text-to-speech service.
        
        Args:
            api_key: ElevenLabs API key
            voice_id: Voice ID to use (default: Rachel)
            model: ElevenLabs model id (defaults to multilingual v2)
        """
        self.api_key = api_key
        self.voice_id = voice_id
        self.model = model or config.ELEVENLABS_MODEL

    async def synthesize_speech(self, text: str, output_path: Path) -> Tuple[Path, float]:
        """
        Convert text to speech and save to file.
        
        Args:
            text: Text to convert
            output_path: Path to save audio file
            
        Returns:
            Tuple of (file_path, duration)
        """
        try:
            logger.info(f"Synthesizing speech: {len(text)} characters")

            import httpx

            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            headers = {
                "xi-api-key": self.api_key,
                "Content-Type": "application/json",
            }
            data = {
                "text": text,
                "model_id": self.model,
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75,
                },
            }

            async with httpx.AsyncClient(timeout=config.UPSTREAM_TIMEOUT_SECONDS) as client:
                response = await client.post(url, json=data, headers=headers)

            if response.status_code != 200:
                logger.error("ElevenLabs API error: %s", response.status_code)
                raise UpstreamServiceError(
                    "Text-to-speech provider failed. Please retry shortly.",
                    service="elevenlabs",
                    status_code=503,
                )

            def _write() -> None:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(response.content)

            await asyncio.to_thread(_write)
            duration = await asyncio.to_thread(self._get_audio_duration, output_path)

            logger.info(f"Successfully synthesized speech: {output_path}")
            return output_path, duration

        except UpstreamServiceError:
            raise
        except Exception as e:
            logger.error(f"Error synthesizing speech: {str(e)}")
            raise UpstreamServiceError(
                "Text-to-speech provider failed. Please retry shortly.",
                service="elevenlabs",
                status_code=503,
            ) from e

    @staticmethod
    def _get_audio_duration(file_path: Path) -> float:
        """
        Get duration of audio file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            import librosa
            y, sr = librosa.load(file_path)
            duration = librosa.get_duration(y=y, sr=sr)
            return float(duration)
        except Exception:
            logger.warning("Could not determine audio duration")
            return 0.0

    @staticmethod
    def validate_text(text: str, max_length: int = 2000) -> bool:
        """
        Validate text for TTS.
        
        Args:
            text: Text to validate
            max_length: Maximum text length
            
        Returns:
            True if valid, False otherwise
        """
        if not text or len(text.strip()) == 0:
            return False

        if len(text) > max_length:
            logger.warning(f"Text too long: {len(text)} characters")
            return False

        return True
