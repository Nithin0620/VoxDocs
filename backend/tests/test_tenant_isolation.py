import pytest
from beanie import init_beanie
from mongomock_motor import AsyncMongoMockClient

from app.db.models import Document, Message, Session, User
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService


@pytest.fixture
async def chat():
    client = AsyncMongoMockClient()
    await init_beanie(
        database=client.get_database("voxdocs_test"),
        document_models=[User, Session, Message, Document],
    )
    yield ChatService(rag_service=None)
    client.close()


async def _user(email: str) -> User:
    return await User(name=email.split("@")[0], email=email).insert()


async def test_sessions_and_messages_are_isolated_per_user(chat):
    alice = await _user("alice@example.com")
    bob = await _user("bob@example.com")

    alice_session = await chat.create_session("Alice chat", str(alice.id))
    bob_session = await chat.create_session("Bob chat", str(bob.id))
    await chat.add_message(str(alice_session.id), str(alice.id), "q-a", "a-a", [], 0.5)
    await chat.add_message(str(bob_session.id), str(bob.id), "q-b", "a-b", [], 0.5)

    alice_sessions = await chat.get_all_sessions(str(alice.id))
    assert [session.id for session in alice_sessions] == [alice_session.id]

    with pytest.raises(ValueError):
        await chat.get_session(str(bob_session.id), str(alice.id))
    with pytest.raises(ValueError):
        await chat.get_session_messages(str(bob_session.id), str(alice.id))
    with pytest.raises(ValueError):
        await chat.add_message(str(bob_session.id), str(alice.id), "x", "y", [], 0.0)
    with pytest.raises(ValueError):
        await chat.delete_session(str(bob_session.id), str(alice.id))

    bob_messages = await chat.get_session_messages(str(bob_session.id), str(bob.id))
    assert len(bob_messages) == 1
    assert bob_messages[0].answer == "a-b"


async def test_session_delete_cascades_messages(chat):
    alice = await _user("alice@example.com")
    session = await chat.create_session("Temp", str(alice.id))
    await chat.add_message(str(session.id), str(alice.id), "q", "a", [], 0.5)

    await chat.delete_session(str(session.id), str(alice.id))

    with pytest.raises(ValueError):
        await chat.get_session(str(session.id), str(alice.id))
    assert await Message.find(Message.session_id == str(session.id)).count() == 0


async def test_legacy_sessions_without_owner_are_hidden(chat):
    alice = await _user("alice@example.com")
    owned = await chat.create_session("Owned", str(alice.id))
    await Session(title="Legacy").insert()

    sessions = await chat.get_all_sessions(str(alice.id))
    assert [session.id for session in sessions] == [owned.id]


async def test_documents_are_isolated_per_user(chat, tmp_path):
    alice = await _user("alice@example.com")
    bob = await _user("bob@example.com")
    documents = DocumentService()
    file_path = tmp_path / "a.pdf"
    file_path.write_bytes(b"%PDF-1.4 test")

    doc = await documents.create_pending(
        user_id=str(alice.id), filename="a.pdf", file_path=str(file_path), file_size=12
    )

    assert [item.id for item in await documents.get_all_documents(str(alice.id))] == [doc.id]
    assert await documents.get_all_documents(str(bob.id)) == []

    with pytest.raises(ValueError):
        await documents.get_document(str(doc.id), str(bob.id))

    class _Store:
        def __init__(self):
            self.calls = []

        async def delete_document(self, user_id, document_id):
            self.calls.append((user_id, document_id))
            return 0

    store = _Store()
    with pytest.raises(ValueError):
        await documents.delete_document(str(doc.id), str(bob.id), store)
    assert store.calls == []

    assert file_path.exists()
    await documents.delete_document(str(doc.id), str(alice.id), store)
    assert store.calls == [(str(alice.id), str(doc.id))]
    assert not file_path.exists()


async def test_reindex_rebuilds_vectors_for_owner(chat, tmp_path):
    alice = await _user("alice@example.com")
    bob = await _user("bob@example.com")
    documents = DocumentService()
    file_path = tmp_path / "guide.pdf"
    file_path.write_bytes(b"%PDF-1.4 reindex")

    doc = await documents.create_pending(
        user_id=str(alice.id), filename="guide.pdf", file_path=str(file_path), file_size=15
    )

    class _Store:
        def __init__(self):
            self.deleted = []

        async def delete_document(self, user_id, document_id):
            self.deleted.append((user_id, document_id))
            return 0

    class _Rag:
        def __init__(self):
            self.calls = []

        async def process_document(self, file_path, filename, user_id, document_id):
            self.calls.append((file_path, filename, user_id, document_id))
            return {"success": True, "chunks_created": 4}

    store = _Store()
    rag = _Rag()

    with pytest.raises(ValueError):
        await documents.reindex_document(str(doc.id), str(bob.id), rag, store)
    assert store.deleted == []

    updated = await documents.reindex_document(str(doc.id), str(alice.id), rag, store)
    assert updated.status == "success"
    assert updated.chunk_count == 4
    assert updated.embedding_count == 4
    assert store.deleted == [(str(alice.id), str(doc.id))]
    assert rag.calls[0][0] == file_path
    assert rag.calls[0][1] == "guide.pdf"

    file_path.unlink()
    with pytest.raises(ValueError, match="no longer available"):
        await documents.reindex_document(str(doc.id), str(alice.id), rag, store)
    reloaded = await documents.get_document(str(doc.id), str(alice.id))
    assert reloaded.status == "failed"
