"""Opt-in, sanitized provider tracing and a bounded private cache."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

CACHE_VERSION = 1
DEFAULT_CACHE_TTL_SECONDS = 15 * 60
MAX_CACHE_ENTRIES = 50
MAX_DETAIL_LENGTH = 600
_TRUTHY = {"1", "true", "yes", "on"}
_FORBIDDEN_DETAIL_KEYS = {
    "api_key",
    "authorization",
    "credential",
    "headers",
    "policy",
    "prompt",
    "selectors",
    "selector",
    "token",
    "fragment",
    "tool_arguments",
    "payload",
    "command_output",
}
_EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_SELECTOR = re.compile(r"\b(?:tag|user|group|autogroup):[\w-]+")
_SECRET = re.compile(
    r"(?i)\b(?:api[ _-]?key|bearer|authorization)\b(?:\s*[:=]?\s*\S+)?"
)
_POLICY_SHAPED_RESPONSE = re.compile(r'(?i)"(?:acls|grants|src|dst|action|ip)"\s*:')


@dataclass(frozen=True, slots=True)
class TraceEvent:
    sequence: int
    timestamp_ms: int
    stage: str
    outcome: str
    elapsed_ms: int | None = None
    cache_state: str | None = None
    detail: dict[str, Any] | None = None


class TraceCollector:
    """Collect ordered events without retaining provider-sensitive data."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._events: list[TraceEvent] = []
        self._clock = clock

    def record(
        self,
        stage: str,
        outcome: str,
        *,
        elapsed_ms: int | None = None,
        cache_state: str | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> None:
        self._events.append(
            TraceEvent(
                sequence=len(self._events) + 1,
                timestamp_ms=round(self._clock() * 1000),
                stage=stage,
                outcome=outcome,
                elapsed_ms=elapsed_ms,
                cache_state=cache_state,
                detail=_sanitize_detail(detail) if detail else None,
            )
        )

    def public_events(self) -> list[dict[str, Any]]:
        return [asdict(event) for event in self._events]


def debug_enabled(flag: bool) -> bool:
    """Return whether explicit flag or a truthy environment value enables tracing."""
    return flag or os.getenv("TAILSCALE_TROUBLESHOOTER_DEBUG", "").lower() in _TRUTHY


def render_human_trace(trace: TraceCollector) -> str:
    """Render compact trace lines for stderr without serializing provider payloads."""
    lines = ["Debug trace:"]
    for event in trace.public_events():
        parts = [f"{event['sequence']:02d}", event["stage"], event["outcome"]]
        if event["cache_state"]:
            parts.append(f"cache={event['cache_state']}")
        if event["elapsed_ms"] is not None:
            parts.append(f"elapsed_ms={event['elapsed_ms']}")
        if event["detail"]:
            parts.append(json.dumps(event["detail"], sort_keys=True))
        lines.append(" ".join(parts))
    return "\n".join(lines)


def sanitize_response(value: str) -> str:
    """Return a bounded response excerpt that cannot expose common sensitive values."""
    return _sanitize_value(value)


class ProviderCache:
    """Private filesystem cache for already-sanitized provider results."""

    def __init__(
        self,
        root: Path | None = None,
        *,
        ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._root = root or _default_cache_root()
        self._ttl_seconds = ttl_seconds
        self._clock = clock

    @staticmethod
    def key(provider: str, request: Mapping[str, Any]) -> str:
        payload = json.dumps(
            {"version": CACHE_VERSION, "provider": provider, "request": request},
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def get(self, provider: str, key: str) -> tuple[str, dict[str, Any] | None]:
        path = self._path(provider, key)
        try:
            if not path.exists():
                return "miss", None
            payload = json.loads(path.read_text())
            if (
                not isinstance(payload, dict)
                or not isinstance(payload.get("created"), (int, float))
                or not isinstance(payload.get("value"), dict)
            ):
                path.unlink(missing_ok=True)
                return "invalid", None
            if self._clock() - payload["created"] > self._ttl_seconds:
                path.unlink(missing_ok=True)
                return "expired", None
            return "hit", payload["value"]
        except OSError:
            return "unavailable", None
        except (TypeError, ValueError, json.JSONDecodeError):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            return "invalid", None

    def set(self, provider: str, key: str, value: Mapping[str, Any]) -> str:
        try:
            self._root.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._root.chmod(0o700)
            self._prune()
            path = self._path(provider, key)
            with tempfile.NamedTemporaryFile(
                mode="w", dir=self._root, delete=False, encoding="utf-8"
            ) as temporary:
                json.dump({"created": self._clock(), "value": value}, temporary)
                temporary.flush()
                os.fchmod(temporary.fileno(), 0o600)
                temporary_path = Path(temporary.name)
            temporary_path.replace(path)
            path.chmod(0o600)
            return "write"
        except OSError:
            return "unavailable"

    def discard(self, provider: str, key: str) -> None:
        try:
            self._path(provider, key).unlink(missing_ok=True)
        except OSError:
            pass

    def _path(self, provider: str, key: str) -> Path:
        return self._root / f"v{CACHE_VERSION}-{provider}-{key}.json"

    def _prune(self) -> None:
        entries = sorted(
            self._root.glob(f"v{CACHE_VERSION}-*.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        for entry in entries[MAX_CACHE_ENTRIES - 1 :]:
            entry.unlink(missing_ok=True)


def _sanitize_detail(detail: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: _sanitize_value(value)
        for key, value in detail.items()
        if not any(forbidden in key.lower() for forbidden in _FORBIDDEN_DETAIL_KEYS)
    }


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        if _POLICY_SHAPED_RESPONSE.search(value):
            return "[redacted-policy]"
        text = _SECRET.sub("[redacted]", value)
        text = _EMAIL.sub("[redacted-email]", text)
        text = _IPV4.sub("[redacted-ip]", text)
        text = _SELECTOR.sub("[redacted-selector]", text)
        return text[:MAX_DETAIL_LENGTH]
    if isinstance(value, bool | int | float) or value is None:
        return value
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value[:10]]
    if isinstance(value, Mapping):
        return _sanitize_detail(value)
    return "[redacted]"


def _default_cache_root() -> Path:
    xdg_cache = os.getenv("XDG_CACHE_HOME")
    if xdg_cache:
        return Path(xdg_cache) / "tailscale-troubleshooter"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "tailscale-troubleshooter"
    return Path.home() / ".cache" / "tailscale-troubleshooter"
