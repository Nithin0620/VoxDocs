"""Document upload routes.

Handles PDF uploads, indexing, and document tracking.
"""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app import config
from app.db.models import User
from app.dependencies.auth import require_current_user
from app.dependencies.services import get_document_service, get_rag_service
from app.models.response_models import UploadResponse
from app.services.document_service import DocumentService
from app.services.rag_service import RAGService
from app.utils.errors import UpstreamServiceError
from app.utils.files import safe_stored_filename, sanitize_filename

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(require_current_user),
    rag_service: RAGService = Depends(get_rag_service),
    document_service: DocumentService = Depends(get_document_service),
) -> UploadResponse:
    """
    Upload and process a PDF document for the current user.

    Raises:
    - 400: Invalid file type or empty file
    - 413: File too large
    - 502/503: Upstream AI/vector service failure
    """
    try:
        if (file.content_type or "").split(";")[0] != "application/pdf":
            logger.warning("Invalid file type: %s", file.content_type)
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        content = await file.read()

        if len(content) > config.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {config.MAX_UPLOAD_SIZE / 1024 / 1024}MB",
            )
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        user_id = str(current_user.id)
        display_name = sanitize_filename(file.filename, fallback="document.pdf")
        stored_name = safe_stored_filename(file.filename, fallback="document.pdf")
        file_path = config.UPLOADS_DIR / stored_name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

        logger.info("Saved uploaded file: %s", file_path)

        document = await document_service.create_pending(
            user_id=user_id,
            filename=display_name,
            file_path=str(file_path),
            file_size=len(content),
        )

        try:
            result = await rag_service.process_document(
                file_path=file_path,
                filename=display_name,
                user_id=user_id,
                document_id=str(document.id),
            )
        except ValueError as exc:
            await document_service.mark_failed(document)
            file_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception:
            await document_service.mark_failed(document)
            file_path.unlink(missing_ok=True)
            raise

        await document_service.mark_processed(
            document,
            chunk_count=result["chunks_created"],
            embedding_count=result["chunks_created"],
        )

        return UploadResponse(
            success=result["success"],
            filename=result["filename"],
            message="Document processed successfully",
            chunks_created=result["chunks_created"],
            timestamp=datetime.now(),
        )

    except HTTPException:
        raise
    except UpstreamServiceError:
        raise
    except Exception as exc:
        logger.error("Error uploading document: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=500, detail="Error processing document"
        ) from exc


@router.get("/status")
async def upload_status(
    current_user: User = Depends(require_current_user),
    rag_service: RAGService = Depends(get_rag_service),
    document_service: DocumentService = Depends(get_document_service),
) -> dict:
    """Get document and vector-store statistics for the current user."""
    try:
        user_id = str(current_user.id)
        rag_stats = await rag_service.get_statistics(user_id)
        doc_stats = await document_service.get_document_stats(user_id)
        return {
            "status": "ready",
            "statistics": {"rag": rag_stats, "documents": doc_stats},
        }
    except UpstreamServiceError:
        raise
    except Exception as exc:
        logger.error("Error getting status: %s", exc)
        raise HTTPException(status_code=500, detail="Error retrieving status") from exc
