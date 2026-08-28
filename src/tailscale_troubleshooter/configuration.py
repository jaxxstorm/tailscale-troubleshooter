"""Read-only Tailscale API evidence and bounded configuration investigation."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from tailscale_troubleshooter.connectivity import (
    ConnectivityRequest,
    TailscalePreflight,
)
from tailscale_troubleshooter.policy import PolicyAnalysis, evaluate_policy

API_BASE_URL = "https://api.tailscale.com/api/v2"
DEFAULT_API_TIMEOUT = 10.0
DEFAULT_API_MAX_CALLS = 6
DEFAULT_AGENT_MAX_TURNS = 4
MAX_CONFIGURATION_LIMIT = 10


@dataclass(frozen=True, slots=True)
class ApiWarning:
    category: str
    message: str


@dataclass(frozen=True, slots=True)
class ApiEvidence:
    source: str
    findings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SourceCitation:
    title: str
    url: str
    excerpt: str


@dataclass(frozen=True, slots=True)
class TavilyWarning:
    category: str
    message: str


@dataclass(slots=True)
class AclRemediation:
    sources: list[SourceCitation] = field(default_factory=list)
    observations: tuple[str, ...] = ()
    candidate_guidance: tuple[str, ...] = ()
    confidence: str = "low"
    unresolved_checks: tuple[str, ...] = ()
    warnings: list[TavilyWarning] = field(default_factory=list)

    def public_dict(self) -> dict[str, Any]:
        return {
            "sources": [
                {"title": source.title, "url": source.url, "excerpt": source.excerpt}
                for source in self.sources
            ],
            "observations": list(self.observations),
            "candidate_guidance": list(self.candidate_guidance),
            "confidence": self.confidence,
            "unresolved_checks": list(self.unresolved_checks),
            "warnings": [
                {"category": warning.category, "message": warning.message}
                for warning in self.warnings
            ],
        }


@dataclass(frozen=True, slots=True)
class ConfigurationConclusion:
    observations: tuple[str, ...]
    candidate_causes: tuple[str, ...]
    confidence: str
    unresolved_checks: tuple[str, ...]
    next_steps: tuple[str, ...]


@dataclass(slots=True)
class ConfigurationAssessment:
    evidence: list[ApiEvidence] = field(default_factory=list)
    warnings: list[ApiWarning] = field(default_factory=list)
    conclusion: ConfigurationConclusion | None = None
    remediation: AclRemediation | None = None
    policy_analysis: PolicyAnalysis | None = None

    def public_dict(self) -> dict[str, Any]:
        return {
            "evidence": [
                {"source": evidence.source, "findings": list(evidence.findings)}
                for evidence in self.evidence
            ],
            "warnings": [
                {"category": warning.category, "message": warning.message}
                for warning in self.warnings
            ],
            "conclusion": (
                {
                    "observations": list(self.conclusion.observations),
                    "candidate_causes": list(self.conclusion.candidate_causes),
                    "confidence": self.conclusion.confidence,
                    "unresolved_checks": list(self.conclusion.unresolved_checks),
                    "next_steps": list(self.conclusion.next_steps),
                }
                if self.conclusion
                else None
            ),
            "remediation": (
                self.remediation.public_dict() if self.remediation else None
            ),
            "policy_analysis": (
                self.policy_analysis.public_dict() if self.policy_analysis else None
            ),
        }


def render_configuration_human(assessment: ConfigurationAssessment) -> str:
    """Render sanitized configuration evidence separately from local probes."""
    lines = ["Configuration assessment:"]
    for evidence in assessment.evidence:
        lines.append(f"- {evidence.source}: {', '.join(evidence.findings)}")
    for warning in assessment.warnings:
        lines.append(f"- Warning ({warning.category}): {warning.message}")
    if assessment.conclusion:
        conclusion = assessment.conclusion
        lines.extend(("", f"Confidence: {conclusion.confidence}"))
        lines.extend(f"Observation: {item}" for item in conclusion.observations)
        lines.extend(f"Candidate: {item}" for item in conclusion.candidate_causes)
        lines.extend(f"Unresolved: {item}" for item in conclusion.unresolved_checks)
        lines.extend(f"Next step: {item}" for item in conclusion.next_steps)
    if assessment.policy_analysis:
        analysis = assessment.policy_analysis
        lines.append("\nLocal policy analysis:")
        lines.append(f"- Outcome: {analysis.outcome}")
        lines.append(f"- Confidence: {analysis.confidence}")
        lines.extend(f"- Evidence: {item}" for item in analysis.evidence)
        if analysis.proposed_fragment:
            rule_type = (
                "direct grant"
                if "ip" in analysis.proposed_fragment
                else "ACL accept rule"
            )
            lines.extend(
                (
                    f"- Proposed {rule_type} addition (review required; not applied):",
                    json.dumps(analysis.proposed_fragment, indent=2, sort_keys=True),
                )
            )
        lines.extend(f"- Unresolved: {item}" for item in analysis.unresolved_checks)
    if assessment.remediation:
        remediation = assessment.remediation
        lines.append("\nACL and grant guidance:")
        lines.extend(
            f"- Source: {source.title} ({source.url})" for source in remediation.sources
        )
        lines.extend(f"- Observation: {item}" for item in remediation.observations)
        lines.extend(f"- Candidate: {item}" for item in remediation.candidate_guidance)
        lines.extend(f"- Unresolved: {item}" for item in remediation.unresolved_checks)
        for warning in remediation.warnings:
            lines.append(f"- Warning ({warning.category}): {warning.message}")
    return "\n".join(lines)


class TailscaleApiError(RuntimeError):
    """A sanitized failure from the Tailscale API."""

    def __init__(self, category: str) -> None:
        super().__init__(category)
        self.category = category


Requester = Callable[[str, dict[str, str], float], Any]


class TailscaleApiClient:
    """A narrowly scoped client for the read-only investigation endpoints."""

    def __init__(
        self,
        tailnet: str,
        api_key: str,
        timeout: float,
        requester: Requester | None = None,
    ) -> None:
        if not tailnet:
            raise TailscaleApiError("tailnet_unavailable")
        if not 0 < timeout <= MAX_CONFIGURATION_LIMIT * 3:
            raise TailscaleApiError("api_timeout_invalid")
        self._tailnet = tailnet
        self._api_key = api_key
        self._timeout = timeout
        self._requester = requester or _default_requester

    def list_devices(self) -> list[dict[str, Any]]:
        payload = self._get("devices")
        devices = payload.get("devices") if isinstance(payload, dict) else payload
        if not isinstance(devices, list):
            raise TailscaleApiError("api_response_invalid")
        return [device for device in devices if isinstance(device, dict)]

    def get_acl_policy(self) -> Any:
        return self._get("acl")

    def _get(self, resource: str) -> Any:
        if resource not in {"devices", "acl"}:
            raise TailscaleApiError("api_operation_rejected")
        tailnet = quote(self._tailnet, safe="")
        url = f"{API_BASE_URL}/tailnet/{tailnet}/{resource}"
        return self._requester(
            url,
            {
                "Accept": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            self._timeout,
        )


def create_api_client(
    preflight: TailscalePreflight,
    *,
    timeout: float,
    requester: Requester | None = None,
) -> tuple[TailscaleApiClient | None, ApiWarning | None]:
    """Create a client after ready local preflight permits API collection."""
    load_dotenv()
    api_key = os.getenv("TAILSCALE_API_KEY")
    if not api_key:
        return None, ApiWarning(
            "api_key_missing", "Set TAILSCALE_API_KEY to enable API evaluation."
        )
    if not preflight.tailnet:
        return None, ApiWarning(
            "tailnet_unavailable", "Local tailnet identity is unavailable."
        )
    try:
        return TailscaleApiClient(preflight.tailnet, api_key, timeout, requester), None
    except TailscaleApiError as exc:
        return None, ApiWarning(exc.category, "Tailscale API configuration is invalid.")


class ConfigurationInvestigator:
    """Collect and sanitize evidence for one fixed source-target investigation."""

    def __init__(
        self,
        client: TailscaleApiClient,
        preflight: TailscalePreflight,
        request: ConnectivityRequest,
        max_calls: int,
    ) -> None:
        self._client = client
        self._preflight = preflight
        self._request = request
        self._max_calls = max_calls
        self._calls = 0
        self._devices: list[dict[str, Any]] | None = None
        self._source: dict[str, Any] | None = None
        self._target: dict[str, Any] | None = None
        self._policy: Any = None
        self._completed_tools: set[str] = set()

    def initial_evidence(self) -> ConfigurationAssessment:
        assessment = ConfigurationAssessment()
        for tool_name in ("source_device", "target_device", "acl_policy"):
            evidence, warning = self.run_tool(tool_name)
            if evidence:
                assessment.evidence.append(evidence)
            if warning:
                assessment.warnings.append(warning)
        assessment.policy_analysis = evaluate_policy(
            self._policy, self._source, self._target, self._request
        )
        if any(
            evidence.source == "target_device"
            and "device_not_resolved" in evidence.findings
            for evidence in assessment.evidence
        ):
            assessment.conclusion = ConfigurationConclusion(
                observations=(
                    "The requested target address was not found in the active tailnet device inventory.",
                ),
                candidate_causes=(
                    "The target address may be stale, belong to another tailnet, or not be a managed device.",
                ),
                confidence="medium",
                unresolved_checks=(
                    "Confirm the target device's current Tailscale address and tailnet membership.",
                ),
                next_steps=(
                    "Check the target device's Tailscale client for its current address and tailnet.",
                ),
            )
        return assessment

    def provider_diagnostics(self) -> dict[str, Any]:
        """Return collected raw diagnostics only for the provider redaction boundary."""
        return {
            "source_device": self._source,
            "target_device": self._target,
            "tailnet_policy": self._policy,
        }

    def run_tool(self, tool_name: str) -> tuple[ApiEvidence | None, ApiWarning | None]:
        if tool_name not in {
            "source_device",
            "target_device",
            "acl_policy",
            "source_posture",
            "target_posture",
        }:
            return None, ApiWarning(
                "tool_rejected", "An unsupported configuration tool was rejected."
            )
        if tool_name in self._completed_tools:
            return None, ApiWarning(
                "tool_duplicate", "A duplicate configuration tool call was skipped."
            )
        if self._calls >= self._max_calls:
            return None, ApiWarning(
                "api_call_limit", "The configuration API call limit was reached."
            )
        self._calls += 1
        self._completed_tools.add(tool_name)
        try:
            if tool_name == "acl_policy":
                self._policy = self._client.get_acl_policy()
                return _sanitize_policy(self._policy), None
            devices = self._load_devices()
            if tool_name == "source_device":
                self._source = _resolve_source(devices, self._preflight)
                return _sanitize_device("source_device", self._source), None
            if tool_name == "target_device":
                self._target = _resolve_target(devices, self._request.target)
                return _sanitize_device("target_device", self._target), None
            device = self._source if tool_name == "source_posture" else self._target
            return _sanitize_posture(tool_name, device), None
        except TailscaleApiError as exc:
            return None, ApiWarning(
                exc.category, "Tailscale API evidence was unavailable."
            )

    def _load_devices(self) -> list[dict[str, Any]]:
        if self._devices is None:
            self._devices = self._client.list_devices()
        return self._devices


def _resolve_source(
    devices: Sequence[dict[str, Any]], preflight: TailscalePreflight
) -> dict[str, Any] | None:
    for device in devices:
        if (
            preflight.source_device_id
            and device.get("id") == preflight.source_device_id
        ):
            return device
        addresses = _device_addresses(device)
        if any(address in preflight.source_addresses for address in addresses):
            return device
    return None


def _resolve_target(
    devices: Sequence[dict[str, Any]], target: str
) -> dict[str, Any] | None:
    return next(
        (device for device in devices if target in _device_addresses(device)), None
    )


def _device_addresses(device: dict[str, Any]) -> tuple[str, ...]:
    addresses = device.get("addresses") or device.get("tailscaleIPs") or []
    return tuple(address for address in addresses if isinstance(address, str))


def _sanitize_device(source: str, device: dict[str, Any] | None) -> ApiEvidence:
    if not device:
        return ApiEvidence(source, ("device_not_resolved",))
    findings = ["device_resolved"]
    if isinstance(device.get("authorized"), bool):
        findings.append(f"authorized={device['authorized']}")
    if isinstance(device.get("postureAttributes"), list):
        findings.append("posture_attributes_present")
    return ApiEvidence(source, tuple(findings))


def _sanitize_posture(source: str, device: dict[str, Any] | None) -> ApiEvidence:
    if not device:
        return ApiEvidence(source, ("device_not_resolved",))
    attributes = device.get("postureAttributes")
    if not isinstance(attributes, list):
        return ApiEvidence(source, ("posture_evidence_unavailable",))
    return ApiEvidence(
        source, ("posture_evidence_available", f"attribute_count={len(attributes)}")
    )


def _sanitize_policy(policy: Any) -> ApiEvidence:
    if isinstance(policy, str):
        return ApiEvidence("acl_policy", ("policy_document_available",))
    if not isinstance(policy, dict):
        raise TailscaleApiError("api_response_invalid")
    findings = ["policy_document_available"]
    for policy_field in ("acls", "grants", "postures"):
        value = policy.get(policy_field)
        if isinstance(value, list):
            findings.append(f"{policy_field}_count={len(value)}")
    return ApiEvidence("acl_policy", tuple(findings))


def _default_requester(url: str, headers: dict[str, str], timeout: float) -> Any:
    request = Request(url, headers=headers, method="GET")
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise TailscaleApiError("api_authorization_failed") from None
        if exc.code == 429:
            raise TailscaleApiError("api_rate_limited") from None
        raise TailscaleApiError("api_request_failed") from None
    except TimeoutError:
        raise TailscaleApiError("api_timeout") from None
    except (URLError, ValueError, OSError):
        raise TailscaleApiError("api_request_failed") from None
