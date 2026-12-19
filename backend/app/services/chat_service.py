"""
Chat service for session and message management.
Orchestrates Q&A storage and retrieval with RAG pipeline.
"""
import logging
from typing import List
from datetime import datetime
from bson import ObjectId
from beanie import SortDirection
from app.db.models import Session, Message
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)


class ChatService:
    """
    Manages chat sessions and messages.
    All reads/writes are scoped to a user to enforce tenant isolation.
    """

    def __init__(self, rag_service: RAGService):
        """
        Initialize chat service.
        
        Args:
            rag_service: RAG service instance for query processing
        """
        self.rag_service = rag_service

    async def create_session(self, title: str, user_id: str) -> Session:
        """
        Create a new chat session owned by ``user_id``.
        """
        try:
            logger.info("Creating new session for user %s", user_id)
            
            session = Session(
                user_id=user_id,
                title=title,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            await session.save()
            logger.info("Session created: %s", session.id)
            
            return session
            
        except Exception as e:
            logger.error("Error creating session: %s", e)
            raise

    async def get_all_sessions(self, user_id: str) -> List[Session]:
        """
        Retrieve all chat sessions owned by ``user_id`` (newest first).
        """
        try:
            sessions = await Session.find(Session.user_id == user_id).sort(
                [("created_at", SortDirection.DESCENDING)]
            ).to_list()
            
            logger.info("Retrieved %s sessions for user %s", len(sessions), user_id)
            return sessions
            
        except Exception as e:
            logger.error("Error retrieving sessions: %s", e)
            raise

    async def get_session(self, session_id: str, user_id: str) -> Session:
        """
        Retrieve a session by ID only if it belongs to ``user_id``.
        """
        try:
            try:
                obj_id = ObjectId(session_id) if isinstance(session_id, str) else session_id
            except Exception as exc:
                raise ValueError(f"Session {session_id} not found") from exc

            session = await Session.find_one(Session.id == obj_id, Session.user_id == user_id)
            
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            logger.info("Retrieved session: %s", session_id)
            return session
            
        except ValueError:
            raise
        except Exception as e:
            logger.error("Error retrieving session: %s", e)
            raise

    async def get_session_messages(self, session_id: str, user_id: str, limit: int = None) -> List[Message]:
        """
        Retrieve messages in a session owned by ``user_id``.
        """
        try:
            logger.info("Retrieving messages for session: %s", session_id)
            
            # Validate session exists and is owned by the user
            await self.get_session(session_id, user_id)
            
            query = Message.find(Message.session_id == str(session_id), Message.user_id == user_id)
            
            if limit:
                query = query.limit(limit)
            
            messages = await query.sort(
                [("created_at", SortDirection.ASCENDING)]  # Ascending order
            ).to_list()
            
            logger.info("Retrieved %s messages for session %s", len(messages), session_id)
            return messages
            
        except ValueError:
            raise
        except Exception as e:
            logger.error("Error retrieving messages: %s", e)
            raise

    async def add_message(
        self,
        session_id: str,
        user_id: str,
        question: str,
        answer: str,
        sources: List[str],
        confidence: float
    ) -> Message:
        """
        Add a Q&A message to a session owned by ``user_id``.
        """
        try:
            session = await self.get_session(session_id, user_id)
            
            logger.info("Adding message to session: %s", session_id)
            
            message = Message(
                user_id=user_id,
                session_id=str(session_id),
                question=question,
                answer=answer,
                sources=sources,
                confidence=confidence,
                created_at=datetime.utcnow()
            )
            
            await message.save()
            
            session.updated_at = datetime.utcnow()
            await session.save()
            
            logger.info("Message added: %s", message.id)
            return message
            
        except ValueError:
            raise
        except Exception as e:
            logger.error("Error adding message: %s", e)
            raise

    async def delete_session(self, session_id: str, user_id: str) -> bool:
        """
        Delete a session and all its messages (owned by ``user_id``).
        """
        try:
            logger.info("Deleting session: %s", session_id)
            
            session = await self.get_session(session_id, user_id)
            
            await Message.find(
                Message.session_id == str(session.id), Message.user_id == user_id
            ).delete_many()
            await session.delete()
            
            logger.info("Session deleted: %s", session_id)
            return True
            
        except ValueError:
            raise
        except Exception as e:
            logger.error("Error deleting session: %s", e)
            raise

    async def get_context_for_rag(self, session_id: str, user_id: str, limit: int = 5) -> str:
        """
        Get recent conversation context for RAG (user-scoped).
        """
        try:
            messages = await self.get_session_messages(session_id, user_id, limit=limit)
            
            if not messages:
                return ""
            
            context = "Recent conversation:\n"
            for msg in messages[-limit:]:
                context += f"Q: {msg.question}\nA: {msg.answer}\n\n"
            
            return context
            
        except Exception as e:
            logger.error("Error getting RAG context: %s", e)
            return ""

    async def auto_generate_session_title(self, session_id: str, user_id: str) -> None:
        """
        Auto-generate session title from the first message (user-scoped).
        """
        try:
            messages = await self.get_session_messages(session_id, user_id, limit=1)
            
            if not messages:
                return
            
            first_message = messages[0].question
            
            # Extract first 50 chars as title
            title = first_message[:50]
            if len(first_message) > 50:
                title += "..."
            
            session = await self.get_session(session_id, user_id)
            session.title = title
            await session.save()
            
            logger.info("Auto-generated title for session %s", session_id)
            
        except Exception as e:
            logger.error("Error auto-generating title: %s", e)
