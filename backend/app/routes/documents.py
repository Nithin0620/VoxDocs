"""Document management routes scoped to the authenticated user."""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db.models import User
from app.dependencies.auth import require_current_user
from app.dependencies.services import get_document_service, get_vector_store
from app.services.document_service import DocumentService
from app.utils.errors import UpstreamServiceError
from app.utils.vector_store import BaseVectorStore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentResponse(BaseModel):
    """Document response model"""

    id: str = Field(..., description="Document ID")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Storage path")
    uploaded_at: str = Field(..., description="Upload timestamp")
    chunk_count: int = Field(..., description="Number of chunks")
    file_size: int = Field(..., description="File size in bytes")
    embedding_count: int = Field(..., description="Number of embeddings")
    status: str = Field(..., description="Processing status")


class DocumentStatistics(BaseModel):
    """Document statistics"""

    total_documents: int
    total_size_bytes: int
    total_chunks: int
    total_embeddings: int
    average_file_size: float
    average_chunks_per_doc: float


def _serialize(document) -> DocumentResponse:
    return DocumentResponse(
        id=str(document.id),
        filename=document.filename,
        file_path=document.file_path,
        uploaded_at=document.uploaded_at.isoformat(),
        chunk_count=document.chunk_count,
        file_size=document.file_size,
        embedding_count=document.embedding_count,
        status=document.status,
    )


@router.get("", response_model=List[DocumentResponse])
async def get_all_documents(
    current_user: User = Depends(require_current_user),
    document_service: DocumentService = Depends(get_document_service),
) -> List[DocumentResponse]:
    """Retrieve all documents owned by the current user (newest first)."""
    try:
        documents = await document_service.get_all_documents(str(current_user.id))
        return [_serialize(document) for document in documents]
    except Exception as exc:
        logger.error("Error retrieving documents: %s", exc)
        raise HTTPException(status_code=500, detail="Error retrieving documents") from exc


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    current_user: User = Depends(require_current_user),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    """Get one document owned by the current user."""
    try:
        document = await document_service.get_document(doc_id, str(current_user.id))
        return _serialize(document)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("Error retrieving document: %s", exc)
        raise HTTPException(status_code=500, detail="Error retrieving document") from exc


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: str,
    current_user: User = Depends(require_current_user),
    document_service: DocumentService = Depends(get_document_service),
    vector_store: BaseVectorStore = Depends(get_vector_store),
) -> dict:
    """Delete a document, its vectors, and its stored file."""
    try:
        await document_service.delete_document(doc_id, str(current_user.id), vector_store)
        return {"success": True, "message": f"Document {doc_id} deleted"}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UpstreamServiceError:
        raise
    except Exception as exc:
        logger.error("Error deleting document: %s", exc)
        raise HTTPException(status_code=500, detail="Error deleting document") from exc


@router.get("/stats/overview", response_model=DocumentStatistics)
async def get_document_statistics(
    current_user: User = Depends(require_current_user),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentStatistics:
    """Get document statistics for the current user."""
    try:
        stats = await document_service.get_document_stats(str(current_user.id))
        return DocumentStatistics(**stats)
    except Exception as exc:
        logger.error("Error retrieving statistics: %s", exc)
        raise HTTPException(status_code=500, detail="Error retrieving statistics") from exc
