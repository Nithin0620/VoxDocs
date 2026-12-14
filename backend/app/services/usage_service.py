"""Per-user usage caps (daily/monthly) backed by the ``usage`` collection."""
from datetime import datetime, timezone
from typing import Dict, Optional

from fastapi import HTTPException, status

from app import config
from app.db.models import Document, Usage


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


class UsageService:
    def limits(self) -> Dict[str, int]:
        return {
            "chat_requests_per_day": config.DAILY_CHAT_REQUESTS,
            "tokens_per_month": config.MONTHLY_TOKENS,
            "uploads_per_day": config.DAILY_UPLOADS,
            "storage_bytes": config.MAX_STORAGE_BYTES,
            "tts_chars_per_month": config.MONTHLY_TTS_CHARS,
        }

    async def get_usage(self, user_id: str) -> Usage:
        usage = await Usage.find_one(Usage.user_id == user_id)
        today, month = _today(), _month()
        if usage is None:
            usage = Usage(user_id=user_id, day=today, month=month)
            await usage.save()
            return usage

        changed = False
        if usage.day != today:
            usage.day = today
            usage.chat_requests = 0
            usage.uploads = 0
            changed = True
        if usage.month != month:
            usage.month = month
            usage.tokens = 0
            usage.tts_chars = 0
            changed = True
        if changed:
            usage.updated_at = datetime.utcnow()
            await usage.save()
        return usage

    def _buckets(self, usage: Usage) -> Dict[str, int]:
        return {
            "chat_requests": usage.chat_requests,
            "uploads": usage.uploads,
            "tokens": usage.tokens,
            "tts_chars": usage.tts_chars,
        }

    def remaining(self, usage: Usage) -> Dict[str, int]:
        limits = self.limits()
        buckets = self._buckets(usage)
        return {
            "chat_requests": max(0, limits["chat_requests_per_day"] - buckets["chat_requests"]),
            "uploads": max(0, limits["uploads_per_day"] - buckets["uploads"]),
            "tokens": max(0, limits["tokens_per_month"] - buckets["tokens"]),
            "tts_chars": max(0, limits["tts_chars_per_month"] - buckets["tts_chars"]),
        }

    async def storage_used(self, user_id: str) -> int:
        docs = await Document.find(Document.user_id == user_id).to_list()
        return sum(doc.file_size or 0 for doc in docs)

    def _too_many(self, message: str, retry_after: Optional[str] = None) -> HTTPException:
        headers = {"Retry-After": retry_after} if retry_after else None
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=message,
            headers=headers,
        )

    async def enforce(
        self,
        user_id: str,
        *,
        chat: int = 0,
        uploads: int = 0,
        tokens: int = 0,
        tts_chars: int = 0,
    ) -> Usage:
        """Validate all relevant caps, then record the requested increments."""
        usage = await self.get_usage(user_id)
        limits = self.limits()

        if chat and usage.chat_requests + chat > limits["chat_requests_per_day"]:
            raise self._too_many(
                f"Daily chat limit reached ({limits['chat_requests_per_day']}/day).",
                retry_after="3600",
            )
        if uploads and usage.uploads + uploads > limits["uploads_per_day"]:
            raise self._too_many(
                f"Daily upload limit reached ({limits['uploads_per_day']}/day).",
                retry_after="3600",
            )
        if tokens and usage.tokens + tokens > limits["tokens_per_month"]:
            raise self._too_many(
                f"Monthly token limit reached ({limits['tokens_per_month']}/month)."
            )
        if tts_chars and usage.tts_chars + tts_chars > limits["tts_chars_per_month"]:
            raise self._too_many(
                f"Monthly text-to-speech limit reached "
                f"({limits['tts_chars_per_month']}/month)."
            )

        if chat:
            usage.chat_requests += chat
        if uploads:
            usage.uploads += uploads
        if tokens:
            usage.tokens += tokens
        if tts_chars:
            usage.tts_chars += tts_chars
        if chat or uploads or tokens or tts_chars:
            usage.updated_at = datetime.utcnow()
            await usage.save()
        return usage

    async def record_tokens(self, user_id: str, tokens: int) -> None:
        if tokens <= 0:
            return
        usage = await self.get_usage(user_id)
        usage.tokens += tokens
        usage.updated_at = datetime.utcnow()
        await usage.save()

    async def enforce_storage(self, user_id: str, new_bytes: int) -> None:
        used = await self.storage_used(user_id)
        if used + new_bytes > config.MAX_STORAGE_BYTES:
            raise self._too_many(
                "Storage limit reached. Delete documents to free space."
            )

    async def snapshot(self, user_id: str) -> Dict[str, object]:
        usage = await self.get_usage(user_id)
        return {
            "limits": self.limits(),
            "used": {
                **self._buckets(usage),
                "storage_bytes": await self.storage_used(user_id),
            },
            "remaining": self.remaining(usage),
        }
