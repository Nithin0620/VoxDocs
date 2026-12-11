from pathlib import Path

import pytest

from app.utils.vector_store import ChunkItem, FaissVectorStore, point_id


def _store(tmp_path: Path) -> FaissVectorStore:
    return FaissVectorStore(tmp_path / "idx", tmp_path / "meta.json", "test-model")


@pytest.mark.asyncio
async def test_upsert_search_and_user_isolation(tmp_path):
    store = _store(tmp_path)
    await store.ensure_ready("test-model", 4)
    await store.upsert(
        "userA",
        "doc1",
        "a.pdf",
        [
            ChunkItem("cats are great", 0, 1, [1, 0, 0, 0]),
            ChunkItem("dogs are loyal", 1, 2, [0, 1, 0, 0]),
        ],
    )

    hits = await store.search("userA", [1, 0, 0, 0], 5)
    assert hits[0].text == "cats are great"
    assert hits[0].score == pytest.approx(1.0)
    assert hits[0].page == 1

    # A different tenant must never see userA's chunks.
    assert await store.search("userB", [1, 0, 0, 0], 5) == []


@pytest.mark.asyncio
async def test_reupload_is_idempotent(tmp_path):
    store = _store(tmp_path)
    await store.ensure_ready("test-model", 4)
    items = [ChunkItem("only chunk", 0, 1, [0, 1, 0, 0])]

    await store.upsert("userA", "doc1", "a.pdf", items)
    await store.upsert("userA", "doc1", "a.pdf", items)

    stats = await store.get_stats("userA")
    assert stats["scoped_vectors"] == 1
    assert stats["total_vectors"] == 1


@pytest.mark.asyncio
async def test_delete_document_removes_vectors(tmp_path):
    store = _store(tmp_path)
    await store.ensure_ready("test-model", 4)
    await store.upsert(
        "userA", "doc1", "a.pdf", [ChunkItem("x", 0, 1, [1, 0, 0, 0])]
    )
    await store.upsert(
        "userA", "doc2", "b.pdf", [ChunkItem("y", 0, 1, [0, 1, 0, 0])]
    )

    removed = await store.delete_document("userA", "doc1")
    assert removed == 1
    stats = await store.get_stats("userA")
    assert stats["scoped_vectors"] == 1

    hits = await store.search("userA", [1, 0, 0, 0], 5)
    assert all(hit.document_id != "doc1" for hit in hits)


@pytest.mark.asyncio
async def test_store_persists_between_instances(tmp_path):
    store = _store(tmp_path)
    await store.ensure_ready("test-model", 4)
    await store.upsert(
        "userA", "doc1", "a.pdf", [ChunkItem("persisted", 0, 1, [1, 1, 0, 0])]
    )

    reloaded = _store(tmp_path)
    stats = await reloaded.get_stats()
    assert stats["total_vectors"] == 1
    hits = await reloaded.search("userA", [1, 1, 0, 0], 5)
    assert hits and hits[0].text == "persisted"


def test_point_id_is_deterministic_and_scoped():
    first = point_id("userA", "doc1", 0)
    assert first == point_id("userA", "doc1", 0)
    assert first != point_id("userB", "doc1", 0)
    assert first != point_id("userA", "doc1", 1)
