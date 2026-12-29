"""Local in-memory caching helpers and automatic invalidation for WealthTrack."""

from collections.abc import Callable
from typing import Any, TypeVar

from django.core.cache import cache

T = TypeVar("T")

DEFAULT_CACHE_TTL_SECONDS = 300


def get_user_cache_key(user_id: Any, namespace: str, suffix: str = "") -> str:
    """Build a deterministic, user-scoped cache key."""
    base = f"wt:u:{user_id}:{namespace}"
    return f"{base}:{suffix}" if suffix else base


def get_user_cache_version(user_id: Any) -> int:
    """Return current cache epoch version for a user."""
    key = f"wt:u:{user_id}:version"
    version = cache.get(key)
    if version is None:
        cache.set(key, 1, timeout=None)
        return 1
    return int(version)


def invalidate_user_caches(user_id: Any) -> int:
    """Bump user cache epoch version so all stale user-scoped entries miss."""
    key = f"wt:u:{user_id}:version"
    current = get_user_cache_version(user_id)
    new_version = current + 1
    cache.set(key, new_version, timeout=None)
    return new_version


def cached_user_computation(
    user_id: Any,
    namespace: str,
    compute_fn: Callable[[], T],
    suffix: str = "",
    ttl: int = DEFAULT_CACHE_TTL_SECONDS,
) -> T:
    """Retrieve or compute and cache a user-scoped financial calculation."""
    version = get_user_cache_version(user_id)
    key = f"{get_user_cache_key(user_id, namespace, suffix)}:v{version}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    value = compute_fn()
    cache.set(key, value, timeout=ttl)
    return value
