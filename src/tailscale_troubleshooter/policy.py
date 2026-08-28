"""Conservative local evaluation of a narrow Tailscale policy subset."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from tailscale_troubleshooter.connectivity import ConnectivityRequest

PolicyOutcome = Literal["matching_allow", "missing_allow", "indeterminate"]


@dataclass(frozen=True, slots=True)
class PolicyAnalysis:
    outcome: PolicyOutcome
    evidence: tuple[str, ...]
    confidence: str
    unresolved_checks: tuple[str, ...]
    proposed_fragment: dict[str, Any] | None = None

    def public_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome,
            "evidence": list(self.evidence),
            "confidence": self.confidence,
            "unresolved_checks": list(self.unresolved_checks),
            "proposed_fragment": self.proposed_fragment,
        }


def evaluate_policy(
    policy: Any,
    source: dict[str, Any] | None,
    target: dict[str, Any] | None,
    request: ConnectivityRequest,
) -> PolicyAnalysis | None:
    """Evaluate simple ACL and grant rules without claiming full policy support."""
    if not source or not target or request.port is None:
        return None
    if not isinstance(policy, dict):
        return _indeterminate("Policy syntax is unavailable for local evaluation.")

    source_selectors = _source_selectors(source)
    target_selectors = _target_selectors(target, request.target)
    if source_selectors is None or target_selectors is None:
        return _indeterminate(
            "Source or target policy selector metadata is absent or ambiguous."
        )

    acl_rules = policy.get("acls", [])
    grants = policy.get("grants", [])
    if not isinstance(acl_rules, list) or not isinstance(grants, list):
        return _indeterminate("Policy ACL or grant data has an unsupported shape.")

    unsupported = False
    rule_count = 0
    for rule in acl_rules:
        matches = _matches_acl(rule, source_selectors, target_selectors, request.port)
        if matches is None:
            unsupported = True
        else:
            rule_count += 1
            if matches:
                return PolicyAnalysis(
                    "matching_allow",
                    ("supported_acl_allow_matches_requested_flow",),
                    "high",
                    (
                        "The supported ACL subset permits this flow; investigate device, service, route, or firewall layers.",
                    ),
                )
    for grant in grants:
        matches = _matches_grant(
            grant, source_selectors, target_selectors, request.port
        )
        if matches is None:
            unsupported = True
        else:
            rule_count += 1
            if matches:
                return PolicyAnalysis(
                    "matching_allow",
                    ("supported_grant_matches_requested_flow",),
                    "high",
                    (
                        "The supported policy subset permits this flow; investigate device, service, route, or firewall layers.",
                    ),
                )
    if unsupported:
        return _indeterminate(
            "The policy includes constructs outside the supported ACL or grant subset."
        )
    if rule_count == 0:
        if "acls" not in policy:
            return PolicyAnalysis(
                "matching_allow",
                ("default_allow_all_policy_applies",),
                "high",
                (
                    "No ACL section is defined, so Tailscale's default allow-all policy applies.",
                ),
            )
        fragment = _suggest_fragment(
            acl_rules, grants, source_selectors, target_selectors, request
        )
        if fragment is None:
            return _indeterminate(
                "A unique safe source or target selector is unavailable for a policy suggestion."
            )
        return PolicyAnalysis(
            "missing_allow",
            ("explicit_empty_acl_policy_denies_requested_flow",),
            "high",
            (
                "The explicit empty ACL policy denies this flow; review the proposed fragment with a tailnet policy administrator before applying it.",
            ),
            fragment,
        )

    fragment = _suggest_fragment(
        acl_rules, grants, source_selectors, target_selectors, request
    )
    if fragment is None:
        return _indeterminate(
            "A unique safe source or target selector is unavailable for a policy suggestion."
        )
    return PolicyAnalysis(
        "missing_allow",
        ("no_supported_policy_allow_matches_requested_flow",),
        "high",
        (
            "Review the proposed fragment with a tailnet policy administrator before applying it.",
        ),
        fragment,
    )


def policy_context(analysis: PolicyAnalysis | None) -> dict[str, Any] | None:
    """Return policy outcome metadata without selectors or a proposed fragment."""
    if not analysis:
        return None
    return {
        "outcome": analysis.outcome,
        "evidence": list(analysis.evidence),
        "confidence": analysis.confidence,
        "has_proposed_fragment": analysis.proposed_fragment is not None,
        "unresolved_checks": list(analysis.unresolved_checks),
    }


def _indeterminate(check: str) -> PolicyAnalysis:
    return PolicyAnalysis(
        "indeterminate",
        ("policy_subset_not_safely_evaluable",),
        "low",
        (check,),
    )


def _source_selectors(device: dict[str, Any]) -> tuple[str, ...] | None:
    tags = _tags(device)
    user = device.get("user")
    selectors = tags + ((user,) if isinstance(user, str) and user else ())
    return selectors or None


def _target_selectors(device: dict[str, Any], target_ip: str) -> tuple[str, ...] | None:
    tags = _tags(device)
    user = device.get("user")
    return tags + (target_ip,) + ((user,) if isinstance(user, str) and user else ())


def _tags(device: dict[str, Any]) -> tuple[str, ...]:
    tags = device.get("tags")
    if not isinstance(tags, list):
        return ()
    return tuple(tag for tag in tags if isinstance(tag, str) and tag.startswith("tag:"))


def _matches_acl(
    rule: Any,
    source: tuple[str, ...],
    target: tuple[str, ...],
    port: int,
) -> bool | None:
    if not isinstance(rule, dict) or set(rule) - {"action", "src", "dst"}:
        return None
    if rule.get("action") != "accept":
        return None
    src, dst = rule.get("src"), rule.get("dst")
    if not _string_list(src) or not _string_list(dst):
        return None
    return any(_matches_source(selector, source) for selector in src) and any(
        _matches_acl_destination(selector, source, target, port) for selector in dst
    )


def _matches_grant(
    grant: Any,
    source: tuple[str, ...],
    target: tuple[str, ...],
    port: int,
) -> bool | None:
    if not isinstance(grant, dict) or set(grant) - {"src", "dst", "ip"}:
        return None
    src, dst, ip = grant.get("src"), grant.get("dst"), grant.get("ip")
    if not _string_list(src) or not _string_list(dst) or not _string_list(ip):
        return None
    return (
        any(_matches_source(selector, source) for selector in src)
        and any(selector in target for selector in dst)
        and any(_matches_grant_ip(selector, port) for selector in ip)
    )


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _matches_source(selector: str, source: tuple[str, ...]) -> bool:
    return selector in source or selector == "autogroup:member"


def _matches_acl_destination(
    selector: str, source: tuple[str, ...], target: tuple[str, ...], port: int
) -> bool:
    destination, separator, port_selector = selector.rpartition(":")
    if not separator:
        return False
    return (port_selector == str(port) or port_selector == "*") and (
        destination in target
        or (destination == "autogroup:self" and _shared_user(source, target))
    )


def _matches_grant_ip(selector: str, port: int) -> bool:
    protocol, separator, port_selector = selector.partition(":")
    return separator == ":" and protocol == "tcp" and port_selector in {str(port), "*"}


def _suggest_fragment(
    acl_rules: list[Any],
    grants: list[Any],
    source: tuple[str, ...],
    target: tuple[str, ...],
    request: ConnectivityRequest,
) -> dict[str, Any] | None:
    source_tag = next(
        (selector for selector in source if selector.startswith("tag:")), None
    )
    source_selector = _suggestion_source_selector(source)
    if source_selector is None:
        return None
    target_tag = next(
        (selector for selector in target if selector.startswith("tag:")), None
    )
    if grants and not acl_rules:
        if not target_tag:
            return None
        return {
            "src": [source_selector],
            "dst": [target_tag],
            "ip": [f"tcp:{request.port}"],
        }
    shared_user = _shared_user(source, target)
    if shared_user and not source_tag and not target_tag:
        return {
            "action": "accept",
            "src": [shared_user],
            "dst": [f"autogroup:self:{request.port}"],
        }
    return {
        "action": "accept",
        "src": [source_selector],
        "dst": [f"{target[0]}:{request.port}"],
    }


def _shared_user(source: tuple[str, ...], target: tuple[str, ...]) -> str | None:
    source_users = {selector for selector in source if "@" in selector}
    target_users = {selector for selector in target if "@" in selector}
    shared = source_users & target_users
    return next(iter(shared)) if len(shared) == 1 else None


def _suggestion_source_selector(source: tuple[str, ...]) -> str | None:
    tags = tuple(selector for selector in source if selector.startswith("tag:"))
    if len(tags) == 1:
        # A device tag is a narrower, machine-specific ACL identity than its owner.
        return tags[0]
    if tags:
        return None
    users = tuple(selector for selector in source if not selector.startswith("tag:"))
    return users[0] if len(users) == 1 else None
