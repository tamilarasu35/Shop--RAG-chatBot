"""In-memory sliding-window rate limiter for /chat.

Note: This in-memory store is per-process. A shared store (for example Redis)
is needed when running several server processes.
"""

import math
import threading
import time
from collections import defaultdict, deque

from app import config
from app.errors import AppError, ErrorCode

_WINDOW_SECONDS = 60.0


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter with per-user and per-IP buckets."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - _WINDOW_SECONDS
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check_and_record(self, user_id: str, client_ip: str) -> None:
        now = time.monotonic()
        user_key = f"user:{user_id}"
        ip_key = f"ip:{client_ip}"

        with self._lock:
            user_bucket = self._events[user_key]
            ip_bucket = self._events[ip_key]
            self._prune(user_bucket, now)
            self._prune(ip_bucket, now)

            retry_after = 0
            if len(user_bucket) >= config.RATE_LIMIT_PER_USER_PER_MIN:
                retry_after = max(retry_after, math.ceil(_WINDOW_SECONDS - (now - user_bucket[0])))
            if len(ip_bucket) >= config.RATE_LIMIT_PER_IP_PER_MIN:
                retry_after = max(retry_after, math.ceil(_WINDOW_SECONDS - (now - ip_bucket[0])))

            if retry_after > 0:
                retry_after = max(1, retry_after)
                raise AppError(
                    429,
                    ErrorCode.RATE_LIMITED,
                    "Too many requests. Please try again later.",
                    extra={"retry_after_s": retry_after},
                    headers={"Retry-After": str(retry_after)},
                )

            user_bucket.append(now)
            ip_bucket.append(now)


rate_limiter = SlidingWindowRateLimiter()
