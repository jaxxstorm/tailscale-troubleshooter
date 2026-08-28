"""Tests for evidence-backed plain-language connectivity guidance."""

from tailscale_troubleshooter.configuration import (
    AclRemediation,
    ConfigurationAssessment,
    ConfigurationConclusion,
    SourceCitation,
)
from tailscale_troubleshooter.connectivity import (
    ConnectivityEvaluation,
    ConnectivityRequest,
    ProbeResult,
    ProbeStatus,
)
from tailscale_troubleshooter.guidance import render_plain_language
from tailscale_troubleshooter.policy import PolicyAnalysis


def evaluation(ping: ProbeStatus, tcp: ProbeStatus) -> ConnectivityEvaluation:
    return ConnectivityEvaluation(
        ConnectivityRequest("100.64.0.10", 22, 5),
        ProbeResult("tailscale_ping", ping, "test"),
        ProbeResult("tcp", tcp, "test"),
    )


def test_established_connection_is_explained_conversationally() -> None:
    rendered = render_plain_language(
        evaluation(ProbeStatus.REACHABLE, ProbeStatus.REACHABLE), None
    )

    assert "You asked whether you could reach 100.64.0.10 on port 22." in rendered
    assert "Good news: connectivity exists" in rendered
    assert "Tailscale reachability and the requested TCP service" in rendered


def test_missing_allow_offers_a_review_required_candidate() -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "missing_allow",
            ("no_supported_policy_allow_matches_requested_flow",),
            "high",
            ("This does not prove policy is the only cause.",),
            {"src": ["person@example.test"], "dst": ["tag:ssh"], "ip": ["tcp:22"]},
        ),
        remediation=AclRemediation(
            sources=[
                SourceCitation("Grant docs", "https://tailscale.com/kb/1327/grants", "")
            ]
        ),
    )

    rendered = render_plain_language(
        evaluation(ProbeStatus.UNREACHABLE, ProbeStatus.UNREACHABLE), assessment
    )

    assert "could not establish" in rendered
    assert "no rule that permits this connection" in rendered
    assert "likely configuration issue" in rendered
    assert "does not prove" in rendered
    assert "ask a tailnet policy administrator" in rendered
    assert "It has not been applied" in rendered
    assert "https://tailscale.com/kb/1327/grants" in rendered


def test_indeterminate_policy_does_not_offer_a_rule() -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "indeterminate",
            ("policy_subset_not_safely_evaluable",),
            "low",
            ("Policy syntax is unavailable.",),
        )
    )

    rendered = render_plain_language(
        evaluation(ProbeStatus.UNREACHABLE, ProbeStatus.UNREACHABLE), assessment
    )

    assert "could not safely determine" in rendered
    assert "proposed" not in rendered


def test_matching_allow_directs_users_to_other_layers() -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "matching_allow",
            ("supported_acl_allow_matches_requested_flow",),
            "high",
            (),
        )
    )

    rendered = render_plain_language(
        evaluation(ProbeStatus.REACHABLE, ProbeStatus.UNREACHABLE), assessment
    )

    assert "policy permits this connection" in rendered
    assert "likely not listening" in rendered
    assert "host firewall" in rendered


def test_peer_key_fact_takes_priority_over_policy_candidate() -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "missing_allow",
            ("no_supported_policy_allow_matches_requested_flow",),
            "high",
            (),
            {"src": ["tag:source"]},
        )
    )
    peer_key = evaluation(ProbeStatus.UNREACHABLE, ProbeStatus.UNREACHABLE)
    peer_key = ConnectivityEvaluation(
        peer_key.request,
        ProbeResult("tailscale_ping", ProbeStatus.UNREACHABLE, "peer_node_key_expired"),
        peer_key.tcp,
    )

    rendered = render_plain_language(peer_key, assessment)

    assert "authorization or node key" in rendered
    assert "proposed" not in rendered


def test_agent_firewall_candidate_is_rendered_when_policy_allows() -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "matching_allow",
            ("supported_acl_allow_matches_requested_flow",),
            "high",
            (),
        ),
        conclusion=ConfigurationConclusion(
            observations=(),
            candidate_causes=("A remote host firewall may block port 22.",),
            confidence="medium",
            unresolved_checks=(),
            next_steps=("Review the remote host firewall.",),
        ),
    )

    rendered = render_plain_language(
        evaluation(ProbeStatus.REACHABLE, ProbeStatus.UNREACHABLE), assessment
    )

    assert "remote host firewall" in rendered
    assert "candidate" in rendered
