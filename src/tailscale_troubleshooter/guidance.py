"""Evidence-backed plain-language rendering for the default human CLI result."""

from __future__ import annotations

import json

from tailscale_troubleshooter.configuration import ConfigurationAssessment
from tailscale_troubleshooter.connectivity import (
    ConnectivityEvaluation,
    ConnectivityVerdict,
    ProbeStatus,
)


def render_plain_language(
    evaluation: ConnectivityEvaluation,
    assessment: ConfigurationAssessment | None,
) -> str:
    """Explain the observed result without turning a policy candidate into proof."""
    request = evaluation.request
    target = request.requested_target or request.target
    if request.requested_target and request.requested_target != request.target:
        target = f"{request.requested_target} ({request.target})"
    destination = f"{target} on port {request.port}" if request.port else target
    lines = [f"You asked whether you could reach {destination}."]

    if request.resolution_reason:
        lines.append(
            "We could not resolve that device name from the local Tailscale status. "
            "Check the device name, MagicDNS name, and tailnet membership, then try again."
        )
        return "\n\n".join(lines)

    if evaluation.verdict is ConnectivityVerdict.ESTABLISHED:
        lines.extend(
            (
                "Good news: connectivity exists for the connection you requested.",
                _checked_connection(evaluation),
            )
        )
        if assessment and assessment.warnings:
            lines.append(_configuration_review_note(assessment))
        return "\n\n".join(lines)

    lines.extend(
        (
            "We could not establish the connection you requested.",
            _observed_failure(evaluation),
        )
    )
    if evaluation.tailscale_ping.reason in {
        "peer_node_key_expired",
        "peer_not_authorized",
    }:
        lines.append(
            "What we found: the local Tailscale check reports that the peer's "
            "authorization or node key needs attention. Ask the device or tailnet "
            "administrator to refresh or re-authorize that device before changing an ACL."
        )
        return "\n\n".join(lines)
    if assessment and _target_is_unresolved(assessment):
        lines.append(
            "What we found: this address was not found in the active tailnet device "
            "inventory. Confirm the device's current Tailscale address and tailnet "
            "membership before changing policy."
        )
        return "\n\n".join(lines)
    if not assessment or not assessment.policy_analysis:
        lines.append(
            "What to do next: local checks alone cannot identify the cause. "
            "Review the device, service, route, and tailnet configuration."
        )
        return "\n\n".join(lines)

    analysis = assessment.policy_analysis
    if (
        analysis.outcome != "missing_allow"
        and assessment.conclusion
        and assessment.conclusion.candidate_causes
    ):
        lines.append(
            "What we found: based on the collected evidence, a likely issue is: "
            f"{assessment.conclusion.candidate_causes[0]} This remains a candidate "
            "until the listed checks are complete."
        )
        if assessment.conclusion.next_steps:
            lines.append(
                "What to do next:\n"
                + "\n".join(f"- {item}" for item in assessment.conclusion.next_steps)
            )
        return _append_supporting_guidance(
            lines, assessment, analysis.unresolved_checks
        )
    if analysis.outcome == "missing_allow" and analysis.confidence == "high":
        lines.append(
            "What we found: the supported part of your tailnet policy has no rule "
            "that permits this connection. This is a likely configuration issue, "
            "but it does not prove that policy is the only cause."
        )
        if analysis.proposed_fragment:
            rule_type = (
                "direct grant" if "ip" in analysis.proposed_fragment else "ACL rule"
            )
            lines.append(
                "What to do next: ask a tailnet policy administrator to review this "
                f"proposed {rule_type}. It has not been applied:\n"
                f"{json.dumps(analysis.proposed_fragment, indent=2, sort_keys=True)}"
            )
        else:
            lines.append(
                "What to do next: a policy change may be needed, but the available "
                "information is not specific enough to safely suggest one."
            )
    elif analysis.outcome == "matching_allow":
        if (
            evaluation.tailscale_ping.status is ProbeStatus.REACHABLE
            and evaluation.tcp.status is ProbeStatus.UNREACHABLE
            and request.port is not None
        ):
            lines.append(
                "What we found: tailnet policy permits this connection and Tailscale "
                f"can reach the device. The service on port {request.port} is likely not "
                "listening; verify the remote service is running and bound to that port. "
                "A host firewall remains another possibility."
            )
        else:
            lines.append(
                "What we found: the supported part of your tailnet policy permits this "
                "connection. Check the device, service, route, or firewall next."
            )
    else:
        lines.append(
            "What we found: we could not safely determine whether tailnet policy "
            "allows this connection. More configuration review is needed before "
            "changing a policy."
        )

    return _append_supporting_guidance(lines, assessment, analysis.unresolved_checks)


def _append_supporting_guidance(
    lines: list[str],
    assessment: ConfigurationAssessment,
    unresolved_checks: tuple[str, ...],
) -> str:
    if assessment.remediation and assessment.remediation.sources:
        lines.append(
            "Helpful documentation:\n"
            + "\n".join(
                f"- {source.title}: {source.url}"
                for source in assessment.remediation.sources
            )
        )
    if unresolved_checks:
        lines.append(
            "Still to check:\n" + "\n".join(f"- {item}" for item in unresolved_checks)
        )
    return "\n\n".join(lines)


def _target_is_unresolved(assessment: ConfigurationAssessment) -> bool:
    return any(
        evidence.source == "target_device"
        and "device_not_resolved" in evidence.findings
        for evidence in assessment.evidence
    )


def _configuration_review_note(assessment: ConfigurationAssessment) -> str:
    if any(warning.category == "api_key_missing" for warning in assessment.warnings):
        return (
            "Optional tailnet configuration was not reviewed. Set a least-privileged "
            "Tailscale API key to include that check next time."
        )
    return "Optional tailnet configuration could not be reviewed for this request."


def _checked_connection(evaluation: ConnectivityEvaluation) -> str:
    if evaluation.request.port is None:
        return (
            "We checked Tailscale reachability. A TCP service check was not requested."
        )
    return "We checked both Tailscale reachability and the requested TCP service."


def _observed_failure(evaluation: ConnectivityEvaluation) -> str:
    ping, tcp = evaluation.tailscale_ping, evaluation.tcp
    if ping.status is not ProbeStatus.REACHABLE:
        return "The local Tailscale reachability check did not succeed."
    if tcp.status is not ProbeStatus.REACHABLE:
        return "Tailscale could reach the device, but the requested TCP service did not respond."
    return "The local checks did not establish the requested connection."
