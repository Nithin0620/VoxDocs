"""Shared exception types for mapping upstream failures to clean HTTP responses."""


class UpstreamServiceError(Exception):
    """Raised when a third-party service (LLM, embeddings, TTS, Qdrant) fails.

    Routes translate this into a 502/503 response instead of leaking a raw 500
    traceback to the client.
    """

    def __init__(self, message: str, service: str = "upstream", status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.service = service
        self.status_code = status_code
