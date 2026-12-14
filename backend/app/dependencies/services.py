"""Application-scoped service factories and FastAPI dependencies.

Heavyweight objects (embedding client, vector store, LLM client) are created
once per process and cached on ``app.state`` instead of being rebuilt on every
request.
"""
import logging

from fastapi import Depends, Request

from app import config
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.rag_service import RAGService
from app.services.usage_service import UsageService
from app.services.voice_service import SpeechToTextService, TextToSpeechService
from app.utils.embeddings import EmbeddingGenerator
from app.utils.vector_store import BaseVectorStore, build_vector_store

logger = logging.getLogger(__name__)


def create_llm_client():
    """Create the async Groq client (OpenAI-compatible endpoint)."""
    from openai import AsyncOpenAI

    return AsyncOpenAI(
        api_key=config.GROQ_API_KEY,
        base_url=config.GROQ_BASE_URL,
        max_retries=config.LLM_MAX_RETRIES,
        timeout=config.UPSTREAM_TIMEOUT_SECONDS,
    )


def build_rag_service() -> RAGService:
    """Construct a fully wired RAG service."""
    embedding_generator = EmbeddingGenerator(
        api_key=config.OPENAI_API_KEY,
        model=config.OPENAI_EMBEDDING_MODEL,
    )
    vector_store = build_vector_store()
    return RAGService(
        embedding_generator=embedding_generator,
        vector_store=vector_store,
        llm_client=create_llm_client(),
        llm_model=config.GROQ_MODEL,
        chunk_size_tokens=config.CHUNK_SIZE_TOKENS,
        chunk_overlap_tokens=config.CHUNK_OVERLAP_TOKENS,
        top_k=config.TOP_K_RESULTS,
        max_context_tokens=config.MAX_CONTEXT_TOKENS,
        max_output_tokens=config.LLM_MAX_TOKENS,
        temperature=config.LLM_TEMPERATURE,
    )


async def init_services(app) -> None:
    """Initialize application-scoped services once at startup."""
    if getattr(app.state, "rag_service", None) is None:
        app.state.rag_service = build_rag_service()
        logger.info("Initialized RAG service (vector store=%s)", config.VECTOR_STORE)


async def close_services(app) -> None:
    """Release clients held by application-scoped services."""
    rag_service = getattr(app.state, "rag_service", None)
    if rag_service is None:
        return
    try:
        await rag_service.embedding_generator.close()
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Error closing embedding client: %s", exc)
    try:
        await rag_service.vector_store.close()
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Error closing vector store: %s", exc)
    try:
        await rag_service.llm_client.close()
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Error closing LLM client: %s", exc)
    try:
        stt_service = getattr(app.state, "stt_service", None)
        if stt_service is not None:
            await stt_service.close()
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Error closing STT client: %s", exc)
    app.state.stt_service = None
    app.state.rag_service = None


def _get_or_build_rag(request: Request) -> RAGService:
    rag_service = getattr(request.app.state, "rag_service", None)
    if rag_service is None:
        rag_service = build_rag_service()
        request.app.state.rag_service = rag_service
    return rag_service


def get_rag_service(request: Request) -> RAGService:
    return _get_or_build_rag(request)


def get_vector_store(rag_service: RAGService = Depends(get_rag_service)) -> BaseVectorStore:
    return rag_service.vector_store


def get_document_service() -> DocumentService:
    """Stateless per-request document service (cheap to construct)."""
    return DocumentService()


def get_chat_service(rag_service: RAGService = Depends(get_rag_service)) -> ChatService:
    return ChatService(rag_service)


def get_usage_service() -> UsageService:
    return UsageService()


def get_tts_service() -> TextToSpeechService:
    return TextToSpeechService(
        api_key=config.ELEVENLABS_API_KEY,
        voice_id=config.ELEVENLABS_VOICE_ID,
        model=config.ELEVENLABS_MODEL,
    )


def get_stt_service(request: Request) -> SpeechToTextService:
    stt_service = getattr(request.app.state, "stt_service", None)
    if stt_service is None:
        stt_service = SpeechToTextService(
            openai_api_key=config.OPENAI_API_KEY,
            model=config.WHISPER_MODEL,
        )
        request.app.state.stt_service = stt_service
    return stt_service
