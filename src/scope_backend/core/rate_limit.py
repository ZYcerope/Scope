from __future__ import annotations

import asyncio
import math
import time
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


@dataclass(slots=True)
class _Bucket:
    tokens: float
    updated_at: float


class RateLimiter:
    def __init__(
        self,
        limit: int,
        window_seconds: float,
        *,
        max_keys: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if limit < 1 or window_seconds <= 0 or max_keys < 1:
            raise ValueError("Rate-limit parameters must be positive.")
        self._limit = limit
        self._capacity = float(limit)
        self._rate = limit / window_seconds
        self._max_keys = max_keys
        self._clock = clock
        self._buckets: dict[str, _Bucket] = {}
        self._lock = asyncio.Lock()

    async def check(self, key: str) -> RateLimitDecision:
        async with self._lock:
            now = self._clock()
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self._max_keys:
                    self._prune(now)
                bucket = _Bucket(tokens=self._capacity, updated_at=now)
                self._buckets[key] = bucket

            elapsed = max(now - bucket.updated_at, 0.0)
            bucket.tokens = min(self._capacity, bucket.tokens + elapsed * self._rate)
            bucket.updated_at = now
            if bucket.tokens >= 1.0:
                bucket.tokens -= 1.0
                return RateLimitDecision(
                    allowed=True,
                    limit=self._limit,
                    remaining=int(bucket.tokens),
                    retry_after_seconds=0,
                )
            retry_after = max(1, math.ceil((1.0 - bucket.tokens) / self._rate))
            return RateLimitDecision(
                allowed=False,
                limit=self._limit,
                remaining=0,
                retry_after_seconds=retry_after,
            )

    def _prune(self, now: float) -> None:
        refill_window = self._capacity / self._rate
        stale_keys = [
            key
            for key, bucket in self._buckets.items()
            if now - bucket.updated_at >= refill_window
        ]
        for key in stale_keys:
            del self._buckets[key]
        while len(self._buckets) >= self._max_keys:
            oldest_key = min(self._buckets, key=lambda item: self._buckets[item].updated_at)
            del self._buckets[oldest_key]
