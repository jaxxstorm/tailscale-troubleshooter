"""Credential-gated Nebius integration coverage with no tailnet requirement."""

import os

import pytest

from tailscale_troubleshooter.connectivity import ProbeResult, ProbeStatus
from tailscale_troubleshooter.services import evaluate_evidence


@pytest.mark.nebius_integration
def test_nebius_can_summarize_synthetic_evidence() -> None:
    if not os.getenv("NEBIUS_API_KEY"):
        pytest.skip("NEBIUS_API_KEY is required")

    result = evaluate_evidence(
        [ProbeResult("tailscale_ping", ProbeStatus.REACHABLE, "success")]
    )

    assert result.warning is None
    assert result.summary
