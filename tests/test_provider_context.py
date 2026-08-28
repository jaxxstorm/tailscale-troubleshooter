"""Tests for the external provider diagnostic-context boundary."""

import json

import pytest

from tailscale_troubleshooter.configuration import ApiEvidence, ConfigurationAssessment
from tailscale_troubleshooter.connectivity import (
    ConnectivityRequest,
    ProbeResult,
    ProbeStatus,
)
from tailscale_troubleshooter.provider_context import (
    MAX_TEXT_BYTES,
    ProviderContextError,
    build_provider_context,
)


def context(max_bytes: int = 256_000):
    return build_provider_context(
        ConnectivityRequest("100.113.191.35", 80, 5, requested_target="kratos"),
        [
            ProbeResult(
                "tailscale_ping",
                ProbeStatus.REACHABLE,
                "success",
                "connected; nodekey:private; authorization: bearer-secret",
            )
        ],
        ConfigurationAssessment(evidence=[ApiEvidence("acl_policy", ("available",))]),
        {
            "source_device": {"name": "atlas", "nodeKey": "nodekey:private"},
            "target_device": {"name": "kratos", "api_key": "secret-api-key"},
            "tailnet_policy": {
                "tagOwners": {"tag:web": ["mail@lbrlabs.com"]},
                "grants": [{"src": ["tag:web"], "dst": ["tag:api"], "ip": ["tcp:80"]}],
                "cookies": "session=hidden",
            },
        },
        max_bytes=max_bytes,
    )


def test_context_retains_full_policy_and_redacts_credentials() -> None:
    provider_context = context()
    payload = json.loads(provider_context.serialized)

    assert payload["request"] == {
        "port": 80,
        "requested_target": "kratos",
        "target_ip": "100.113.191.35",
    }
    assert payload["diagnostics"]["tailnet_policy"]["grants"][0]["ip"] == ["tcp:80"]
    assert payload["diagnostics"]["tailnet_policy"]["tagOwners"]
    serialized = provider_context.serialized
    assert "secret-api-key" not in serialized
    assert "nodekey:private" not in serialized
    assert "bearer-secret" not in serialized
    assert "session=hidden" not in serialized
    assert provider_context.metadata["redactions"] == 4


def test_context_fails_closed_when_its_bounded_payload_is_too_large() -> None:
    with pytest.raises(ProviderContextError, match="provider_context_too_large"):
        context(max_bytes=10)


def test_context_truncates_an_individual_oversized_value_deterministically() -> None:
    provider_context = build_provider_context(
        ConnectivityRequest("100.113.191.35", 80, 5),
        [],
        ConfigurationAssessment(),
        {"tailnet_policy": {"comment": "x" * (MAX_TEXT_BYTES + 1)}},
    )

    assert "[truncated]" in provider_context.serialized
    assert provider_context.metadata["redactions"] == 1
