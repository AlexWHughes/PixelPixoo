"""Simple monotonic TTL cache shared by screen fetch helpers."""

from __future__ import annotations

import time
from collections.abc import Callable


class TtlCache[T]:
    """In-memory cache keyed by string with monotonic TTL."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, T]] = {}

    def get(self, key: str, ttl: float) -> T | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        cached_at, value = entry
        if time.monotonic() - cached_at < ttl:
            return value
        return None

    def get_stale(self, key: str) -> T | None:
        entry = self._store.get(key)
        return entry[1] if entry else None

    def get_entry(self, key: str) -> tuple[float, T] | None:
        return self._store.get(key)

    def set(self, key: str, value: T) -> None:
        self._store[key] = (time.monotonic(), value)

    def clear(self) -> None:
        self._store.clear()

    def get_or_fetch(
        self,
        key: str,
        ttl: float,
        fetch: Callable[[], T],
        *,
        allow_stale_on_error: bool = True,
        on_stale_error: Callable[[BaseException, int], None] | None = None,
    ) -> T:
        """Return a fresh cached value, otherwise call ``fetch`` and store it.

        When ``allow_stale_on_error`` is true and ``fetch`` raises, return any
        previously stored value (even if past TTL). Optional ``on_stale_error``
        receives ``(exc, age_seconds)`` before the stale value is returned.
        """
        fresh = self.get(key, ttl)
        if fresh is not None:
            return fresh
        try:
            value = fetch()
        except Exception as exc:
            if allow_stale_on_error:
                entry = self.get_entry(key)
                if entry is not None:
                    age = int(time.monotonic() - entry[0])
                    if on_stale_error is not None:
                        on_stale_error(exc, age)
                    return entry[1]
            raise
        self.set(key, value)
        return value
