"""Tests for bounded local connectivity evidence collection."""

import json
import subprocess
from pathlib import Path

import pytest

from tailscale_troubleshooter.connectivity import (
    ConnectivityRequest,
    InputError,
    ProbeStatus,
    TailscalePreflight,
    TailscaleState,
    check_tailscale_connection,
    collect_connectivity,
    parse_request,
    render_human,
    render_preflight_json,
    resolve_target,
    run_tailscale_ping,
    run_tcp_probe,
)

FIXTURES = Path(__file__).parent / "fixtures" / "diagnostics"


def test_parser_extracts_explicit_port() -> None:
    request = parse_request("why can't I access 100.64.0.10 on port 8080?")

    assert request.target == "100.64.0.10"
    assert request.port == 8080


@pytest.mark.parametrize(
    ("question", "target"),
    [
        ("can I reach Kratos on port 80?", "Kratos"),
        (
            "can I access kratos.example-tailnet.ts.net. on port 80?",
            "kratos.example-tailnet.ts.net",
        ),
    ],
)
def test_parser_extracts_device_names(question: str, target: str) -> None:
    request = parse_request(question)

    assert request.target == target
    assert request.port == 80


def test_parser_derives_https_port() -> None:
    request = parse_request("can I access https://100.64.0.10?")

    assert request.port == 443


def test_parser_preserves_an_ipv6_literal_target() -> None:
    request = parse_request("can I reach [fd7a:115c:a1e0::1] on port 443?")

    assert request.target == "fd7a:115c:a1e0::1"
    assert request.port == 443


def test_parser_extracts_an_https_url_with_an_explicit_port() -> None:
    request = parse_request("can I access https://100.64.0.10:8443?")

    assert request.target == "100.64.0.10"
    assert request.port == 8443


@pytest.mark.parametrize(
    "question",
    [
        "can I access a webserver?",
        "can I access 100.64.0.10 and 100.64.0.11?",
        "can I reach kratos and zeus?",
        "can I reach kratos and 100.64.0.10?",
    ],
)
def test_parser_rejects_ambiguous_targets(question: str) -> None:
    with pytest.raises(InputError):
        parse_request(question)


def test_parser_rejects_conflicting_ports_and_invalid_timeouts() -> None:
    with pytest.raises(InputError, match="only one TCP port"):
        parse_request("100.64.0.10 port 80", port=443)
    with pytest.raises(InputError, match="timeout"):
        parse_request("100.64.0.10", timeout=31)


def test_tailscale_ping_uses_one_shell_free_probe() -> None:
    captured: dict[str, object] = {}

    def runner(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0)

    result = run_tailscale_ping(
        ConnectivityRequest("100.64.0.10", None, 5), runner=runner
    )

    assert result.status is ProbeStatus.REACHABLE
    assert captured["command"] == [
        "tailscale",
        "ping",
        "-c",
        "1",
        "--timeout",
        "5s",
        "100.64.0.10",
    ]


def test_ping_command_output_is_private_to_provider_context() -> None:
    def runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, stderr="private failure")

    result = run_tailscale_ping(
        ConnectivityRequest("100.64.0.10", None, 5), runner=runner
    )
    evaluation = collect_connectivity(
        ConnectivityRequest("100.64.0.10", None, 5), ping_runner=runner
    )

    assert result.command_output == "private failure"
    assert "private failure" not in render_preflight_json(
        TailscalePreflight(TailscaleState.READY, "connected")
    )
    assert "command_output" not in evaluation.as_dict()["tailscale_ping"]


def test_preflight_accepts_a_running_tailnet_and_expected_name() -> None:
    captured: dict[str, object] = {}

    def runner(command, **kwargs):
        captured["command"] = command
        return subprocess.CompletedProcess(
            command, 0, stdout=(FIXTURES / "tailscale-ready.json").read_text()
        )

    result = check_tailscale_connection(
        timeout=5, expected_tailnet="example-tailnet", runner=runner
    )

    assert result.state is TailscaleState.READY
    assert result.tailnet == "example-tailnet"
    assert captured["command"] == ["tailscale", "status", "--json"]


def test_resolve_device_name_from_local_status_only() -> None:
    status = {
        "BackendState": "Running",
        "Peer": {
            "peer-id": {
                "HostName": "Kratos",
                "DNSName": "kratos.example-tailnet.ts.net.",
                "TailscaleIPs": ["100.90.122.48"],
            }
        },
    }

    def runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(status))

    preflight = check_tailscale_connection(timeout=5, runner=runner)
    short_name, short_reason = resolve_target(
        parse_request("can I reach kratos on port 80?"), preflight
    )
    fqdn, fqdn_reason = resolve_target(
        parse_request("can I reach KRATOS.EXAMPLE-TAILNET.TS.NET.?"), preflight
    )

    assert short_reason is None
    assert short_name is not None
    assert short_name.target == "100.90.122.48"
    assert short_name.requested_target == "kratos"
    assert fqdn_reason is None
    assert fqdn is not None
    assert fqdn.target == "100.90.122.48"

    captured: dict[str, object] = {}

    def ping_runner(command, **kwargs):
        captured["ping"] = command
        return subprocess.CompletedProcess(command, 0)

    class Connection:
        def close(self):
            pass

    def connector(address, **kwargs):
        captured["tcp"] = address
        return Connection()

    evaluation = collect_connectivity(
        short_name, ping_runner=ping_runner, socket_connector=connector
    )

    assert evaluation.exit_code == 0
    assert captured["ping"][-1] == "100.90.122.48"
    assert captured["tcp"] == ("100.90.122.48", 80)


@pytest.mark.parametrize(
    ("peers", "reason"),
    [
        ({}, "device_name_not_found"),
        (
            {
                "first": {"HostName": "kratos", "TailscaleIPs": ["100.64.0.10"]},
                "second": {"HostName": "Kratos", "TailscaleIPs": ["100.64.0.11"]},
            },
            "device_name_ambiguous",
        ),
        (
            {"peer": {"HostName": "kratos", "TailscaleIPs": ["192.0.2.1"]}},
            "device_name_address_unavailable",
        ),
    ],
)
def test_device_name_resolution_rejects_unknown_ambiguous_and_non_tailscale_addresses(
    peers: dict[str, object], reason: str
) -> None:
    status = {"BackendState": "Running", "Peer": peers}

    def runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(status))

    resolved, result_reason = resolve_target(
        parse_request("can I reach kratos?"),
        check_tailscale_connection(timeout=5, runner=runner),
    )

    assert resolved is None
    assert result_reason == reason


def test_preflight_public_output_redacts_source_device_hints() -> None:
    preflight = TailscalePreflight(
        TailscaleState.READY,
        "connected",
        tailnet="example-tailnet",
        source_device_id="source-id",
        source_addresses=("100.64.0.1",),
    )

    public = preflight.public_dict()

    assert "source_device_id" not in public
    assert "source_addresses" not in public


@pytest.mark.parametrize(
    "fixture, state",
    [
        ("tailscale-logged-out.json", TailscaleState.INACTIVE),
        ("tailscale-inactive.json", TailscaleState.INACTIVE),
        ("tailscale-malformed.json", TailscaleState.INDETERMINATE),
    ],
)
def test_preflight_classifies_nonready_status_json(
    fixture: str, state: TailscaleState
) -> None:
    def runner(command, **kwargs):
        return subprocess.CompletedProcess(
            command, 0, stdout=(FIXTURES / fixture).read_text()
        )

    result = check_tailscale_connection(timeout=5, runner=runner)

    assert result.state is state


def test_preflight_handles_unavailable_status_command() -> None:
    def runner(*args, **kwargs):
        raise FileNotFoundError

    result = check_tailscale_connection(timeout=5, runner=runner)

    assert result.state is TailscaleState.UNAVAILABLE
    assert result.reason == "tailscale_not_found"


def test_preflight_handles_status_timeout_and_command_failure() -> None:
    def timeout_runner(*args, **kwargs):
        raise subprocess.TimeoutExpired(["tailscale"], 5)

    timeout_result = check_tailscale_connection(timeout=5, runner=timeout_runner)

    assert timeout_result.state is TailscaleState.UNAVAILABLE
    assert timeout_result.reason == "status_timeout"

    def failed_runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 1)

    failed_result = check_tailscale_connection(timeout=5, runner=failed_runner)

    assert failed_result.state is TailscaleState.UNAVAILABLE
    assert failed_result.reason == "status_command_failed"


def test_preflight_detects_tailnet_mismatch() -> None:
    def runner(command, **kwargs):
        return subprocess.CompletedProcess(
            command, 0, stdout=(FIXTURES / "tailscale-other-tailnet.json").read_text()
        )

    result = check_tailscale_connection(
        timeout=5, expected_tailnet="example-tailnet", runner=runner
    )

    assert result.state is TailscaleState.TAILNET_MISMATCH
    assert '"tailnet": "other-tailnet"' in render_preflight_json(result)


@pytest.mark.parametrize(
    "error, expected_reason",
    [
        (FileNotFoundError(), "tailscale_not_found"),
        (subprocess.TimeoutExpired(["tailscale"], 5), "timeout"),
    ],
)
def test_tailscale_ping_indeterminate_errors(error, expected_reason: str) -> None:
    def runner(*args, **kwargs):
        raise error

    result = run_tailscale_ping(
        ConnectivityRequest("100.64.0.10", None, 5), runner=runner
    )

    assert result.status is ProbeStatus.INDETERMINATE
    assert result.reason == expected_reason


@pytest.mark.parametrize(
    ("output", "reason"),
    [
        ("peer's node key has expired", "peer_node_key_expired"),
        ("peer device is not authorized", "peer_not_authorized"),
        ("unrecognized failure 100.64.0.10", "command_failed"),
    ],
)
def test_tailscale_ping_classifies_only_safe_peer_failures(output, reason) -> None:
    def runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, stderr=output)

    result = run_tailscale_ping(
        ConnectivityRequest("100.64.0.10", None, 5), runner=runner
    )

    assert result.reason == reason
    assert "100.64" not in result.reason


def test_tcp_probe_handles_success_failure_and_missing_port() -> None:
    class Connection:
        def close(self):
            pass

    request = ConnectivityRequest("100.64.0.10", 443, 5)
    assert (
        run_tcp_probe(request, connector=lambda *args, **kwargs: Connection()).status
        is ProbeStatus.REACHABLE
    )
    assert (
        run_tcp_probe(
            request, connector=lambda *args, **kwargs: (_ for _ in ()).throw(OSError())
        ).status
        is ProbeStatus.UNREACHABLE
    )
    assert (
        run_tcp_probe(ConnectivityRequest("100.64.0.10", None, 5)).status
        is ProbeStatus.NOT_RUN
    )


def test_collection_and_renderer_distinguish_unchecked_tcp() -> None:
    def runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 0)

    evaluation = collect_connectivity(
        ConnectivityRequest("100.64.0.10", None, 5), ping_runner=runner
    )

    assert evaluation.exit_code == 0
    assert "TCP connectivity was not evaluated" in render_human(evaluation)
