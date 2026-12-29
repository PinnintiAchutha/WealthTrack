"""Tests for user-scoped local caching and epoch invalidation."""

import pytest

from core.cache_utils import cached_user_computation, invalidate_user_caches


@pytest.mark.unit
def test_cached_user_computation_hits_and_invalidates(standard_user):
    calls = {"count": 0}

    def compute():
        calls["count"] += 1
        return {"net_worth": 1000 + calls["count"]}

    first = cached_user_computation(standard_user.id, "dashboard", compute)
    second = cached_user_computation(standard_user.id, "dashboard", compute)
    assert first == second
    assert calls["count"] == 1

    invalidate_user_caches(standard_user.id)
    third = cached_user_computation(standard_user.id, "dashboard", compute)
    assert third["net_worth"] == 1002
    assert calls["count"] == 2
