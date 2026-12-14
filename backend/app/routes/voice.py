"""
Voice processing routes.
Handles speech-to-text and text-to-speech conversions.
"""
import logging
import re
import uuid
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.responses import FileResponse
from app.dependencies.auth import get_tenant_scope
from app.dependencies.services import get_stt_service, get_tts_service, get_usage_service
from app.models.request_models import TextToSpeechRequest
from app.models.response_models import TranscriptionResponse, SpeechResponse
from app.services.voice_service import SpeechToTextService, TextToSpeechService
from app.services.usage_service import UsageService
from app.utils.errors import UpstreamServiceError
from app.utils.audio import audio_file_path, user_audio_dir
from app.utils.files import looks_like_audio, safe_stored_filename, sanitize_filename
from app import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["voice"])

_LANGUAGE_RE = re.compile(r"^[a-z]{2,3}(-[a-z]{2,4})?$")


@router.post("/speech-to-text", response_model=TranscriptionResponse)
async def speech_to_text(
    file: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
    user_id: str = Depends(get_tenant_scope),
    stt_service: SpeechToTextService = Depends(get_stt_service),
) -> TranscriptionResponse:
    """
    Convert speech (audio) to text using Whisper.
    
    - **file**: Audio file to transcribe (required)
    
    Supported formats: mp3, mp4, mpeg, mpga, m4a, wav, webm
    
    Returns:
    - **text**: Transcribed text
    - **language**: Detected language
    - **duration**: Audio duration in seconds
    
    Raises:
    - 400: Invalid file type
    - 413: File too large
    - 500: Processing error
    """
    try:
        # Validate file type. Browsers often append parameters such as
        # ";codecs=opus", so compare only the base MIME type.
        base_type = (file.content_type or "").split(";")[0].strip().lower()
        valid_types = {
            "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav",
            "audio/webm", "audio/mp4", "audio/m4a", "audio/x-m4a",
            "audio/ogg", "audio/flac", "audio/x-flac", "audio/aac",
            "audio/x-aiff", "audio/aiff",
        }
        if base_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid audio file type. Supported: {sorted(valid_types)}"
            )

        # Read file
        content = await file.read()

        if not looks_like_audio(content):
            raise HTTPException(
                status_code=400,
                detail="File content does not look like supported audio",
            )

        # Validate file size (Whisper API max is 25 MB by default).
        if len(content) > config.STT_MAX_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Audio file too large. Maximum size: "
                    f"{config.STT_MAX_SIZE_BYTES // (1024 * 1024)}MB"
                ),
            )

        requested_language = (language or "").strip().lower() or None
        if requested_language and not _LANGUAGE_RE.match(requested_language):
            raise HTTPException(status_code=400, detail="Invalid language code")

        # Save temporarily using a safe, unique on-disk name.
        display_name = sanitize_filename(file.filename, fallback="audio")
        stored_name = safe_stored_filename(file.filename, fallback="audio")
        file_path = config.AUDIO_TMP_DIR / stored_name
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "wb") as f:
            f.write(content)

        try:
            # Transcribe
            logger.info(f"Transcribing audio: {display_name}")
            text, detected_language, duration = await stt_service.transcribe_audio(
                file_path, language=requested_language
            )
        finally:
            # Always clean up the temp file, even if transcription fails.
            file_path.unlink(missing_ok=True)

        return TranscriptionResponse(
            text=text,
            language=detected_language,
            duration=duration
        )

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UpstreamServiceError:
        raise
    except Exception as e:
        logger.error(f"Error transcribing audio: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Error transcribing audio"
        )


@router.post("/text-to-speech", response_model=SpeechResponse)
async def text_to_speech(
    request: TextToSpeechRequest,
    user_id: str = Depends(get_tenant_scope),
    tts_service: TextToSpeechService = Depends(get_tts_service),
    usage_service: UsageService = Depends(get_usage_service),
) -> SpeechResponse:
    """
    Convert text to speech using ElevenLabs API.
    
    Request body:
    - **text**: Text to convert to speech (required)
    
    Returns:
    - **audio_url**: URL/path to the generated audio file
    - **text**: The input text
    - **duration**: Duration of generated audio in seconds
    
    Raises:
    - 400: Invalid text
    - 500: Processing error
    """
    try:
        # Validate text
        if not request.text or not request.text.strip():
            raise HTTPException(
                status_code=400,
                detail="Text cannot be empty"
            )

        if len(request.text) > 2000:
            raise HTTPException(
                status_code=400,
                detail="Text too long. Maximum 2000 characters"
            )

        await usage_service.enforce(user_id, tts_chars=len(request.text))

        # Generate speech into the user's private audio directory (cached by hash).
        logger.info("Generating speech for %s characters", len(request.text))
        output_path = user_audio_dir(user_id, create=True) / f"speech_{uuid.uuid4().hex}.mp3"
        audio_path, duration = await tts_service.synthesize_speech(
            request.text, output_path, language=request.language
        )

        return SpeechResponse(
            audio_url=config.build_audio_url(audio_path.name),
            text=request.text,
            duration=duration
        )

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UpstreamServiceError:
        raise
    except Exception as e:
        logger.error(f"Error generating speech: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Error generating speech"
        )


@router.get("/audio/{filename}")
async def download_audio(
    filename: str,
    user_id: str = Depends(get_tenant_scope),
):
    """
    Download a generated audio file owned by the current user.

    Files live in a per-user directory and the filename is validated, so a user
    cannot read another tenant's audio or escape the storage root.

    Raises:
    - 404: File not found or not owned by the current user
    """
    try:
        file_path = audio_file_path(user_id, filename)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Audio file not found") from exc

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(file_path, media_type="audio/mpeg", filename=file_path.name)
