from app.services.rag_service import RAGService, clamp_confidence
from app.utils.vector_store import SearchHit


class _Embeddings:
    model = "test-model"
    embedding_dim = 4


class _Store:
    pass


class _LLM:
    pass


def _service(**overrides) -> RAGService:
    kwargs = dict(
        embedding_generator=_Embeddings(),
        vector_store=_Store(),
        llm_client=_LLM(),
        max_output_tokens=100,
        max_context_tokens=1000,
    )
    kwargs.update(overrides)
    return RAGService(**kwargs)


def test_confidence_is_clamped():
    assert clamp_confidence(2.5) == 1.0
    assert clamp_confidence(-1.0) == 0.0
    assert clamp_confidence(float("nan")) == 0.0


def test_confidence_averages_scores():
    hits = [
        SearchHit("a", 0.9, "a.pdf", "d1", 0, 1),
        SearchHit("b", 0.5, "a.pdf", "d1", 1, 1),
    ]
    assert RAGService._confidence(hits) == 0.7


def test_format_source_includes_location_and_text():
    hit = SearchHit("The quick brown fox " * 20, 0.8, "report.pdf", "d1", 4, 2)
    source = RAGService._format_source(hit)
    assert "report.pdf" in source
    assert "chunk 4" in source
    assert "page 2" in source
    assert "quick brown fox" in source
    assert "..." in source


def test_build_context_respects_token_budget():
    service = _service(max_context_tokens=150, max_output_tokens=100)
    hits = [
        SearchHit("word " * 100, 0.9, "a.pdf", "d1", 0, 1),
        SearchHit("word " * 100, 0.8, "a.pdf", "d1", 1, 1),
    ]
    context = service._build_context(hits)
    # Budget is tiny, so at most the first source block is included.
    assert context.count("[S") <= 1
