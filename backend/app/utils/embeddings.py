"""Embedding generation using the OpenAI API (async, non-blocking)."""
import logging
from typing import List

from app import config
from app.utils.errors import UpstreamServiceError
from app.utils.metrics import observe_upstream

logger = logging.getLogger(__name__)


def _map_openai_error(exc: Exception) -> UpstreamServiceError:
    """Translate an OpenAI SDK error into a clean upstream service error."""
    try:
        import openai
    except ImportError:  # pragma: no cover - openai is a hard dependency
        return UpstreamServiceError(str(exc), service="openai", status_code=502)

    if isinstance(exc, (openai.RateLimitError,)):
        return UpstreamServiceError(
            "Embedding provider rate limit exceeded. Please retry shortly.",
            service="openai",
            status_code=503,
        )
    if isinstance(exc, (openai.APITimeoutError, openai.APIConnectionError)):
        return UpstreamServiceError(
            "Embedding provider is unreachable. Please retry shortly.",
            service="openai",
            status_code=503,
        )
    return UpstreamServiceError(
        f"Embedding provider error: {exc}",
        service="openai",
        status_code=502,
    )


class EmbeddingGenerator:
    """Generates embeddings using the OpenAI API with an async client."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        self.api_key = api_key
        self.model = model
        self.embedding_dim = config.get_embedding_dimension(model)
        self._client = None

    @property
    def client(self):
        """Lazy-load the async OpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
            except ImportError as exc:  # pragma: no cover
                raise ImportError(
                    "openai package not installed. Install with: pip install openai"
                ) from exc
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                max_retries=config.LLM_MAX_RETRIES,
                timeout=config.UPSTREAM_TIMEOUT_SECONDS,
            )
        return self._client

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate an embedding for a single text."""
        try:
            async with observe_upstream("openai", "embeddings"):
                response = await self.client.embeddings.create(
                    input=[text],
                    model=self.model,
                )
            vector = response.data[0].embedding
            self._remember_dimension(vector)
            return vector
        except UpstreamServiceError:
            raise
        except Exception as exc:
            logger.error("Error generating embedding: %s", exc)
            raise _map_openai_error(exc) from exc

    async def generate_embeddings_batch(
        self, texts: List[str], batch_size: int = 100
    ) -> List[List[float]]:
        """Generate embeddings for multiple texts in batches."""
        embeddings: List[List[float]] = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            try:
                async with observe_upstream("openai", "embeddings"):
                    response = await self.client.embeddings.create(
                        input=batch,
                        model=self.model,
                    )
                batch_embeddings = [item.embedding for item in response.data]
            except UpstreamServiceError:
                raise
            except Exception as exc:
                logger.error("Error in batch embedding: %s", exc)
                raise _map_openai_error(exc) from exc

            if not batch_embeddings:
                raise UpstreamServiceError(
                    "Embedding provider returned no vectors.",
                    service="openai",
                    status_code=502,
                )

            embeddings.extend(batch_embeddings)
            self._remember_dimension(batch_embeddings[0])
            logger.info("Generated embeddings for batch %s", start // batch_size + 1)

        return embeddings

    def _remember_dimension(self, vector: List[float]) -> None:
        """Cache the actual vector dimension in case the model was unknown."""
        if vector and not self.embedding_dim:
            self.embedding_dim = len(vector)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None
