"""Tests for conservative local ACL and grant evaluation."""

import json
from pathlib import Path

from tailscale_troubleshooter.connectivity import ConnectivityRequest
from tailscale_troubleshooter.policy import evaluate_policy, policy_context

FIXTURES = Path(__file__).parent / "fixtures" / "diagnostics"


def request(port: int = 22) -> ConnectivityRequest:
    return ConnectivityRequest("100.64.0.10", port, 5)


def source() -> dict[str, object]:
    return json.loads((FIXTURES / "policy-devices.json").read_text())["source"]


def target() -> dict[str, object]:
    return json.loads((FIXTURES / "policy-devices.json").read_text())["target"]


def test_matching_grant_permits_the_requested_flow_without_a_fragment() -> None:
    analysis = evaluate_policy(
        {
            "grants": [
                {
                    "src": ["autogroup:member"],
                    "dst": ["tag:ssh-server"],
                    "ip": ["tcp:22"],
                }
            ]
        },
        source(),
        target(),
        request(),
    )

    assert analysis.outcome == "matching_allow"
    assert analysis.proposed_fragment is None


def test_missing_grant_proposes_a_requested_port_only_fragment() -> None:
    analysis = evaluate_policy(
        json.loads((FIXTURES / "policy-grants.json").read_text()),
        source(),
        target(),
        request(),
    )

    assert analysis.outcome == "missing_allow"
    assert analysis.proposed_fragment == {
        "src": ["person@example.test"],
        "dst": ["tag:ssh-server"],
        "ip": ["tcp:22"],
    }


def test_matching_acl_respects_the_requested_port() -> None:
    policy = {
        "acls": [
            {
                "action": "accept",
                "src": ["person@example.test"],
                "dst": ["tag:ssh-server:22"],
            }
        ]
    }

    assert (
        evaluate_policy(policy, source(), target(), request()).outcome
        == "matching_allow"
    )
    assert (
        evaluate_policy(policy, source(), target(), request(443)).outcome
        == "missing_allow"
    )


def test_ambiguous_or_unsupported_policy_is_indeterminate() -> None:
    ambiguous_source = {"user": "person@example.test", "tags": ["tag:one"]}
    assert (
        evaluate_policy({"acls": []}, ambiguous_source, target(), request()).outcome
        == "indeterminate"
    )
    assert (
        evaluate_policy(
            {
                "grants": [
                    {
                        "src": ["autogroup:member"],
                        "dst": ["tag:ssh-server"],
                        "ip": ["tcp:22"],
                        "via": ["tag:router"],
                    }
                ]
            },
            source(),
            target(),
            request(),
        ).outcome
        == "indeterminate"
    )


def test_provider_context_excludes_selectors_and_fragments() -> None:
    analysis = evaluate_policy(
        json.loads((FIXTURES / "policy-grants.json").read_text()),
        source(),
        target(),
        request(),
    )

    context = policy_context(analysis)

    assert "person@example.test" not in str(context)
    assert "tag:ssh-server" not in str(context)
    assert "proposed_fragment" not in context
