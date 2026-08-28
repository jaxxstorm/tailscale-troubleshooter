"""Tests for opt-in provider debug tracing and private cache behavior."""

from __future__ import annotations

import stat

from tailscale_troubleshooter.debug import (
    MAX_DETAIL_LENGTH,
    ProviderCache,
    TraceCollector,
    debug_enabled,
    sanitize_response,
)


def test_debug_activation_and_sanitized_stable_events(monkeypatch) -> None:
    monkeypatch.setenv("TAILSCALE_TROUBLESHOOTER_DEBUG", "yes")

    trace = TraceCollector(clock=lambda: 1.0)
    trace.record(
        "nebius.invoke",
        "completed",
        elapsed_ms=12,
        detail={
            "response": "Bearer secret-value from tag:production at 100.64.0.1",
            "headers": {"Authorization": "secret-value"},
        },
    )

    assert debug_enabled(False)
    assert debug_enabled(True)
    assert trace.public_events() == [
        {
            "sequence": 1,
            "timestamp_ms": 1000,
            "stage": "nebius.invoke",
            "outcome": "completed",
            "elapsed_ms": 12,
            "cache_state": None,
            "detail": {
                "response": "[redacted] from [redacted-selector] at [redacted-ip]"
            },
        }
    ]


def test_cache_handles_hit_expiry_and_private_permissions(tmp_path) -> None:
    now = [1000.0]
    cache = ProviderCache(tmp_path, ttl_seconds=10, clock=lambda: now[0])
    key = ProviderCache.key("tavily", {"query": "fixed"})

    assert cache.get("tavily", key) == ("miss", None)
    assert cache.set("tavily", key, {"sources": []}) == "write"
    assert cache.get("tavily", key) == ("hit", {"sources": []})
    assert stat.S_IMODE(tmp_path.stat().st_mode) == 0o700
    assert stat.S_IMODE(next(tmp_path.glob("*.json")).stat().st_mode) == 0o600

    now[0] += 11
    assert cache.get("tavily", key) == ("expired", None)


def test_cache_errors_do_not_raise(tmp_path) -> None:
    cache = ProviderCache(tmp_path / "not-a-directory")
    cache._root.write_text("occupied")
    key = ProviderCache.key("nebius", {"model": "fixed"})

    assert cache.get("nebius", key) == ("miss", None)
    assert cache.set("nebius", key, {"response": "safe"}) == "unavailable"


def test_response_sanitization_is_bounded_and_removes_policy_shape() -> None:
    response = '{"acls": [{"src": ["tag:production"], "dst": ["100.64.0.1"]}]}'

    assert sanitize_response(response) == "[redacted-policy]"
    assert len(sanitize_response("x" * (MAX_DETAIL_LENGTH + 1))) == MAX_DETAIL_LENGTH
