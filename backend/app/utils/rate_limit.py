"""Process-local sliding-window rate limiter.

This is intentionally dependency-free and covers single-process deployments and
local abuse. Multi-instance deployments should also enforce limits at the
gateway (or swap this for a Redis-backed limiter).
"""
import threading
import time
from collections import deque
from typing import Deque, Dict, Tuple


class SlidingWindowLimiter:
    def __init__(self, max_keys: int = 20_000):
        self._events: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()
        self._max_keys = max_keys

    def check(self, key: str, limit: int, window_seconds: int) -> Tuple[bool, int]:
        """Return ``(allowed, retry_after_seconds)`` and record the hit."""
        now = time.monotonic()
        window_start = now - window_seconds
        with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] < window_start:
                events.popleft()

            if len(events) >= limit:
                retry_after = max(1, int(window_seconds - (now - events[0])) + 1)
                return False, retry_after

            events.append(now)
            if len(self._events) > self._max_keys:
                self._prune(window_start)
            return True, 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    def _prune(self, window_start: float) -> None:
        stale = [key for key, events in self._events.items() if not events or events[-1] < window_start]
        for key in stale:
            self._events.pop(key, None)


limiter = SlidingWindowLimiter()
