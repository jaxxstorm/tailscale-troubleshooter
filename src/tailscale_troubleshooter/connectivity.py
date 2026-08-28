"""Bounded local connectivity collection and rendering."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class InputError(ValueError):
    """Raised when a question cannot be converted into one safe request."""


class ProbeStatus(StrEnum):
    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"
    INDETERMINATE = "indeterminate"
    NOT_RUN = "not_run"


class ConnectivityVerdict(StrEnum):
    ESTABLISHED = "established"
    NOT_ESTABLISHED = "not_established"


class TailscaleState(StrEnum):
    READY = "ready"
    INACTIVE = "inactive"
    UNAVAILABLE = "unavailable"
    INDETERMINATE = "indeterminate"
    TAILNET_MISMATCH = "tailnet_mismatch"


@dataclass(frozen=True, slots=True)
class ConnectivityRequest:
    target: str
    port: int | None
    timeout: float


@dataclass(frozen=True, slots=True)
class ProbeResult:
    name: str
    status: ProbeStatus
    reason: str


@dataclass(frozen=True, slots=True)
class TailscalePreflight:
    state: TailscaleState
    reason: str
    backend_state: str | None = None
    tailnet: str | None = None
    source_device_id: str | None = None
    source_addresses: tuple[str, ...] = ()

    @property
    def ready(self) -> bool:
        return self.state is TailscaleState.READY

    def public_dict(self) -> dict[str, str | None]:
        """Return local state that is safe to render outside the process."""
        return {
            "state": self.state,
            "reason": self.reason,
            "backend_state": self.backend_state,
            "tailnet": self.tailnet,
        }


@dataclass(frozen=True, slots=True)
class ConnectivityEvaluation:
    request: ConnectivityRequest
    tailscale_ping: ProbeResult
    tcp: ProbeResult
    ai_summary: str | None = None
    ai_warning: str | None = None
    preflight: TailscalePreflight | None = None

    @property
    def verdict(self) -> ConnectivityVerdict:
        probes = [self.tailscale_ping]
        if self.tcp.status is not ProbeStatus.NOT_RUN:
            probes.append(self.tcp)
        if all(probe.status is ProbeStatus.REACHABLE for probe in probes):
            return ConnectivityVerdict.ESTABLISHED
        return ConnectivityVerdict.NOT_ESTABLISHED

    @property
    def exit_code(self) -> int:
        return 0 if self.verdict is ConnectivityVerdict.ESTABLISHED else 1

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        if self.preflight:
            payload["preflight"] = self.preflight.public_dict()
        payload["verdict"] = self.verdict
        return payload


IP_TOKEN = re.compile(r"[0-9A-Fa-f:.]+")
URL_TOKEN = re.compile(
    r"(?P<scheme>https?)://(?:\[(?P<ipv6>[0-9A-Fa-f:.]+)\]|"
    r"(?P<ipv4>(?:\d{1,3}\.){3}\d{1,3}))"
    r"(?::(?P<port>\d+))?",
    re.IGNORECASE,
)
PORT_TOKEN = re.compile(r"\bport\s+(?P<port>\d+)\b", re.IGNORECASE)
MAX_TIMEOUT_SECONDS = 30.0


def parse_request(
    question: str, *, port: int | None = None, timeout: float = 5.0
) -> ConnectivityRequest:
    """Extract one IP target and, when available, one TCP port."""
    if not 0 < timeout <= MAX_TIMEOUT_SECONDS:
        raise InputError(
            f"timeout must be greater than 0 and at most {MAX_TIMEOUT_SECONDS:g}"
        )

    targets = _extract_targets(question)
    if not targets:
        raise InputError("include exactly one IP address in the question")
    if len(targets) > 1:
        raise InputError("include only one IP address in the question")

    ports = _extract_ports(question)
    if port is not None:
        ports.append(port)
    selected_port = _select_port(ports)
    return ConnectivityRequest(target=targets[0], port=selected_port, timeout=timeout)


def _extract_targets(question: str) -> list[str]:
    targets: list[str] = []
    for match in URL_TOKEN.finditer(question):
        _append_target(targets, match["ipv4"] or match["ipv6"])

    question_without_urls = URL_TOKEN.sub(" ", question)
    for token in IP_TOKEN.findall(question_without_urls):
        _append_target(targets, token.strip("[](),.;"))
    return targets


def _append_target(targets: list[str], candidate: str) -> None:
    try:
        target = str(ipaddress.ip_address(candidate))
    except ValueError:
        return
    if target not in targets:
        targets.append(target)


def _extract_ports(question: str) -> list[int]:
    ports = [int(match["port"]) for match in PORT_TOKEN.finditer(question)]
    for match in URL_TOKEN.finditer(question):
        if match["port"]:
            ports.append(int(match["port"]))
        elif match["scheme"].lower() == "https":
            ports.append(443)
        else:
            ports.append(80)
    return ports


def _select_port(ports: Sequence[int]) -> int | None:
    if not ports:
        return None
    if any(not 1 <= port <= 65535 for port in ports):
        raise InputError("port must be between 1 and 65535")
    unique_ports = set(ports)
    if len(unique_ports) != 1:
        raise InputError("provide only one TCP port")
    return ports[0]


def check_tailscale_connection(
    *,
    timeout: float,
    expected_tailnet: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> TailscalePreflight:
    """Inspect the local Tailscale connection before target-specific probes."""
    try:
        completed = runner(
            ["tailscale", "status", "--json"],
            capture_output=True,
            check=False,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        return TailscalePreflight(TailscaleState.UNAVAILABLE, "tailscale_not_found")
    except subprocess.TimeoutExpired:
        return TailscalePreflight(TailscaleState.UNAVAILABLE, "status_timeout")
    except OSError:
        return TailscalePreflight(TailscaleState.UNAVAILABLE, "status_unavailable")

    if completed.returncode != 0:
        return TailscalePreflight(TailscaleState.UNAVAILABLE, "status_command_failed")

    try:
        status = json.loads(completed.stdout)
        backend_state = status["BackendState"]
    except (TypeError, ValueError, KeyError):
        return TailscalePreflight(TailscaleState.INDETERMINATE, "status_json_invalid")

    if not isinstance(backend_state, str):
        return TailscalePreflight(TailscaleState.INDETERMINATE, "status_json_invalid")
    tailnet = _tailnet_name(status)
    source_device_id, source_addresses = _source_device_hints(status)
    if backend_state != "Running":
        return TailscalePreflight(
            TailscaleState.INACTIVE,
            "local_client_not_connected",
            backend_state=backend_state,
            tailnet=tailnet,
            source_device_id=source_device_id,
            source_addresses=source_addresses,
        )
    if expected_tailnet and tailnet != expected_tailnet:
        reason = "tailnet_name_unavailable" if tailnet is None else "tailnet_mismatch"
        return TailscalePreflight(
            TailscaleState.TAILNET_MISMATCH,
            reason,
            backend_state=backend_state,
            tailnet=tailnet,
            source_device_id=source_device_id,
            source_addresses=source_addresses,
        )
    return TailscalePreflight(
        TailscaleState.READY,
        "connected",
        backend_state=backend_state,
        tailnet=tailnet,
        source_device_id=source_device_id,
        source_addresses=source_addresses,
    )


def _tailnet_name(status: object) -> str | None:
    if not isinstance(status, dict):
        return None
    current_tailnet = status.get("CurrentTailnet")
    if not isinstance(current_tailnet, dict):
        return None
    name = current_tailnet.get("Name")
    return name if isinstance(name, str) and name else None


def _source_device_hints(status: object) -> tuple[str | None, tuple[str, ...]]:
    if not isinstance(status, dict) or not isinstance(status.get("Self"), dict):
        return None, ()
    self = status["Self"]
    device_id = self.get("ID") if isinstance(self.get("ID"), str) else None
    addresses = self.get("TailscaleIPs")
    if not isinstance(addresses, list):
        return device_id, ()
    return device_id, tuple(
        address for address in addresses if isinstance(address, str)
    )


def run_tailscale_ping(
    request: ConnectivityRequest,
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> ProbeResult:
    """Run one read-only Tailscale ping without exposing command output."""
    command = [
        "tailscale",
        "ping",
        "-c",
        "1",
        "--timeout",
        f"{request.timeout:g}s",
        request.target,
    ]
    try:
        completed = runner(
            command,
            capture_output=True,
            check=False,
            text=True,
            timeout=request.timeout + 1,
        )
    except FileNotFoundError:
        return ProbeResult(
            "tailscale_ping", ProbeStatus.INDETERMINATE, "tailscale_not_found"
        )
    except subprocess.TimeoutExpired:
        return ProbeResult("tailscale_ping", ProbeStatus.INDETERMINATE, "timeout")
    except OSError:
        return ProbeResult(
            "tailscale_ping", ProbeStatus.INDETERMINATE, "command_unavailable"
        )

    if completed.returncode == 0:
        return ProbeResult("tailscale_ping", ProbeStatus.REACHABLE, "success")
    return ProbeResult("tailscale_ping", ProbeStatus.UNREACHABLE, "command_failed")


def run_tcp_probe(
    request: ConnectivityRequest,
    *,
    connector: Callable[..., socket.socket] = socket.create_connection,
) -> ProbeResult:
    """Run one TCP connection attempt when the request specifies a port."""
    if request.port is None:
        return ProbeResult("tcp", ProbeStatus.NOT_RUN, "port_not_requested")
    try:
        connection = connector((request.target, request.port), timeout=request.timeout)
        connection.close()
    except OSError:
        return ProbeResult("tcp", ProbeStatus.UNREACHABLE, "socket_failed")
    return ProbeResult("tcp", ProbeStatus.REACHABLE, "success")


def collect_connectivity(
    request: ConnectivityRequest,
    *,
    ping_runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    socket_connector: Callable[..., socket.socket] = socket.create_connection,
) -> ConnectivityEvaluation:
    """Collect the bounded local evidence for a single request."""
    return ConnectivityEvaluation(
        request=request,
        tailscale_ping=run_tailscale_ping(request, runner=ping_runner),
        tcp=run_tcp_probe(request, connector=socket_connector),
    )


def render_human(evaluation: ConnectivityEvaluation) -> str:
    """Render the local verdict without making a diagnosis."""
    request = evaluation.request
    port_text = f" on port {request.port}" if request.port is not None else ""
    lines = [
        f"The user asked to connect to device {request.target}{port_text}.",
    ]
    if evaluation.preflight:
        lines.append(f"Local Tailscale preflight: {evaluation.preflight.state}.")
        if evaluation.preflight.tailnet:
            lines.append(f"Connected tailnet: {evaluation.preflight.tailnet}.")
    lines.extend(
        [
            f"Tailscale ping: {evaluation.tailscale_ping.status} ({evaluation.tailscale_ping.reason}).",
        ]
    )
    if evaluation.tcp.status is ProbeStatus.NOT_RUN:
        lines.append("TCP connectivity was not evaluated because no port was supplied.")
    else:
        lines.append(f"TCP probe: {evaluation.tcp.status} ({evaluation.tcp.reason}).")

    if evaluation.verdict is ConnectivityVerdict.ESTABLISHED:
        if request.port is None:
            lines.append("We have determined that we can reach that device.")
        else:
            lines.append(
                "We have determined that connectivity exists and we can reach that device."
            )
    else:
        lines.append(
            "We have determined that the requested connectivity was not established."
        )
        lines.append(
            "Local probes alone do not identify the cause; configuration evidence follows."
        )

    if evaluation.ai_summary:
        lines.extend(("", "AI evidence summary:", evaluation.ai_summary))
    if evaluation.ai_warning:
        lines.extend(("", f"AI warning: {evaluation.ai_warning}"))
    return "\n".join(lines)


def render_json(evaluation: ConnectivityEvaluation) -> str:
    """Render a machine-readable representation of the same local evidence."""
    return json.dumps(evaluation.as_dict(), indent=2, sort_keys=True)


def render_preflight_human(preflight: TailscalePreflight) -> str:
    """Render a local-state verdict without attributing failure to the target."""
    lines = [f"Local Tailscale preflight: {preflight.state} ({preflight.reason})."]
    if preflight.tailnet:
        lines.append(f"Connected tailnet: {preflight.tailnet}.")
    if preflight.state is TailscaleState.INACTIVE:
        lines.append("The local Tailscale client is not connected.")
    elif preflight.state is TailscaleState.TAILNET_MISMATCH:
        lines.append(
            "The local Tailscale client is connected to an unexpected tailnet."
        )
    elif preflight.state is TailscaleState.UNAVAILABLE:
        lines.append("The local Tailscale daemon could not be reached.")
    else:
        lines.append("The local Tailscale state could not be determined.")
    lines.append(
        "Inspect or start the local Tailscale client, then run this check again."
    )
    lines.append("The troubleshooter did not change Tailscale configuration.")
    return "\n".join(lines)


def render_preflight_json(preflight: TailscalePreflight) -> str:
    """Render a machine-readable local-state verdict."""
    return json.dumps(preflight.public_dict(), indent=2, sort_keys=True)
