"""Vector store abstraction with a Qdrant implementation and a numpy fallback
for local development.

Every point is scoped by ``user_id`` and keyed deterministically by
``(user_id, document_id, chunk_index)`` so re-uploading the same document
overwrites its chunks instead of appending duplicates.

Similarity is always reported as cosine similarity in ``[-1, 1]`` (higher is
better), which keeps confidence scoring consistent across backends.
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from app import config
from app.utils.errors import UpstreamServiceError

logger = logging.getLogger(__name__)

_POINT_NAMESPACE = uuid.UUID("6b6f2b8e-1c1b-5a3e-9f4e-9a1f0d2c3b4a")
_META_ID = str(uuid.uuid5(_POINT_NAMESPACE, "meta"))


def point_id(user_id: str, document_id: str, chunk_index: int) -> str:
    """Deterministic point id so re-upserts overwrite instead of duplicate."""
    return str(uuid.uuid5(_POINT_NAMESPACE, f"{user_id}:{document_id}:{chunk_index}"))


@dataclass
class ChunkItem:
    """A single chunk ready to be stored."""

    text: str
    chunk_index: int
    page: Optional[int]
    embedding: List[float]


@dataclass
class SearchHit:
    """A retrieved chunk with a cosine similarity score in ``[-1, 1]``."""

    text: str
    score: float
    filename: str
    document_id: str
    chunk_index: int
    page: Optional[int]


def _normalize(vector: List[float]) -> np.ndarray:
    array = np.asarray(vector, dtype="float32")
    norm = float(np.linalg.norm(array))
    if norm == 0.0:
        return array
    return np.asarray(array / norm, dtype="float32")


class BaseVectorStore(ABC):
    """Common interface implemented by Qdrant and the local fallback."""

    name = "base"

    def __init__(self, embedding_model: str, embedding_dim: int = 0):
        self.embedding_model = embedding_model
        self.embedding_dim = embedding_dim

    @abstractmethod
    async def ensure_ready(self, embedding_model: str, embedding_dim: int) -> None:
        """Create/validate the backing collection for the given embedding config."""

    @abstractmethod
    async def upsert(
        self, user_id: str, document_id: str, filename: str, items: List[ChunkItem]
    ) -> int:
        """Insert or overwrite chunks for a document. Returns points written."""

    @abstractmethod
    async def search(
        self, user_id: str, query_embedding: List[float], top_k: int
    ) -> List[SearchHit]:
        """Return top-k chunks belonging to ``user_id`` only."""

    @abstractmethod
    async def delete_document(self, user_id: str, document_id: str) -> int:
        """Delete all chunks for one document owned by ``user_id``."""

    @abstractmethod
    async def get_stats(self, user_id: Optional[str] = None) -> dict:
        """Return vector counts (optionally scoped to a user)."""

    async def close(self) -> None:  # pragma: no cover - overridden by Qdrant
        return None

    def _validate(self, embedding_model: str, embedding_dim: int) -> None:
        if self.embedding_dim and embedding_dim and embedding_dim != self.embedding_dim:
            raise UpstreamServiceError(
                "Embedding dimension mismatch: collection expects "
                f"{self.embedding_dim}, got {embedding_dim}. Re-create the "
                "collection or restore the original embedding model.",
                service="vector_store",
                status_code=500,
            )
        if self.embedding_model and embedding_model and embedding_model != self.embedding_model:
            raise UpstreamServiceError(
                "Embedding model mismatch: collection was built with "
                f"'{self.embedding_model}', got '{embedding_model}'. Refusing to "
                "mix embeddings from different models.",
                service="vector_store",
                status_code=500,
            )


class QdrantVectorStore(BaseVectorStore):
    """Qdrant-backed store with strict per-user payload filtering."""

    name = "qdrant"

    def __init__(self, url: str, api_key: str, collection: str, embedding_model: str):
        super().__init__(embedding_model, config.get_embedding_dimension(embedding_model))
        self.url = url
        self.api_key = api_key
        self.collection = collection
        self.meta_collection = f"{collection}__meta"
        self._client = None
        self._ready = False
        self._lock = asyncio.Lock()

    @property
    def client(self):
        if self._client is None:
            try:
                from qdrant_client import AsyncQdrantClient
            except ImportError as exc:  # pragma: no cover
                raise ImportError(
                    "qdrant-client not installed. Install with: pip install qdrant-client"
                ) from exc
            self._client = AsyncQdrantClient(
                url=self.url,
                api_key=self.api_key or None,
                timeout=config.UPSTREAM_TIMEOUT_SECONDS,
            )
        return self._client

    async def ensure_ready(self, embedding_model: str, embedding_dim: int) -> None:
        from qdrant_client import models

        async with self._lock:
            if (
                self._ready
                and embedding_model == self.embedding_model
                and embedding_dim == self.embedding_dim
            ):
                return
            self._validate(embedding_model, embedding_dim)

            try:
                client = self.client

                if not await client.collection_exists(self.collection):
                    if not embedding_dim:
                        raise UpstreamServiceError(
                            "Cannot create vector collection with unknown embedding dimension.",
                            service="vector_store",
                            status_code=500,
                        )
                    await client.create_collection(
                        collection_name=self.collection,
                        vectors_config=models.VectorParams(
                            size=embedding_dim, distance=models.Distance.COSINE
                        ),
                    )
                    logger.info(
                        "Created Qdrant collection '%s' (dim=%s)",
                        self.collection,
                        embedding_dim,
                    )

                info = await client.get_collection(self.collection)
                vectors_config = info.config.params.vectors
                stored_dim = getattr(vectors_config, "size", None)
                if stored_dim and embedding_dim and stored_dim != embedding_dim:
                    raise UpstreamServiceError(
                        f"Qdrant collection '{self.collection}' stores {stored_dim}-dim "
                        f"vectors but the embedding model produces {embedding_dim}. "
                        "Refusing to mix dimensions.",
                        service="vector_store",
                        status_code=500,
                    )

                self.embedding_model = embedding_model or self.embedding_model
                self.embedding_dim = stored_dim or embedding_dim or self.embedding_dim
                await self._ensure_meta()
                self._ready = True
            except UpstreamServiceError:
                raise
            except Exception as exc:
                logger.error("Qdrant connection/initialization failed: %s", exc)
                raise UpstreamServiceError(
                    "Vector store is unavailable. Please retry shortly.",
                    service="qdrant",
                    status_code=503,
                ) from exc

    async def _ensure_meta(self) -> None:
        from qdrant_client import models

        client = self.client
        if not await client.collection_exists(self.meta_collection):
            await client.create_collection(
                collection_name=self.meta_collection,
                vectors_config=models.VectorParams(size=1, distance=models.Distance.COSINE),
            )
            await client.upsert(
                collection_name=self.meta_collection,
                points=[
                    models.PointStruct(
                        id=_META_ID,
                        vector=[0.0],
                        payload={
                            "embedding_model": self.embedding_model,
                            "embedding_dim": self.embedding_dim,
                        },
                    )
                ],
                wait=True,
            )
            return

        records = await client.retrieve(
            collection_name=self.meta_collection, ids=[_META_ID], with_payload=True
        )
        stored_model = (records[0].payload or {}).get("embedding_model") if records else None
        if stored_model and self.embedding_model and stored_model != self.embedding_model:
            raise UpstreamServiceError(
                f"Qdrant collection was built with embedding model '{stored_model}' "
                f"but '{self.embedding_model}' is configured. Refusing to query.",
                service="vector_store",
                status_code=500,
            )

    async def upsert(
        self, user_id: str, document_id: str, filename: str, items: List[ChunkItem]
    ) -> int:
        if not items:
            return 0
        from qdrant_client import models

        points = [
            models.PointStruct(
                id=point_id(user_id, document_id, item.chunk_index),
                vector=item.embedding,
                payload={
                    "user_id": user_id,
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": item.chunk_index,
                    "page": item.page,
                    "text": item.text,
                    "embedding_model": self.embedding_model,
                    "embedding_dim": self.embedding_dim,
                },
            )
            for item in items
        ]
        try:
            await self.client.upsert(collection_name=self.collection, points=points, wait=True)
        except Exception as exc:
            logger.error("Qdrant upsert failed: %s", exc)
            raise UpstreamServiceError(
                "Failed to write vectors to the vector store.",
                service="qdrant",
                status_code=503,
            ) from exc
        return len(points)

    async def search(
        self, user_id: str, query_embedding: List[float], top_k: int
    ) -> List[SearchHit]:
        from qdrant_client import models

        query_filter = models.Filter(
            must=[models.FieldCondition(key="user_id", match=models.MatchValue(value=user_id))]
        )
        try:
            if hasattr(self.client, "query_points"):
                response = await self.client.query_points(
                    collection_name=self.collection,
                    query=query_embedding,
                    query_filter=query_filter,
                    limit=top_k,
                    with_payload=True,
                )
                points = response.points
            else:  # pragma: no cover - older qdrant-client
                points = await self.client.search(
                    collection_name=self.collection,
                    query_vector=query_embedding,
                    query_filter=query_filter,
                    limit=top_k,
                    with_payload=True,
                )
        except Exception as exc:
            logger.error("Qdrant search failed: %s", exc)
            raise UpstreamServiceError(
                "Failed to query the vector store.",
                service="qdrant",
                status_code=503,
            ) from exc

        return [
            SearchHit(
                text=(point.payload or {}).get("text", ""),
                score=float(point.score),
                filename=(point.payload or {}).get("filename", "unknown"),
                document_id=(point.payload or {}).get("document_id", ""),
                chunk_index=int((point.payload or {}).get("chunk_index", 0)),
                page=(point.payload or {}).get("page"),
            )
            for point in points
        ]

    async def delete_document(self, user_id: str, document_id: str) -> int:
        from qdrant_client import models

        selector = models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(key="user_id", match=models.MatchValue(value=user_id)),
                    models.FieldCondition(
                        key="document_id", match=models.MatchValue(value=document_id)
                    ),
                ]
            )
        )
        try:
            if not await self.client.collection_exists(self.collection):
                return 0
            await self.client.delete(
                collection_name=self.collection, points_selector=selector, wait=True
            )
        except Exception as exc:
            logger.error("Qdrant delete failed: %s", exc)
            raise UpstreamServiceError(
                "Failed to delete vectors from the vector store.",
                service="qdrant",
                status_code=503,
            ) from exc
        return 1

    async def get_stats(self, user_id: Optional[str] = None) -> dict:
        from qdrant_client import models

        empty = {
            "backend": "qdrant",
            "total_vectors": 0,
            "scoped_vectors": 0,
            "embedding_model": self.embedding_model,
            "embedding_dim": self.embedding_dim,
            "collection": self.collection,
        }
        try:
            if not await self.client.collection_exists(self.collection):
                return empty

            total = await self.client.count(collection_name=self.collection, exact=True)
            scoped = total.count
            if user_id is not None:
                scoped_result = await self.client.count(
                    collection_name=self.collection,
                    count_filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="user_id", match=models.MatchValue(value=user_id)
                            )
                        ]
                    ),
                    exact=True,
                )
                scoped = scoped_result.count
        except Exception as exc:
            logger.error("Qdrant count failed: %s", exc)
            raise UpstreamServiceError(
                "Failed to read vector store statistics.",
                service="qdrant",
                status_code=503,
            ) from exc

        return {
            "backend": "qdrant",
            "total_vectors": total.count,
            "scoped_vectors": scoped,
            "embedding_model": self.embedding_model,
            "embedding_dim": self.embedding_dim,
            "collection": self.collection,
        }

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None
        self._ready = False


class FaissVectorStore(BaseVectorStore):
    """Local numpy vector store for development.

    Search uses normalized inner product (cosine similarity), matching Qdrant.
    Mutation operations are serialized with an async lock and their disk I/O is
    pushed to a worker thread.
    """

    name = "faiss"

    def __init__(self, index_path: Path, metadata_path: Path, embedding_model: str):
        super().__init__(embedding_model, config.get_embedding_dimension(embedding_model))
        self.index_path = Path(index_path)
        self.metadata_path = Path(metadata_path)
        self.vectors_path = self.index_path.with_suffix(".vectors.npy")
        self._lock = asyncio.Lock()
        self._ids: List[str] = []
        self._payloads: Dict[str, dict] = {}
        self._vectors: Dict[str, np.ndarray] = {}
        self._matrix: np.ndarray = np.empty((0, self.embedding_dim or 0), dtype="float32")
        self._load()

    def _load(self) -> None:
        if not self.metadata_path.exists():
            return
        try:
            with open(self.metadata_path, "r") as handle:
                meta = json.load(handle)
            self.embedding_model = meta.get("embedding_model") or self.embedding_model
            self.embedding_dim = int(meta.get("embedding_dim") or self.embedding_dim or 0)
            self._ids = list(meta.get("ids", []))
            self._payloads = dict(meta.get("payloads", {}))
            if self.vectors_path.exists() and self._ids:
                matrix = np.load(self.vectors_path).astype("float32")
                self._matrix = matrix
                self._vectors = {
                    pid: matrix[index].copy() for index, pid in enumerate(self._ids)
                }
            else:
                self._matrix = np.empty((0, self.embedding_dim or 0), dtype="float32")
            logger.info("Loaded local vector store with %s vectors", len(self._ids))
        except Exception as exc:  # pragma: no cover - defensive
            logger.error("Failed to load local vector store: %s", exc)
            self._ids = []
            self._payloads = {}
            self._vectors = {}
            self._matrix = np.empty((0, self.embedding_dim or 0), dtype="float32")

    def _save(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.metadata_path, "w") as handle:
            json.dump(
                {
                    "embedding_model": self.embedding_model,
                    "embedding_dim": self.embedding_dim,
                    "ids": self._ids,
                    "payloads": self._payloads,
                },
                handle,
            )
        np.save(self.vectors_path, self._matrix)

    def _rebuild(self) -> None:
        self._ids = list(self._vectors.keys())
        if not self._ids:
            self._matrix = np.empty((0, self.embedding_dim or 0), dtype="float32")
            return
        self._matrix = np.vstack([self._vectors[pid] for pid in self._ids]).astype("float32")

    async def ensure_ready(self, embedding_model: str, embedding_dim: int) -> None:
        async with self._lock:
            self._validate(embedding_model, embedding_dim)
            if not self.embedding_dim and embedding_dim:
                self.embedding_dim = embedding_dim
            self.embedding_model = self.embedding_model or embedding_model

    async def upsert(
        self, user_id: str, document_id: str, filename: str, items: List[ChunkItem]
    ) -> int:
        if not items:
            return 0

        def _apply() -> int:
            if not self.embedding_dim and items:
                self.embedding_dim = len(items[0].embedding)
            for item in items:
                if self.embedding_dim and len(item.embedding) != self.embedding_dim:
                    raise UpstreamServiceError(
                        "Embedding dimension mismatch while writing to the local store.",
                        service="vector_store",
                        status_code=500,
                    )
                pid = point_id(user_id, document_id, item.chunk_index)
                self._payloads[pid] = {
                    "user_id": user_id,
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": item.chunk_index,
                    "page": item.page,
                    "text": item.text,
                    "embedding_model": self.embedding_model,
                    "embedding_dim": self.embedding_dim,
                }
                self._vectors[pid] = _normalize(item.embedding)
            self._rebuild()
            self._save()
            return len(items)

        async with self._lock:
            return await asyncio.to_thread(_apply)

    async def search(
        self, user_id: str, query_embedding: List[float], top_k: int
    ) -> List[SearchHit]:
        async with self._lock:
            if not self._ids or self._matrix.size == 0:
                return []
            query = _normalize(query_embedding)
            scores = self._matrix @ query
            candidates = [
                (index, float(scores[index]))
                for index, pid in enumerate(self._ids)
                if self._payloads[pid].get("user_id") == user_id
            ]
            candidates.sort(key=lambda pair: pair[1], reverse=True)
            hits: List[SearchHit] = []
            for index, score in candidates[:top_k]:
                payload = self._payloads[self._ids[index]]
                hits.append(
                    SearchHit(
                        text=payload.get("text", ""),
                        score=score,
                        filename=payload.get("filename", "unknown"),
                        document_id=payload.get("document_id", ""),
                        chunk_index=int(payload.get("chunk_index", 0)),
                        page=payload.get("page"),
                    )
                )
            return hits

    async def delete_document(self, user_id: str, document_id: str) -> int:
        def _apply() -> int:
            removed = [
                pid
                for pid, payload in self._payloads.items()
                if payload.get("user_id") == user_id
                and payload.get("document_id") == document_id
            ]
            for pid in removed:
                self._payloads.pop(pid, None)
                self._vectors.pop(pid, None)
            if removed:
                self._rebuild()
                self._save()
            return len(removed)

        async with self._lock:
            return await asyncio.to_thread(_apply)

    async def get_stats(self, user_id: Optional[str] = None) -> dict:
        async with self._lock:
            if user_id is None:
                scoped = len(self._ids)
            else:
                scoped = sum(
                    1
                    for payload in self._payloads.values()
                    if payload.get("user_id") == user_id
                )
            return {
                "backend": "faiss",
                "total_vectors": len(self._ids),
                "scoped_vectors": scoped,
                "embedding_model": self.embedding_model,
                "embedding_dim": self.embedding_dim,
            }


def build_vector_store() -> BaseVectorStore:
    """Construct the configured vector store backend."""
    if config.VECTOR_STORE == "qdrant":
        return QdrantVectorStore(
            url=config.QDRANT_URL,
            api_key=config.QDRANT_API_KEY,
            collection=config.QDRANT_COLLECTION,
            embedding_model=config.OPENAI_EMBEDDING_MODEL,
        )
    return FaissVectorStore(
        index_path=config.FAISS_INDEX_PATH,
        metadata_path=config.FAISS_METADATA_PATH,
        embedding_model=config.OPENAI_EMBEDDING_MODEL,
    )
