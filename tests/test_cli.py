"""Tests for the connectivity command-line workflow."""

import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from tailscale_troubleshooter import cli
from tailscale_troubleshooter.connectivity import (
    ConnectivityEvaluation,
    ConnectivityRequest,
    ProbeResult,
    ProbeStatus,
    TailscalePreflight,
    TailscaleState,
)

runner = CliRunner()


def reachable_evaluation() -> ConnectivityEvaluation:
    request = ConnectivityRequest(target="100.64.0.10", port=443, timeout=5)
    return ConnectivityEvaluation(
        request=request,
        tailscale_ping=ProbeResult("tailscale_ping", ProbeStatus.REACHABLE, "success"),
        tcp=ProbeResult("tcp", ProbeStatus.REACHABLE, "success"),
    )


def ready_preflight() -> TailscalePreflight:
    return TailscalePreflight(
        TailscaleState.READY,
        "connected",
        backend_state="Running",
        tailnet="example-tailnet",
    )


def test_help_includes_ai_environment_setup() -> None:
    result = runner.invoke(cli.app, ["--help"])

    assert result.exit_code == 0
    assert "NEBIUS_API_KEY" in result.stdout
    assert "--allow-ai" in result.stdout
    assert "--ai-timeout" in result.stdout
    assert "--tailnet" in result.stdout
    assert "Default AI timeout: 10 seconds." in result.stdout


def test_question_renders_local_verdict(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443"])

    assert result.exit_code == 0
    assert "connectivity exists" in result.stdout
    assert "100.64.0.10" in result.stdout


def test_json_output_uses_same_local_verdict(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443", "--json"])

    assert result.exit_code == 0
    assert '"verdict": "established"' in result.stdout


def test_invalid_question_does_not_collect(monkeypatch) -> None:
    def fail_if_called(*args, **kwargs):
        raise AssertionError("collector must not run")

    monkeypatch.setattr(cli, "collect_connectivity", fail_if_called)

    result = runner.invoke(cli.app, ["can I access this webserver?"])

    assert result.exit_code == 2
    assert "exactly one IP address" in result.stderr


def test_nonready_preflight_skips_target_and_ai_work(monkeypatch) -> None:
    inactive = TailscalePreflight(TailscaleState.INACTIVE, "local_client_not_connected")
    monkeypatch.setattr(cli, "check_tailscale_connection", lambda **kwargs: inactive)
    monkeypatch.setattr(
        cli,
        "collect_connectivity",
        lambda request: (_ for _ in ()).throw(
            AssertionError("target probe must not run")
        ),
    )
    monkeypatch.setattr(
        cli,
        "evaluate_evidence",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("AI must not run")
        ),
    )

    result = runner.invoke(
        cli.app,
        ["can I access 100.64.0.10 on port 443", "--allow-ai"],
    )

    assert result.exit_code == 1
    assert "local Tailscale client is not connected" in result.stdout
    assert "targeted connectivity" not in result.stdout


def test_expected_tailnet_is_passed_to_preflight(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def preflight(**kwargs):
        captured.update(kwargs)
        return ready_preflight()

    monkeypatch.setattr(cli, "check_tailscale_connection", preflight)
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )

    result = runner.invoke(
        cli.app,
        ["can I access 100.64.0.10", "--tailnet", "example-tailnet"],
    )

    assert result.exit_code == 0
    assert captured["expected_tailnet"] == "example-tailnet"


def test_package_import_is_not_shadowed_by_the_script() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from tailscale_troubleshooter.connectivity import parse_request",
        ],
        capture_output=True,
        cwd=Path(__file__).parent.parent,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_renamed_script_exposes_the_same_help() -> None:
    result = subprocess.run(
        [sys.executable, "run_troubleshooter.py", "--help"],
        capture_output=True,
        cwd=Path(__file__).parent.parent,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "--ai-timeout" in result.stdout
