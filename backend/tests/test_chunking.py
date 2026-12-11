from app.utils.file_loader import TokenChunker, count_tokens

SAMPLE = " ".join(
    f"Sentence number {i} is about topic {i} and keeps going." for i in range(120)
)


def test_chunk_text_is_sentence_aware_and_bounded():
    chunks = TokenChunker.chunk_text(SAMPLE, chunk_size_tokens=60, overlap_tokens=10)
    assert len(chunks) > 1
    # allow a small sentence-boundary overflow, but never a runaway chunk
    assert max(count_tokens(chunk) for chunk in chunks) <= 90


def test_chunk_text_handles_overlap_that_equals_chunk_size():
    chunks = TokenChunker.chunk_text(SAMPLE, chunk_size_tokens=20, overlap_tokens=10_000)
    assert len(chunks) > 1
    assert max(count_tokens(chunk) for chunk in chunks) <= 30


def test_chunk_text_empty_input():
    assert TokenChunker.chunk_text("", 100, 10) == []
    assert TokenChunker.chunk_text("   ", 100, 10) == []


def test_chunk_pages_preserves_page_and_sequential_indexes():
    pages = [(1, "Alpha sentence one. Alpha sentence two."), (2, "Beta sentence one.")]
    chunks = TokenChunker.chunk_pages(pages, "doc.pdf", chunk_size_tokens=20, overlap_tokens=0)

    assert [metadata["chunk_index"] for _, metadata in chunks] == list(range(len(chunks)))
    assert {metadata["page"] for _, metadata in chunks} == {1, 2}
    assert all(metadata["source"] == "doc.pdf" for _, metadata in chunks)
    assert all(metadata["total_chunks"] == len(chunks) for _, metadata in chunks)
