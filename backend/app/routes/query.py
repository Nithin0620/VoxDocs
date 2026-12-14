"""
Document query routes.
Handles question answering based on uploaded documents.
Integrates with chat session management via ChatService.
"""
import logging
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from app.dependencies.auth import get_tenant_scope
from app.dependencies.services import (
    get_chat_service,
    get_rag_service,
    get_tts_service,
    get_usage_service,
)
from app.models.request_models import QuestionRequest
from app.models.response_models import AnswerResponse
from app.services.rag_service import RAGService
from app.services.voice_service import TextToSpeechService
from app.services.chat_service import ChatService
from app.services.usage_service import UsageService
from app.utils.errors import UpstreamServiceError
from app.utils.audio import user_audio_dir
from app.utils.file_loader import count_tokens
from app import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ask", tags=["query"])


# === Pydantic models ===

class SessionQuestionRequest(BaseModel):
    """Request model for asking questions with session context"""
    session_id: Optional[str] = Field(None, description="Session ID for conversation tracking")
    question: str = Field(..., min_length=1, max_length=500, description="Question to ask")
    include_audio: Optional[bool] = Field(default=False, description="Whether to include audio response")


# === Routes ===

@router.post("/", response_model=AnswerResponse)
async def ask_question(
    request: QuestionRequest,
    user_id: str = Depends(get_tenant_scope),
    rag_service: RAGService = Depends(get_rag_service),
    tts_service: TextToSpeechService = Depends(get_tts_service),
    usage_service: UsageService = Depends(get_usage_service),
) -> AnswerResponse:
    """
    Ask a question about the uploaded documents and get an answer.
    (Legacy endpoint - use /ask-with-session for session tracking)
    
    Request body:
    - **question**: The question to ask (required)
    - **include_audio**: Whether to return an audio response (optional)
    
    Returns:
    - **answer**: The generated answer based on documents
    - **sources**: List of document sources used
    - **audio_url**: URL to audio response (if requested)
    - **confidence**: Confidence score of the answer (0-1)
    
    Raises:
    - 400: Invalid request
    - 404: No documents uploaded yet
    - 500: Processing error
    """
    try:
        # Validate request
        if not request.question.strip():
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty"
            )

        await usage_service.enforce(user_id, chat=1)

        # Query documents scoped to the current user
        answer, sources, confidence = await rag_service.query(
            request.question, user_id
        )
        await usage_service.record_tokens(
            user_id, count_tokens(request.question) + count_tokens(answer)
        )

        if not sources:
            logger.warning("No relevant documents found")
            return AnswerResponse(
                answer="No relevant documents found. Please upload documents first.",
                sources=[],
                audio_url=None,
                confidence=0.0,
            )

        audio_url = None
        if request.include_audio:
            try:
                logger.info("Generating audio response")
                audio_path = user_audio_dir(user_id, create=True) / f"answer_{uuid.uuid4().hex}.mp3"
                audio_path, _ = await tts_service.synthesize_speech(answer, audio_path)
                audio_url = config.build_audio_url(audio_path.name)
                logger.info("Generated audio response: %s", audio_url)
            except Exception as exc:
                logger.error("Error generating audio: %s", exc)
                audio_url = None

        return AnswerResponse(
            answer=answer,
            sources=sources,
            audio_url=audio_url,
            confidence=confidence,
        )

    except HTTPException:
        raise
    except UpstreamServiceError:
        raise
    except Exception as exc:
        logger.error("Error processing question: %s", exc)
        raise HTTPException(
            status_code=500, detail="Error processing question"
        ) from exc


@router.post("/session", response_model=AnswerResponse)
async def ask_question_with_session(
    request: SessionQuestionRequest,
    user_id: str = Depends(get_tenant_scope),
    rag_service: RAGService = Depends(get_rag_service),
    tts_service: TextToSpeechService = Depends(get_tts_service),
    chat_service: ChatService = Depends(get_chat_service),
    usage_service: UsageService = Depends(get_usage_service),
) -> AnswerResponse:
    """
    Ask a question with session context.
    Stores Q&A in MongoDB Atlas and maintains chat history.
    
    Request body:
    - **session_id**: Session ID (required for tracking)
    - **question**: The question to ask (required)
    - **include_audio**: Whether to return audio (optional)
    
    Returns:
    - **answer**: The generated answer
    - **sources**: Document sources used
    - **audio_url**: Audio response URL (if requested)
    - **confidence**: Answer confidence score
    
    Raises:
    - 400: Invalid request
    - 404: Session or documents not found
    - 500: Processing error
    """
    try:
        # Validate request
        if not request.question.strip():
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty"
            )

        if not request.session_id:
            raise HTTPException(
                status_code=400,
                detail="session_id is required"
            )

        logger.info("Processing question for session: %s", request.session_id)

        # Verify session exists and belongs to the current user
        try:
            session = await chat_service.get_session(request.session_id, user_id)
        except ValueError:
            logger.warning("Session not found: %s", request.session_id)
            raise HTTPException(
                status_code=404,
                detail=f"Session {request.session_id} not found"
            )

        await usage_service.enforce(user_id, chat=1)

        # Query documents scoped to the current user
        answer, sources, confidence = await rag_service.query(
            request.question, user_id
        )
        await usage_service.record_tokens(
            user_id, count_tokens(request.question) + count_tokens(answer)
        )

        if not sources:
            logger.warning("No relevant documents found")
            return AnswerResponse(
                answer="No relevant documents found. Please upload documents first.",
                sources=[],
                audio_url=None,
                confidence=0.0,
            )

        audio_url = None
        if request.include_audio:
            try:
                logger.info("Generating audio response")
                audio_path = user_audio_dir(user_id, create=True) / f"answer_{uuid.uuid4().hex}.mp3"
                audio_path, _ = await tts_service.synthesize_speech(answer, audio_path)
                audio_url = config.build_audio_url(audio_path.name)
                logger.info("Generated audio response: %s", audio_url)
            except Exception as exc:
                logger.error("Error generating audio: %s", exc)
                audio_url = None

        # Store message in database
        try:
            logger.info("Storing message in database")
            await chat_service.add_message(
                session_id=request.session_id,
                user_id=user_id,
                question=request.question,
                answer=answer,
                sources=sources,
                confidence=confidence
            )
            
            # Auto-generate session title if it's the first message
            if session.title == "New Conversation":
                await chat_service.auto_generate_session_title(
                    request.session_id, user_id
                )
            
            logger.info("Message stored successfully for session: %s", request.session_id)
        except ValueError:
            raise
        except Exception as e:
            logger.error("Error storing message: %s", e)
            # Don't fail the request if storage fails, just log it
            pass

        return AnswerResponse(
            answer=answer,
            sources=sources,
            audio_url=audio_url,
            confidence=confidence,
        )

    except HTTPException:
        raise
    except UpstreamServiceError:
        raise
    except Exception as exc:
        logger.error("Error processing question: %s", exc)
        raise HTTPException(
            status_code=500, detail="Error processing question"
        ) from exc
