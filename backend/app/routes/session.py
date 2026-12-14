"""
Session management routes.
Handles chat session lifecycle and history.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional

from app.dependencies.auth import get_tenant_scope
from app.dependencies.services import get_chat_service
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/session", tags=["session"])


# === Pydantic models for requests/responses ===

class SessionRequest(BaseModel):
    """Request to create a new session"""
    title: Optional[str] = Field(None, description="Session title (auto-generated if not provided)")


class SessionResponse(BaseModel):
    """Session response model"""
    id: str = Field(..., description="Session ID")
    title: str = Field(..., description="Session title")
    created_at: str = Field(..., description="Creation time")
    updated_at: str = Field(..., description="Last update time")


class MessageResponse(BaseModel):
    """Message response model"""
    id: str = Field(..., description="Message ID")
    question: str = Field(..., description="User's question")
    answer: str = Field(..., description="LLM answer")
    sources: List[str] = Field(default=[], description="Document sources")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")
    created_at: str = Field(..., description="Message timestamp")


# === Routes ===

@router.post("/new", response_model=SessionResponse)
async def create_session(
    request: SessionRequest,
    user_id: str = Depends(get_tenant_scope),
    chat_service: ChatService = Depends(get_chat_service),
) -> SessionResponse:
    """
    Create a new chat session for the current user.
    """
    try:
        title = request.title or "New Conversation"
        session = await chat_service.create_session(title, user_id)
        return SessionResponse(
            id=str(session.id),
            title=session.title,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
        )
    except Exception as e:
        logger.error("Error creating session: %s", e)
        raise HTTPException(status_code=500, detail="Error creating session")


@router.get("", response_model=List[SessionResponse])
async def get_all_sessions(
    user_id: str = Depends(get_tenant_scope),
    chat_service: ChatService = Depends(get_chat_service),
) -> List[SessionResponse]:
    """
    Retrieve all chat sessions for the current user (newest first).
    """
    try:
        sessions = await chat_service.get_all_sessions(user_id)
        return [
            SessionResponse(
                id=str(session.id),
                title=session.title,
                created_at=session.created_at.isoformat(),
                updated_at=session.updated_at.isoformat(),
            )
            for session in sessions
        ]
    except Exception as e:
        logger.error("Error retrieving sessions: %s", e)
        raise HTTPException(status_code=500, detail="Error retrieving sessions")


@router.get("/{session_id}", response_model=dict)
async def get_session_history(
    session_id: str,
    user_id: str = Depends(get_tenant_scope),
    chat_service: ChatService = Depends(get_chat_service),
) -> dict:
    """
    Get chat history for a session owned by the current user.
    """
    try:
        session = await chat_service.get_session(session_id, user_id)
        messages = await chat_service.get_session_messages(session_id, user_id)
        return {
            "session": SessionResponse(
                id=str(session.id),
                title=session.title,
                created_at=session.created_at.isoformat(),
                updated_at=session.updated_at.isoformat(),
            ),
            "messages": [
                MessageResponse(
                    id=str(msg.id),
                    question=msg.question,
                    answer=msg.answer,
                    sources=msg.sources,
                    confidence=msg.confidence,
                    created_at=msg.created_at.isoformat(),
                )
                for msg in messages
            ],
        }
    except ValueError as e:
        logger.warning("Session not found: %s", session_id)
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error retrieving session history: %s", e)
        raise HTTPException(status_code=500, detail="Error retrieving session history")


@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    user_id: str = Depends(get_tenant_scope),
    chat_service: ChatService = Depends(get_chat_service),
) -> dict:
    """
    Delete a session and all its messages (owned by the current user).
    """
    try:
        await chat_service.delete_session(session_id, user_id)
        return {"success": True, "message": f"Session {session_id} and all messages deleted"}
    except ValueError as e:
        logger.warning("Session not found: %s", session_id)
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error deleting session: %s", e)
        raise HTTPException(status_code=500, detail="Error deleting session")
