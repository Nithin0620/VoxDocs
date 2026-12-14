"""Audio storage and ffmpeg helpers.

Generated audio is stored per user so the download route can enforce ownership.
Uploaded speech is normalized to mono 16 kHz WAV before Whisper when ffmpeg is
available, which improves compatibility with browser `codecs=opus` recordings.
"""
import asyncio
import hashlib
import logging
import re
import shutil
import uuid
from pathlib import Path
from typing import Optional

from app import config

logger = logging.getLogger(__name__)

_USER_ID_RE = re.compile(r"^[0-9a-fA-F]{24}$")
_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,140}$")


def user_audio_dir(user_id: str, create: bool = False) -> Path:
    if not _USER_ID_RE.match(user_id or ""):
        raise ValueError("Invalid user id")
    directory = config.AUDIO_STORAGE_DIR / user_id
    if create:
        directory.mkdir(parents=True, exist_ok=True)
    return directory


def audio_file_path(user_id: str, filename: str, create: bool = False) -> Path:
    """Resolve a per-user audio file, rejecting traversal and odd names."""
    name = Path(filename or "").name
    if not name or name != filename or not _FILENAME_RE.match(name) or name in {".", ".."}:
        raise ValueError("Invalid audio filename")
    return user_audio_dir(user_id, create=create) / name


def tts_cache_path(user_id: str, text: str, voice_id: str, model: str) -> Path:
    digest = hashlib.sha256(
        f"{voice_id}:{model}:{text}".encode("utf-8")
    ).hexdigest()[:32]
    return user_audio_dir(user_id, create=True) / f"tts_{digest}.mp3"


async def normalize_audio(
    input_path: Path, output_dir: Optional[Path] = None
) -> Path:
    """Convert audio to mono 16 kHz WAV. Returns the input on any failure."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        logger.debug("ffmpeg not available; sending original audio to Whisper")
        return input_path

    target_dir = output_dir or config.AUDIO_TMP_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / f"norm_{uuid.uuid4().hex}.wav"
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            ffmpeg,
            "-nostdin",
            "-y",
            "-i",
            str(input_path),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(output_path),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await asyncio.wait_for(
            process.wait(), timeout=config.FFMPEG_TIMEOUT_SECONDS
        )
        if process.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
            return output_path
        logger.warning("ffmpeg normalization failed (code %s); using original", process.returncode)
    except asyncio.TimeoutError:
        logger.warning("ffmpeg normalization timed out; using original")
        if process is not None:
            process.kill()
            await process.wait()
    except Exception as exc:
        logger.warning("ffmpeg normalization error: %s; using original", exc)
    finally:
        if output_path.exists() and (process is None or process.returncode != 0):
            output_path.unlink(missing_ok=True)
    return input_path


def probe_duration_sync(file_path: Path) -> float:
    """Best-effort duration in seconds using ffprobe, then librosa."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        import subprocess

        try:
            result = subprocess.run(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(file_path),
                ],
                capture_output=True,
                text=True,
                timeout=config.FFMPEG_TIMEOUT_SECONDS,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())
        except Exception as exc:
            logger.debug("ffprobe failed: %s", exc)

    try:
        import librosa

        return float(librosa.get_duration(path=str(file_path)))
    except Exception:
        return 0.0


async def probe_duration(file_path: Path) -> float:
    return await asyncio.to_thread(probe_duration_sync, file_path)
