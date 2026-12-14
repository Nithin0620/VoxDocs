"""
Filename safety helpers.

Uploads and generated audio must never be written using a client-supplied
path. These helpers strip directories, restrict the character set, cap the
length, and (for persisted files) prefix a random token to avoid collisions.
"""
import os
import re
import uuid

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_MAX_BASENAME_LENGTH = 100


def sanitize_filename(filename: str | None, fallback: str = "file") -> str:
    """
    Return a safe, human-readable file name with no directory components.

    Use this for display/metadata purposes (e.g. the original document name).
    """
    # Normalise Windows separators, then take only the final path component.
    raw = (filename or "").replace("\\", "/")
    base = os.path.basename(raw)
    base = _UNSAFE_CHARS.sub("_", base).strip("._ ")

    if not base:
        base = fallback

    if len(base) > _MAX_BASENAME_LENGTH:
        stem, dot, ext = base.rpartition(".")
        if dot and ext:
            ext = f".{ext}"
            base = stem[: _MAX_BASENAME_LENGTH - len(ext)] + ext
        else:
            base = base[:_MAX_BASENAME_LENGTH]

    return base


def safe_stored_filename(filename: str | None, fallback: str = "file") -> str:
    """
    Return a collision-resistant file name that is safe to write to disk.

    The returned name keeps a sanitized original basename but is prefixed with
    a random token so two uploads can never overwrite each other.
    """
    return f"{uuid.uuid4().hex}_{sanitize_filename(filename, fallback=fallback)}"


def looks_like_pdf(content: bytes) -> bool:
    """Verify the PDF magic bytes (``%PDF-``), ignoring client MIME claims."""
    return bool(content) and content[:5] == b"%PDF-"


_AUDIO_SIGNATURES = (
    b"ID3",          # MP3 with ID3 tag
    b"\xff\xfb",     # MP3 frame
    b"\xff\xf3",
    b"\xff\xf2",
    b"RIFF",         # WAV (RIFF....WAVE)
    b"OggS",         # Ogg
    b"\x1aE\xdf\xa3",  # Matroska/WebM
)


def looks_like_audio(content: bytes) -> bool:
    """Best-effort audio sniffing for common STT formats."""
    if not content:
        return False
    if content[:4] == b"RIFF" and content[8:12] != b"WAVE":
        return False
    if content[:4] == b"fLaC":
        return True
    if len(content) > 12 and content[4:8] == b"ftyp":
        return True
    return any(content.startswith(sig) for sig in _AUDIO_SIGNATURES)
