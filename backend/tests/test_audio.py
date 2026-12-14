import pytest

from app import config
from app.services.voice_service import SpeechToTextService, TextToSpeechService
from app.utils.audio import audio_file_path, normalize_audio, tts_cache_path, user_audio_dir

USER = "0123456789abcdef01234567"
OTHER = "89abcdef0123456789abcdef"


def test_audio_paths_are_per_user_and_reject_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AUDIO_STORAGE_DIR", tmp_path)

    path = audio_file_path(USER, "speech_abc.mp3", create=True)
    assert path.parent == tmp_path / USER
    assert not str(audio_file_path(OTHER, "speech_abc.mp3")).startswith(str(tmp_path / USER))

    for bad in ["../secret.mp3", "dir/file.mp3", "..", "", "bad name.mp3"]:
        with pytest.raises(ValueError):
            audio_file_path(USER, bad)
    with pytest.raises(ValueError):
        user_audio_dir("not-an-object-id")

    assert tts_cache_path(USER, "hello", "voice", "model").name.startswith("tts_")


async def test_stt_rejects_overlong_audio(tmp_path, monkeypatch):
    audio = tmp_path / "clip.webm"
    audio.write_bytes(b"ID3fake")

    async def fake_duration(_path):
        return config.STT_MAX_DURATION_SECONDS + 1

    monkeypatch.setattr("app.services.voice_service.probe_duration", fake_duration)
    service = SpeechToTextService(openai_api_key="test")
    with pytest.raises(ValueError, match="too long"):
        await service.transcribe_audio(audio)


async def test_stt_rejects_oversized_audio(tmp_path, monkeypatch):
    audio = tmp_path / "clip.webm"
    audio.write_bytes(b"x")
    monkeypatch.setattr(config, "STT_MAX_SIZE_BYTES", 0)
    service = SpeechToTextService(openai_api_key="test")
    with pytest.raises(ValueError, match="too large"):
        await service.transcribe_audio(audio)


async def test_tts_cache_avoids_second_provider_call(tmp_path, monkeypatch):
    output = tmp_path / USER / "speech_x.mp3"
    calls = {"count": 0}

    async def fake_request(self, text, language):
        calls["count"] += 1
        return b"fake-mp3-bytes"

    async def fake_duration(_path):
        return 1.5

    monkeypatch.setattr(TextToSpeechService, "_request_audio", fake_request)
    monkeypatch.setattr("app.services.voice_service.probe_duration", fake_duration)
    monkeypatch.setattr(config, "TTS_CACHE_ENABLED", True)

    service = TextToSpeechService(api_key="test-key")
    first_path, first_duration = await service.synthesize_speech("hello", output)
    second_path, second_duration = await service.synthesize_speech("hello", output)

    assert calls["count"] == 1
    assert first_path == second_path
    assert first_path.exists()
    assert first_duration == second_duration == 1.5


async def test_normalize_audio_falls_back_on_bad_input(tmp_path):
    bad = tmp_path / "bad.webm"
    bad.write_bytes(b"not really audio")
    result = await normalize_audio(bad, output_dir=tmp_path)
    assert result == bad or result.exists()
