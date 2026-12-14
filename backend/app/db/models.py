"""
Beanie ODM models for MongoDB Atlas.
Defines document structures for User, Session, Message, and Document.
"""
from datetime import datetime
from typing import Optional, List
from beanie import Document as BeanieDocument
from pymongo import IndexModel
from pydantic import Field


class User(BeanieDocument):
    """
    Application user document.
    Stores both local and Google-authenticated accounts.
    """
    name: str = Field(..., min_length=1, max_length=120, description="User display name")
    email: str = Field(..., description="Unique user email")
    password: Optional[str] = Field(default=None, description="Bcrypt password hash for local users")
    provider: str = Field(default="local", description="Authentication provider")
    profile_pic: Optional[str] = Field(default=None, description="Profile picture URL")
    password_changed_at: Optional[datetime] = Field(
        default=None, description="Invalidates access tokens issued before a password change"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Account creation time")

    class Settings:
        name = "users"
        indexes = [IndexModel("email", unique=True)]

    def __repr__(self) -> str:
        return f"<User {self.id}: {self.email}>"


class Session(BeanieDocument):
    """
    Chat session document.
    Represents a conversation session with a user.
    """
    user_id: Optional[str] = Field(default=None, description="Owning user ID")
    title: str = Field(..., description="Session title")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")

    class Settings:
        name = "sessions"
        indexes = [
            IndexModel([("user_id", 1), ("created_at", -1)]),
            IndexModel([("user_id", 1), ("updated_at", -1)]),
        ]

    def __repr__(self) -> str:
        return f"<Session {self.id}: {self.title}>"


class Message(BeanieDocument):
    """
    Chat message document.
    Stores individual Q&A pairs in a session.
    """
    user_id: Optional[str] = Field(default=None, description="Owning user ID")
    session_id: str = Field(..., description="Reference to session ID")
    question: str = Field(..., min_length=1, description="User's question")
    answer: str = Field(..., description="LLM generated answer")
    sources: List[str] = Field(default_factory=list, description="Retrieved document sources")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Answer confidence score")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")

    class Settings:
        name = "messages"
        indexes = [
            IndexModel([("user_id", 1), ("session_id", 1), ("created_at", 1)]),
            "session_id",
            "created_at",
        ]

    def __repr__(self) -> str:
        return f"<Message {self.id}: {self.question[:30]}...>"


class Document(BeanieDocument):
    """
    Uploaded document metadata.
    Tracks which documents have been uploaded and processed.
    """
    user_id: Optional[str] = Field(default=None, description="Owning user ID")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Path to stored file")
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, description="Upload timestamp")
    chunk_count: int = Field(default=0, description="Number of text chunks created")
    file_size: int = Field(default=0, description="File size in bytes")
    status: str = Field(default="success", description="Processing status")
    embedding_count: int = Field(default=0, description="Number of embeddings created")

    class Settings:
        name = "documents"
        indexes = [
            IndexModel([("user_id", 1), ("uploaded_at", -1)]),
            IndexModel([("user_id", 1), ("filename", 1)]),
        ]

    def __repr__(self) -> str:
        return f"<Document {self.id}: {self.filename}>"


class RefreshToken(BeanieDocument):
    """Rotating refresh token (only a hash of the secret is stored)."""

    user_id: str = Field(..., description="Owning user ID")
    jti: str = Field(..., description="Unique token id embedded in the cookie")
    token_hash: str = Field(..., description="SHA-256 hash of the full cookie value")
    expires_at: datetime = Field(..., description="Absolute expiry")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    revoked_at: Optional[datetime] = Field(default=None)
    replaced_by: Optional[str] = Field(default=None)
    user_agent: Optional[str] = Field(default=None, max_length=300)

    class Settings:
        name = "refresh_tokens"
        indexes = [
            IndexModel("jti", unique=True),
            IndexModel([("user_id", 1), ("created_at", -1)]),
            IndexModel("expires_at", expireAfterSeconds=0),
        ]


class RevokedToken(BeanieDocument):
    """Access-token denylist entry (expires automatically via TTL)."""

    jti: str = Field(..., description="Access token jti")
    user_id: Optional[str] = Field(default=None)
    expires_at: datetime = Field(..., description="When the access token would expire")
    revoked_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "revoked_tokens"
        indexes = [
            IndexModel("jti", unique=True),
            IndexModel("expires_at", expireAfterSeconds=0),
        ]


class PasswordResetToken(BeanieDocument):
    """Single-use password reset token (hash only)."""

    user_id: str = Field(..., description="Owning user ID")
    token_hash: str = Field(..., description="SHA-256 hash of the emailed token")
    expires_at: datetime = Field(..., description="Absolute expiry")
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    requested_by_ip: Optional[str] = Field(default=None)

    class Settings:
        name = "password_reset_tokens"
        indexes = [
            IndexModel("token_hash", unique=True),
            IndexModel([("user_id", 1), ("created_at", -1)]),
            IndexModel("expires_at", expireAfterSeconds=0),
        ]


class Usage(BeanieDocument):
    """Per-user usage counters for quotas (daily/monthly)."""

    user_id: str = Field(..., description="Owning user ID")
    day: str = Field(default="", description="Counters bucket: YYYY-MM-DD")
    month: str = Field(default="", description="Counters bucket: YYYY-MM")
    chat_requests: int = Field(default=0)
    uploads: int = Field(default=0)
    tokens: int = Field(default=0)
    tts_chars: int = Field(default=0)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "usage"
        indexes = [IndexModel("user_id", unique=True)]
