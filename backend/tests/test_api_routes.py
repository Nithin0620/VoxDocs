import io
import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers

from app import config
from app.db import database
from app.main import app, general_exception_handler, health_check, readiness_check, root
from app.models.request_models import QuestionRequest, TextToSpeechRequest
from app.routes import documents, query, session, upload, voice
from app.utils.audio import user_audio_dir
from app.utils.errors import UpstreamServiceError

USER_ID = "0123456789abcdef01234567"


def make_upload(name: str, content: bytes, content_type: str = "application/pdf") -> UploadFile:
    return UploadFile(
        file=io.BytesIO(content),
        filename=name,
        headers=Headers({"content-type": content_type}),
    )


def make_document(tmp_path: Path, *, filename: str = "doc.pdf"):
    path = tmp_path / filename
    path.write_bytes(b"%PDF-1.4 test")
    return SimpleNamespace(
        id="doc-1",
        filename=filename,
        file_path=str(path),
        uploaded_at=datetime.utcnow(),
        chunk_count=2,
        file_size=12,
        embedding_count=2,
        status="processed",
    )


class FakeUsage:
    def __init__(self):
        self.enforced = []
        self.storage = []
        self.tokens = []

    async def enforce(self, user_id, **kwargs):
        self.enforced.append((user_id, kwargs))

    async def enforce_storage(self, user_id, size):
        self.storage.append((user_id, size))

    async def record_tokens(self, user_id, count):
        self.tokens.append((user_id, count))


class FakeRag:
    def __init__(self, *, answer="Answer [S1]", sources=None, error=None):
        self.answer = answer
        self.sources = sources if sources is not None else ['doc.pdf (chunk 0): "text"']
        self.error = error
        self.processed = []
        self.queries = []

    async def process_document(self, **kwargs):
        if self.error:
            raise self.error
        self.processed.append(kwargs)
        return {"success": True, "filename": kwargs["filename"], "chunks_created": 3}

    async def get_statistics(self, user_id):
        if self.error:
            raise self.error
        return {"total_vectors": 3, "user": user_id}

    async def query(self, question, user_id):
        if self.error:
            raise self.error
        self.queries.append((question, user_id))
        return self.answer, self.sources, 0.87


class FakeTts:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    async def synthesize_speech(self, text, output_path, language=None):
        if self.error:
            raise self.error
        self.calls.append((text, output_path, language))
        output_path.write_bytes(b"audio")
        return output_path, 1.5


class FakeDocumentService:
    def __init__(self, document=None, stats=None, missing=False, error=None):
        self.document = document
        self.stats = stats or {
            "total_documents": 1,
            "total_size_bytes": 10,
            "total_chunks": 2,
            "total_embeddings": 2,
            "average_file_size": 10.0,
            "average_chunks_per_doc": 2.0,
        }
        self.missing = missing
        self.error = error
        self.created = []
        self.failed = []
        self.processed = []
        self.deleted = []

    async def create_pending(self, **kwargs):
        self.created.append(kwargs)
        return SimpleNamespace(id="doc-1")

    async def mark_failed(self, document):
        self.failed.append(document)

    async def mark_processed(self, document, **kwargs):
        self.processed.append((document, kwargs))

    async def get_all_documents(self, user_id):
        if self.error:
            raise self.error
        return [self.document] if self.document else []

    async def get_document(self, doc_id, user_id):
        if self.error:
            raise self.error
        if self.missing:
            raise ValueError("not found")
        return self.document

    async def reindex_document(self, doc_id, user_id, rag_service, vector_store):
        if self.error:
            raise self.error
        if self.missing:
            raise ValueError("not found")
        return self.document

    async def delete_document(self, doc_id, user_id, vector_store):
        if self.error:
            raise self.error
        if self.missing:
            raise ValueError("not found")
        self.deleted.append((doc_id, user_id))

    async def get_document_stats(self, user_id):
        if self.error:
            raise self.error
        return self.stats


class FakeChat:
    def __init__(self, *, missing=False, error=None):
        self.missing = missing
        self.error = error
        self.added = []
        self.titles = []
        self.deleted = []

    async def create_session(self, title, user_id):
        if self.error:
            raise self.error
        return SimpleNamespace(
            id="s1", title=title, created_at=datetime.utcnow(), updated_at=datetime.utcnow()
        )

    async def get_all_sessions(self, user_id):
        if self.error:
            raise self.error
        return [
            SimpleNamespace(
                id="s1", title="Chat", created_at=datetime.utcnow(), updated_at=datetime.utcnow()
            )
        ]

    async def get_session(self, session_id, user_id):
        if self.missing:
            raise ValueError("not found")
        return SimpleNamespace(
            id=session_id,
            title="New Conversation",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

    async def get_session_messages(self, session_id, user_id):
        return [
            SimpleNamespace(
                id="m1",
                question="q",
                answer="a",
                sources=["s"],
                confidence=0.5,
                created_at=datetime.utcnow(),
            )
        ]

    async def add_message(self, **kwargs):
        self.added.append(kwargs)

    async def auto_generate_session_title(self, session_id, user_id):
        self.titles.append((session_id, user_id))

    async def delete_session(self, session_id, user_id):
        if self.missing:
            raise ValueError("not found")
        self.deleted.append((session_id, user_id))


class FakeStt:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    async def transcribe_audio(self, path, language=None):
        if self.error:
            raise self.error
        self.calls.append((path, language))
        return "hello", "en", 2.0


@pytest.mark.asyncio
async def test_health_and_root_and_ready_down(monkeypatch):
    assert (await health_check())["status"] == "healthy"
    assert (await root())["health"] == "/health"

    monkeypatch.setattr(database, "client", None)
    monkeypatch.setattr(app.state, "rag_service", None, raising=False)
    response = await readiness_check()
    assert response.status_code == 503
    assert '"database":false' in response.body.decode()


@pytest.mark.asyncio
async def test_ready_checks_dependencies(monkeypatch):
    class Admin:
        async def command(self, name):
            assert name == "ping"

    class Store:
        async def get_stats(self):
            return {"total_vectors": 1}

    monkeypatch.setattr(database, "client", SimpleNamespace(admin=Admin()))
    monkeypatch.setattr(
        app.state, "rag_service", SimpleNamespace(vector_store=Store()), raising=False
    )
    response = await readiness_check()
    assert response.status_code == 200
    assert json.loads(response.body)['status'] == 'ready'
    monkeypatch.setattr(app.state, "rag_service", None, raising=False)


@pytest.mark.asyncio
async def test_general_exception_handler():
    response = await general_exception_handler(None, RuntimeError("boom"))
    assert response.status_code == 500
    assert response.body


@pytest.mark.asyncio
async def test_upload_success_and_status(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path)
    rag = FakeRag()
    docs = FakeDocumentService()
    usage = FakeUsage()

    response = await upload.upload_document(
        make_upload("a.pdf", b"%PDF-1.4 data"),
        user_id=USER_ID,
        rag_service=rag,
        document_service=docs,
        usage_service=usage,
    )
    assert response.success is True
    assert response.chunks_created == 3
    assert docs.created[0]["filename"] == "a.pdf"
    assert usage.enforced[0][1]["uploads"] == 1
    assert docs.processed

    status = await upload.upload_status(
        user_id=USER_ID, rag_service=rag, document_service=docs
    )
    assert status["status"] == "ready"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content,content_type,expected",
    [
        (b"%PDF-1.4", "text/plain", 400),
        (b"", "application/pdf", 400),
        (b"not a pdf", "application/pdf", 400),
    ],
)
async def test_upload_rejects_invalid(content, content_type, expected, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path)
    with pytest.raises(HTTPException) as exc:
        await upload.upload_document(
            make_upload("a.pdf", content, content_type),
            user_id=USER_ID,
            rag_service=FakeRag(),
            document_service=FakeDocumentService(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == expected


@pytest.mark.asyncio
async def test_upload_too_large(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path)
    monkeypatch.setattr(config, "MAX_UPLOAD_SIZE", 1)
    with pytest.raises(HTTPException) as exc:
        await upload.upload_document(
            make_upload("a.pdf", b"%PDF-1.4"),
            user_id=USER_ID,
            rag_service=FakeRag(),
            document_service=FakeDocumentService(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 413


@pytest.mark.asyncio
async def test_upload_processing_failures_cleanup(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path)
    for error, expected in [
        (ValueError("bad pdf"), 400),
        (UpstreamServiceError("down", "openai", 503), 503),
        (RuntimeError("boom"), 500),
    ]:
        docs = FakeDocumentService()
        if isinstance(error, UpstreamServiceError):
            with pytest.raises(UpstreamServiceError) as exc:
                await upload.upload_document(
                    make_upload("a.pdf", b"%PDF-1.4 data"),
                    user_id=USER_ID,
                    rag_service=FakeRag(error=error),
                    document_service=docs,
                    usage_service=FakeUsage(),
                )
            assert exc.value.status_code == expected
        else:
            with pytest.raises(HTTPException) as exc:
                await upload.upload_document(
                    make_upload("a.pdf", b"%PDF-1.4 data"),
                    user_id=USER_ID,
                    rag_service=FakeRag(error=error),
                    document_service=docs,
                    usage_service=FakeUsage(),
                )
            assert exc.value.status_code == expected
        assert docs.failed
        assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
async def test_upload_status_error():
    with pytest.raises(HTTPException) as exc:
        await upload.upload_status(
            user_id=USER_ID,
            rag_service=FakeRag(error=RuntimeError("boom")),
            document_service=FakeDocumentService(),
        )
    assert exc.value.status_code == 500


@pytest.mark.asyncio
async def test_ask_question_without_documents():
    response = await query.ask_question(
        QuestionRequest(question="q"),
        user_id=USER_ID,
        rag_service=FakeRag(sources=[]),
        tts_service=FakeTts(),
        usage_service=FakeUsage(),
    )
    assert response.confidence == 0.0
    assert "No relevant documents" in response.answer


@pytest.mark.asyncio
async def test_ask_question_with_audio(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_STORAGE_DIR", tmp_path)
    tts = FakeTts()
    response = await query.ask_question(
        QuestionRequest(question="q", include_audio=True),
        user_id=USER_ID,
        rag_service=FakeRag(),
        tts_service=tts,
        usage_service=FakeUsage(),
    )
    assert response.audio_url
    assert tts.calls


@pytest.mark.asyncio
async def test_ask_question_audio_failure_is_nonfatal(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_STORAGE_DIR", tmp_path)
    response = await query.ask_question(
        QuestionRequest(question="q", include_audio=True),
        user_id=USER_ID,
        rag_service=FakeRag(),
        tts_service=FakeTts(error=RuntimeError("tts down")),
        usage_service=FakeUsage(),
    )
    assert response.audio_url is None


@pytest.mark.asyncio
async def test_ask_question_errors():
    with pytest.raises(HTTPException) as exc:
        await query.ask_question(
            QuestionRequest(question=" "),
            user_id=USER_ID,
            rag_service=FakeRag(),
            tts_service=FakeTts(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        await query.ask_question(
            QuestionRequest(question="q"),
            user_id=USER_ID,
            rag_service=FakeRag(error=RuntimeError("boom")),
            tts_service=FakeTts(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 500


@pytest.mark.asyncio
async def test_session_question_success():
    chat = FakeChat()
    response = await query.ask_question_with_session(
        query.SessionQuestionRequest(session_id="s1", question="q"),
        user_id=USER_ID,
        rag_service=FakeRag(),
        tts_service=FakeTts(),
        chat_service=chat,
        usage_service=FakeUsage(),
    )
    assert response.answer == "Answer [S1]"
    assert chat.added
    assert chat.titles


@pytest.mark.asyncio
async def test_session_question_validation_and_missing():
    with pytest.raises(HTTPException) as exc:
        await query.ask_question_with_session(
            query.SessionQuestionRequest(session_id="s1", question=" "),
            user_id=USER_ID,
            rag_service=FakeRag(),
            tts_service=FakeTts(),
            chat_service=FakeChat(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        await query.ask_question_with_session(
            query.SessionQuestionRequest(session_id=None, question="q"),
            user_id=USER_ID,
            rag_service=FakeRag(),
            tts_service=FakeTts(),
            chat_service=FakeChat(),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        await query.ask_question_with_session(
            query.SessionQuestionRequest(session_id="s1", question="q"),
            user_id=USER_ID,
            rag_service=FakeRag(),
            tts_service=FakeTts(),
            chat_service=FakeChat(missing=True),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_document_routes(tmp_path):
    doc = make_document(tmp_path)
    service = FakeDocumentService(document=doc)

    listed = await documents.get_all_documents(user_id=USER_ID, document_service=service)
    assert listed[0].id == "doc-1"
    one = await documents.get_document("doc-1", user_id=USER_ID, document_service=service)
    assert one.filename == "doc.pdf"
    file_response = await documents.get_document_file(
        "doc-1", user_id=USER_ID, document_service=service
    )
    assert str(file_response.path) == doc.file_path
    reindexed = await documents.reindex_document(
        "doc-1",
        user_id=USER_ID,
        document_service=service,
        rag_service=FakeRag(),
        vector_store=SimpleNamespace(),
    )
    assert reindexed.id == "doc-1"
    deleted = await documents.delete_document(
        "doc-1", user_id=USER_ID, document_service=service, vector_store=SimpleNamespace()
    )
    assert deleted["success"] is True
    stats = await documents.get_document_statistics(
        user_id=USER_ID, document_service=service
    )
    assert stats.total_documents == 1


@pytest.mark.asyncio
async def test_document_route_errors(tmp_path):
    missing = FakeDocumentService(missing=True)
    with pytest.raises(HTTPException) as exc:
        await documents.get_document("x", user_id=USER_ID, document_service=missing)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await documents.get_document_file("x", user_id=USER_ID, document_service=missing)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await documents.reindex_document(
            "x",
            user_id=USER_ID,
            document_service=missing,
            rag_service=FakeRag(),
            vector_store=SimpleNamespace(),
        )
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await documents.delete_document(
            "x", user_id=USER_ID, document_service=missing, vector_store=SimpleNamespace()
        )
    assert exc.value.status_code == 404

    doc = make_document(tmp_path)
    Path(doc.file_path).unlink()
    with pytest.raises(HTTPException) as exc:
        await documents.get_document_file(
            "doc-1", user_id=USER_ID, document_service=FakeDocumentService(document=doc)
        )
    assert exc.value.status_code == 404

    broken = FakeDocumentService(error=RuntimeError("db down"))
    for call in [
        lambda: documents.get_all_documents(user_id=USER_ID, document_service=broken),
        lambda: documents.get_document("x", user_id=USER_ID, document_service=broken),
        lambda: documents.reindex_document(
            "x",
            user_id=USER_ID,
            document_service=broken,
            rag_service=FakeRag(),
            vector_store=SimpleNamespace(),
        ),
        lambda: documents.delete_document(
            "x", user_id=USER_ID, document_service=broken, vector_store=SimpleNamespace()
        ),
        lambda: documents.get_document_statistics(user_id=USER_ID, document_service=broken),
    ]:
        with pytest.raises(HTTPException) as exc:
            await call()
        assert exc.value.status_code == 500


@pytest.mark.asyncio
async def test_session_routes():
    chat = FakeChat()
    created = await session.create_session(
        session.SessionRequest(title=None), user_id=USER_ID, chat_service=chat
    )
    assert created.title == "New Conversation"
    listed = await session.get_all_sessions(user_id=USER_ID, chat_service=chat)
    assert listed[0].title == "Chat"
    history = await session.get_session_history("s1", user_id=USER_ID, chat_service=chat)
    assert history["messages"][0].answer == "a"
    deleted = await session.delete_session("s1", user_id=USER_ID, chat_service=chat)
    assert deleted["success"] is True


@pytest.mark.asyncio
async def test_session_route_errors():
    with pytest.raises(HTTPException) as exc:
        await session.create_session(
            session.SessionRequest(title="x"),
            user_id=USER_ID,
            chat_service=FakeChat(error=RuntimeError("boom")),
        )
    assert exc.value.status_code == 500

    with pytest.raises(HTTPException) as exc:
        await session.get_all_sessions(
            user_id=USER_ID, chat_service=FakeChat(error=RuntimeError("boom"))
        )
    assert exc.value.status_code == 500

    with pytest.raises(HTTPException) as exc:
        await session.get_session_history(
            "s1", user_id=USER_ID, chat_service=FakeChat(missing=True)
        )
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await session.delete_session(
            "s1", user_id=USER_ID, chat_service=FakeChat(missing=True)
        )
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_voice_stt_success(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_TMP_DIR", tmp_path)
    stt = FakeStt()
    response = await voice.speech_to_text(
        make_upload("a.webm", b"ID3" + b"0" * 20, "audio/webm;codecs=opus"),
        language="EN",
        user_id=USER_ID,
        stt_service=stt,
    )
    assert response.text == "hello"
    assert response.language == "en"
    assert stt.calls
    assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content,content_type,language,expected",
    [
        (b"ID3data", "text/plain", None, 400),
        (b"not audio", "audio/webm", None, 400),
        (b"ID3data", "audio/webm", "english", 400),
    ],
)
async def test_voice_stt_rejects_invalid(
    content, content_type, language, expected, monkeypatch, tmp_path
):
    monkeypatch.setattr(config, "AUDIO_TMP_DIR", tmp_path)
    with pytest.raises(HTTPException) as exc:
        await voice.speech_to_text(
            make_upload("a.webm", content, content_type),
            language=language,
            user_id=USER_ID,
            stt_service=FakeStt(),
        )
    assert exc.value.status_code == expected


@pytest.mark.asyncio
async def test_voice_stt_too_large_and_upstream(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_TMP_DIR", tmp_path)
    monkeypatch.setattr(config, "STT_MAX_SIZE_BYTES", 1)
    with pytest.raises(HTTPException) as exc:
        await voice.speech_to_text(
            make_upload("a.webm", b"ID3data", "audio/webm"),
            language=None,
            user_id=USER_ID,
            stt_service=FakeStt(),
        )
    assert exc.value.status_code == 413

    monkeypatch.setattr(config, "STT_MAX_SIZE_BYTES", 1024)
    with pytest.raises(UpstreamServiceError):
        await voice.speech_to_text(
            make_upload("a.webm", b"ID3data", "audio/webm"),
            language=None,
            user_id=USER_ID,
            stt_service=FakeStt(error=UpstreamServiceError("down", "openai", 503)),
        )


@pytest.mark.asyncio
async def test_voice_tts_and_download(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_STORAGE_DIR", tmp_path)
    tts = FakeTts()
    response = await voice.text_to_speech(
        TextToSpeechRequest(text="hello", language="en"),
        user_id=USER_ID,
        tts_service=tts,
        usage_service=FakeUsage(),
    )
    assert response.text == "hello"
    assert response.audio_url

    generated = user_audio_dir(USER_ID, create=True) / "speech.mp3"
    generated.write_bytes(b"audio")
    file_response = await voice.download_audio("speech.mp3", user_id=USER_ID)
    assert str(file_response.path) == str(generated)


@pytest.mark.asyncio
async def test_voice_tts_validation_and_download_errors(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AUDIO_STORAGE_DIR", tmp_path)
    for request, expected in [
        (TextToSpeechRequest(text=" "), 400),
        (TextToSpeechRequest.model_construct(text="x" * 2001), 400),
    ]:
        with pytest.raises(HTTPException) as exc:
            await voice.text_to_speech(
                request,
                user_id=USER_ID,
                tts_service=FakeTts(),
                usage_service=FakeUsage(),
            )
        assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        await voice.text_to_speech(
            TextToSpeechRequest(text="hello"),
            user_id=USER_ID,
            tts_service=FakeTts(error=ValueError("bad")),
            usage_service=FakeUsage(),
        )
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        await voice.download_audio("missing.mp3", user_id=USER_ID)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await voice.download_audio("../secret.mp3", user_id=USER_ID)
    assert exc.value.status_code == 404
