"""Document management service.

Ownership is enforced here: every query is scoped to a ``user_id`` and
cross-tenant lookups raise the same "not found" error to avoid ID enumeration.
"""
from beanie import SortDirection
import logging
from pathlib import Path
from typing import List

from bson import ObjectId
from bson.errors import InvalidId

from app.db.models import Document
from app.utils.vector_store import BaseVectorStore

logger = logging.getLogger(__name__)


class DocumentService:
    """Manages document metadata and tracking for a single user."""

    async def create_pending(
        self,
        user_id: str,
        filename: str,
        file_path: str,
        file_size: int,
    ) -> Document:
        """Create a document row in ``processing`` state before indexing."""
        document = Document(
            user_id=user_id,
            filename=filename,
            file_path=file_path,
            chunk_count=0,
            file_size=file_size,
            status="processing",
            embedding_count=0,
        )
        await document.save()
        logger.info("Created pending document %s for user %s", document.id, user_id)
        return document

    async def mark_processing(self, document: Document) -> Document:
        document.status = "processing"
        await document.save()
        return document

    async def mark_processed(
        self, document: Document, chunk_count: int, embedding_count: int
    ) -> Document:
        document.chunk_count = chunk_count
        document.embedding_count = embedding_count
        document.status = "success"
        await document.save()
        return document

    async def mark_failed(self, document: Document) -> Document:
        document.status = "failed"
        await document.save()
        return document

    async def get_all_documents(self, user_id: str) -> List[Document]:
        """Retrieve all documents owned by ``user_id`` (newest first)."""
        documents = await Document.find(Document.user_id == user_id).sort(
            [("uploaded_at", SortDirection.DESCENDING)]
        ).to_list()
        logger.info("Retrieved %s documents for user %s", len(documents), user_id)
        return documents

    async def get_document(self, doc_id: str, user_id: str) -> Document:
        """Retrieve one document owned by ``user_id`` or raise ``ValueError``."""
        try:
            obj_id = ObjectId(doc_id) if isinstance(doc_id, str) else doc_id
        except (InvalidId, TypeError) as exc:
            raise ValueError(f"Document {doc_id} not found") from exc

        document = await Document.find_one(
            Document.id == obj_id, Document.user_id == user_id
        )
        if not document:
            raise ValueError(f"Document {doc_id} not found")
        return document

    async def get_documents_count(self, user_id: str) -> int:
        count = await Document.find(Document.user_id == user_id).count()
        logger.info("User %s has %s documents", user_id, count)
        return count

    async def get_document_stats(self, user_id: str) -> dict:
        documents = await self.get_all_documents(user_id)
        total_size = sum(doc.file_size for doc in documents)
        total_chunks = sum(doc.chunk_count for doc in documents)
        total_embeddings = sum(doc.embedding_count for doc in documents)
        return {
            "total_documents": len(documents),
            "total_size_bytes": total_size,
            "total_chunks": total_chunks,
            "total_embeddings": total_embeddings,
            "average_file_size": total_size / len(documents) if documents else 0,
            "average_chunks_per_doc": total_chunks / len(documents) if documents else 0,
        }

    async def reindex_document(
        self, doc_id: str, user_id: str, rag_service, vector_store: BaseVectorStore
    ) -> Document:
        """Re-run extraction/embedding for an existing PDF owned by ``user_id``."""
        document = await self.get_document(doc_id, user_id)
        stored = Path(document.file_path)
        if not stored.exists():
            await self.mark_failed(document)
            raise ValueError("Stored PDF is no longer available; please upload it again")

        await self.mark_processing(document)
        await vector_store.delete_document(user_id, str(document.id))

        try:
            result = await rag_service.process_document(
                file_path=stored,
                filename=document.filename,
                user_id=user_id,
                document_id=str(document.id),
            )
        except Exception:
            await self.mark_failed(document)
            raise

        return await self.mark_processed(
            document,
            chunk_count=result["chunks_created"],
            embedding_count=result["chunks_created"],
        )

    async def delete_document(
        self, doc_id: str, user_id: str, vector_store: BaseVectorStore
    ) -> Document:
        """Delete a document's vectors, stored file, and Mongo row."""
        document = await self.get_document(doc_id, user_id)

        await vector_store.delete_document(user_id, str(document.id))

        try:
            Path(document.file_path).unlink(missing_ok=True)
        except OSError as exc:  # pragma: no cover - best effort
            logger.warning("Could not remove stored file %s: %s", document.file_path, exc)

        await document.delete()
        logger.info("Deleted document %s for user %s", doc_id, user_id)
        return document
