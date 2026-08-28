"""Build bounded, redacted diagnostic context for external providers."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from tailscale_troubleshooter.connectivity import ConnectivityRequest, ProbeResult

MAX_CONTEXT_BYTES = 256_000
MAX_TEXT_BYTES = 64_000
_SENSITIVE_KEY = re.compile(
    r"(?i)(?:api[_-]?key|auth(?:entication)?[_-]?key|node[_-]?key|"
    r"cookie|authorization|credential|password|secret|token)"
)
_SENSITIVE_VALUE = re.compile(
    r"(?i)(?:tskey-(?:api|auth)-|nodekey[:_-]|bearer\s+|"
    r"(?:api|auth)[ _-]?key\s*[:=]\s*|authorization\s*[:=]\s*|"
    r"cookie\s*[:=]\s*)\S+"
)
_CREDENTIAL_URL = re.compile(r"https?://[^\s/@:]+:[^\s/@]+@", re.IGNORECASE)


class ProviderContextError(ValueError):
    """Raised when diagnostic context cannot safely fit a provider request."""


@dataclass(frozen=True, slots=True)
class ProviderDiagnosticContext:
    serialized: str
    digest: str
    metadata: dict[str, Any]


def build_provider_context(
    request: ConnectivityRequest,
    probes: Sequence[ProbeResult],
    assessment: Any,
    raw_diagnostics: Mapping[str, Any],
    *,
    max_bytes: int = MAX_CONTEXT_BYTES,
) -> ProviderDiagnosticContext:
    """Return one full, secret-redacted context shared by provider adapters."""
    redactions = [0]
    payload = _redact(
        {
            "request": {
                "requested_target": request.requested_target or request.target,
                "target_ip": request.target,
                "port": request.port,
            },
            "local_probes": [
                {
                    "name": probe.name,
                    "status": probe.status,
                    "reason": probe.reason,
                    **(
                        {"command_output": probe.command_output}
                        if probe.command_output
                        else {}
                    ),
                }
                for probe in probes
            ],
            "configuration_evidence": [
                {"source": item.source, "findings": list(item.findings)}
                for item in assessment.evidence
            ],
            "configuration_warnings": [
                warning.category for warning in assessment.warnings
            ],
            "diagnostics": dict(raw_diagnostics),
        },
        redactions,
    )
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    if len(serialized.encode("utf-8")) > max_bytes:
        raise ProviderContextError("provider_context_too_large")
    metadata = {
        "available": True,
        "sections": sorted(payload),
        "bytes": len(serialized.encode("utf-8")),
        "redactions": redactions[0],
    }
    return ProviderDiagnosticContext(
        serialized=serialized,
        digest=hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
        metadata=metadata,
    )


def _redact(value: Any, redactions: list[int]) -> Any:
    if isinstance(value, str):
        sanitized = _CREDENTIAL_URL.sub("[redacted-credential-url]", value)
        sanitized = _SENSITIVE_VALUE.sub("[redacted]", sanitized)
        if sanitized != value:
            redactions[0] += 1
        if len(sanitized.encode("utf-8")) > MAX_TEXT_BYTES:
            redactions[0] += 1
            return (
                sanitized.encode("utf-8")[:MAX_TEXT_BYTES].decode(
                    "utf-8", errors="ignore"
                )
                + "[truncated]"
            )
        return sanitized
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            if _SENSITIVE_KEY.search(key_text):
                redactions[0] += 1
                continue
            result[key_text] = _redact(item, redactions)
        return result
    if isinstance(value, Sequence) and not isinstance(value, bytes | bytearray):
        return [_redact(item, redactions) for item in value]
    if isinstance(value, bool | int | float) or value is None:
        return value
    redactions[0] += 1
    return "[redacted-unsupported]"
