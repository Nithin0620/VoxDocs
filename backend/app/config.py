"""
Configuration module for VoxDocs backend.
Centralized environment variable and application settings.
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# === Logging Configuration ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# === File Paths ===
BASE_DIR = Path(__file__).parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
VECTORS_DIR = BASE_DIR / "vectors"

# Create directories if they don't exist
UPLOADS_DIR.mkdir(exist_ok=True)
VECTORS_DIR.mkdir(exist_ok=True)

# === API Configuration ===
API_V1_PREFIX = "/api/v1"
APP_NAME = "VoxDocs API"
APP_VERSION = "1.0.0"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# === Environment ===
APP_ENV = os.getenv("APP_ENV", "development").lower()
# Fail fast when the database is unavailable. Defaults to on in production.
STRICT_STARTUP = os.getenv(
    "STRICT_STARTUP",
    "true" if APP_ENV == "production" else "false",
).lower() == "true"

# === Audio Delivery ===
# Single source of truth for the audio download route. Always build audio URLs
# with build_audio_url() so the prefix can never drift from the mounted route.
AUDIO_ROUTE_PREFIX = f"{API_V1_PREFIX}/voice/audio"


def build_audio_url(filename: str) -> str:
    """Build the public API URL for a generated/uploaded audio file."""
    return f"{AUDIO_ROUTE_PREFIX}/{filename}"

# === Authentication Configuration ===
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))
AUTH_COOKIE_NAME = os.getenv("AUTH_COOKIE_NAME", "voxdocs_access_token")
AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true"
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "lax")
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", FRONTEND_URL).split(",")
    if origin.strip()
]

# === Google OAuth Configuration ===
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    "http://localhost:8000/api/v1/auth/google/callback"
)
GOOGLE_OAUTH_STATE_COOKIE = os.getenv("GOOGLE_OAUTH_STATE_COOKIE", "voxdocs_google_state")
GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]

if GOOGLE_REDIRECT_URI.startswith("http://") and os.getenv("OAUTHLIB_INSECURE_TRANSPORT") != "1":
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

# === OpenAI Configuration (embeddings + Whisper only) ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# === LLM Configuration (Groq, OpenAI-compatible endpoint) ===
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "800"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))
UPSTREAM_TIMEOUT_SECONDS = float(os.getenv("UPSTREAM_TIMEOUT_SECONDS", "30"))

# === Vector Store Configuration ===
# Qdrant is required in production; FAISS remains a local-dev fallback.
_default_store = "qdrant" if APP_ENV == "production" else "faiss"
VECTOR_STORE = os.getenv("VECTOR_STORE", _default_store).lower()
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "voxdocs_chunks")

# === FAISS Configuration (local dev only) ===
FAISS_INDEX_PATH = VECTORS_DIR / "documents.index"
FAISS_METADATA_PATH = VECTORS_DIR / "metadata.json"

# === Chunking / Token Budget ===
TOKEN_ENCODING = os.getenv("TOKEN_ENCODING", "cl100k_base")
CHUNK_SIZE_TOKENS = int(os.getenv("CHUNK_SIZE_TOKENS", "500"))
CHUNK_OVERLAP_TOKENS = int(os.getenv("CHUNK_OVERLAP_TOKENS", "50"))
MAX_CONTEXT_TOKENS = int(os.getenv("MAX_CONTEXT_TOKENS", "6000"))

# === MongoDB Atlas Configuration ===
MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb+srv://user:password@cluster.mongodb.net/voxdocs"
)
DATABASE_NAME = os.getenv("DATABASE_NAME", "voxdocs")

# === Speech Configuration ===
# Whisper is part of OpenAI API
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "whisper-1")

# ElevenLabs for Text-to-Speech
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Rachel voice
ELEVENLABS_MODEL = os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")

# === Document Processing ===
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(50 * 1024 * 1024)))  # 50 MB default

# === RAG Configuration ===
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "3"))  # Chunks to retrieve
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

# === Embedding Dimensions (used to validate the vector collection) ===
EMBEDDING_DIMENSIONS = {
    "text-embedding-3-small": 1536,
    "text-embedding-3-large": 3072,
    "text-embedding-ada-002": 1536,
}


def get_embedding_dimension(model: str) -> int:
    """Return the known vector dimension for an embedding model, or 0 if unknown."""
    return EMBEDDING_DIMENSIONS.get(model, 0)


# === Validation ===
if not OPENAI_API_KEY:
    logger.warning("OPENAI_API_KEY not set. OpenAI features (embeddings/STT) will not work.")

if not GROQ_API_KEY:
    logger.warning("GROQ_API_KEY not set. LLM answer generation will not work.")

if not ELEVENLABS_API_KEY:
    logger.warning("ELEVENLABS_API_KEY not set. Text-to-speech features will not work.")

if VECTOR_STORE not in {"qdrant", "faiss"}:
    logger.warning("Unknown VECTOR_STORE '%s'; falling back to 'faiss'.", VECTOR_STORE)
    VECTOR_STORE = "faiss"

if CHUNK_OVERLAP_TOKENS >= CHUNK_SIZE_TOKENS:
    logger.warning(
        "CHUNK_OVERLAP_TOKENS (%s) >= CHUNK_SIZE_TOKENS (%s); clamping overlap.",
        CHUNK_OVERLAP_TOKENS, CHUNK_SIZE_TOKENS,
    )
    CHUNK_OVERLAP_TOKENS = max(0, CHUNK_SIZE_TOKENS // 5)
