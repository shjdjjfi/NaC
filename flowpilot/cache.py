from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

from .schema import ProviderResponse, Request
from .tokenization import normalize_prompt


@dataclass(slots=True)
class CacheEntry:
    response: ProviderResponse
    timestamp: float


class ExactPromptCache:
    def __init__(self, ttl_seconds: float = 3600.0):
        self.ttl_seconds = ttl_seconds
        self._entries: dict[str, CacheEntry] = {}
        self.hits = 0
        self.misses = 0

    def key_for(self, request: Request) -> str:
        digest = hashlib.sha256(normalize_prompt(request.prompt).encode("utf-8")).hexdigest()
        bucket = round(request.quality_requirement, 1)
        return f"{request.workload_type}:{bucket:.1f}:{digest}"

    def get(self, request: Request, now: float | None = None) -> ProviderResponse | None:
        now = time.time() if now is None else now
        key = self.key_for(request)
        entry = self._entries.get(key)
        if entry is None:
            self.misses += 1
            return None
        if now - entry.timestamp > self.ttl_seconds:
            self._entries.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        cached = ProviderResponse(**entry.response.to_dict())
        cached.cache_hit = True
        cached.latency_ms = 2.0
        cached.cost_usd = 0.0
        cached.text = f"[cache] {cached.text}"
        return cached

    def put(self, request: Request, response: ProviderResponse, now: float | None = None) -> None:
        if not request.cacheable or not response.success:
            return
        now = time.time() if now is None else now
        self._entries[self.key_for(request)] = CacheEntry(ProviderResponse(**response.to_dict()), now)

    @property
    def hit_ratio(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0
