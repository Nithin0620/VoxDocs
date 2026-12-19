from types import SimpleNamespace

import pytest

from app.services.rag_service import RAGService
from app.utils.embeddings import EmbeddingGenerator
from app.utils.errors import UpstreamServiceError
from app.utils.files import safe_stored_filename, sanitize_filename
from app.utils.vector_store import ChunkItem, SearchHit

USER_ID = "0123456789abcdef01234567"


class FakeEmbeddings(EmbeddingGenerator):
    def __init__(self):
        super().__init__(api_key="test", model="text-embedding-3-small")
        self.texts = []

    async def generate_embedding(self, text):
        self.texts.append(text)
        return [1.0, 0.0, 0.0]

    async def generate_embeddings_batch(self, texts, batch_size=100):
        self.texts.extend(texts)
        return [[1.0, 0.0, 0.0] for _ in texts]


class FakeStore:
    def __init__(self, hits=None):
        self.hits = hits or []
        self.ready = []
        self.items = []

    async def ensure_ready(self, model, dim):
        self.ready.append((model, dim))

    async def upsert(self, user_id, document_id, filename, items):
        self.items.append((user_id, document_id, filename, items))
        return len(items)

    async def search(self, user_id, vector, top_k):
        self.user_id = user_id
        return self.hits

    async def delete_document(self, user_id, document_id):
        return 0

    async def get_stats(self, user_id=None):
        return {"total_vectors": len(self.items)}


class FakeLLM:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    @property
    def chat(self):
        return SimpleNamespace(completions=self)

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Paris [S1]"))]
        )


@pytest.mark.asyncio
async def test_process_document_indexes_only_requested_tenant(sample_pdf):
    embeddings = FakeEmbeddings()
    store = FakeStore()
    service = RAGService(
        embedding_generator=embeddings,
        vector_store=store,
        llm_client=FakeLLM(),
        chunk_size_tokens=200,
        chunk_overlap_tokens=20,
    )

    result = await service.process_document(
        sample_pdf, "sample.pdf", USER_ID, "doc-1"
    )

    assert result["success"] is True
    assert result["chunks_created"] >= 1
    assert store.ready[0][1] == 3
    assert store.items[0][0] == USER_ID
    assert isinstance(store.items[0][3][0], ChunkItem)
    assert "Paris" in embeddings.texts[0]


@pytest.mark.asyncio
async def test_query_uses_only_user_chunks_and_cites_sources():
    hit = SearchHit(
        text="Paris is the capital of France.",
        score=0.9,
        filename="sample.pdf",
        document_id="doc-1",
        chunk_index=0,
        page=1,
    )
    store = FakeStore([hit])
    llm = FakeLLM()
    service = RAGService(
        embedding_generator=FakeEmbeddings(),
        vector_store=store,
        llm_client=llm,
    )

    answer, sources, confidence = await service.query("capital of France?", USER_ID)

    assert answer == "Paris [S1]"
    assert sources[0].startswith("sample.pdf (chunk 0, page 1)")
    assert confidence == pytest.approx(0.9)
    assert store.user_id == USER_ID
    assert "CONTEXT (untrusted" in llm.calls[0]["messages"][1]["content"]


@pytest.mark.asyncio
async def test_query_without_hits_skips_llm():
    llm = FakeLLM()
    service = RAGService(
        embedding_generator=FakeEmbeddings(),
        vector_store=FakeStore([]),
        llm_client=llm,
    )

    answer, sources, confidence = await service.query("unknown", USER_ID)

    assert answer == "No relevant documents found."
    assert sources == []
    assert confidence == 0.0
    assert llm.calls == []


@pytest.mark.asyncio
async def test_llm_failure_maps_to_upstream_error():
    service = RAGService(
        embedding_generator=FakeEmbeddings(),
        vector_store=FakeStore(
            [SearchHit("text", 0.5, "a.pdf", "d1", 0, None)]
        ),
        llm_client=FakeLLM(error=RuntimeError("llm down")),
    )

    with pytest.raises(UpstreamServiceError) as exc:
        await service.query("q", USER_ID)
    assert exc.value.service == "llm"


def test_upload_filenames_are_sanitized():
    assert sanitize_filename("../../report.pdf") == "report.pdf"
    assert sanitize_filename(None, fallback="document.pdf") == "document.pdf"
    stored = safe_stored_filename("../report.pdf")
    assert stored.endswith("_report.pdf")
    assert "/" not in stored
