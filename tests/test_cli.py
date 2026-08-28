"""Tests for the connectivity command-line workflow."""

import json
import subprocess
import sys
from io import StringIO
from pathlib import Path

from rich.console import Console
from typer.testing import CliRunner

from tailscale_troubleshooter import cli
from tailscale_troubleshooter.configuration import (
    ApiEvidence,
    ApiWarning,
    ConfigurationAssessment,
)
from tailscale_troubleshooter.connectivity import (
    ConnectivityEvaluation,
    ConnectivityRequest,
    ProbeResult,
    ProbeStatus,
    TailscalePreflight,
    TailscaleState,
    _StatusDevice,
)
from tailscale_troubleshooter.policy import PolicyAnalysis

runner = CliRunner()


def reachable_evaluation() -> ConnectivityEvaluation:
    request = ConnectivityRequest(target="100.64.0.10", port=443, timeout=5)
    return ConnectivityEvaluation(
        request=request,
        tailscale_ping=ProbeResult("tailscale_ping", ProbeStatus.REACHABLE, "success"),
        tcp=ProbeResult("tcp", ProbeStatus.REACHABLE, "success"),
    )


def unreachable_evaluation() -> ConnectivityEvaluation:
    request = ConnectivityRequest(target="100.64.0.10", port=443, timeout=5)
    return ConnectivityEvaluation(
        request=request,
        tailscale_ping=ProbeResult("tailscale_ping", ProbeStatus.UNREACHABLE, "failed"),
        tcp=ProbeResult("tcp", ProbeStatus.UNREACHABLE, "socket_failed"),
    )


def ready_preflight() -> TailscalePreflight:
    return TailscalePreflight(
        TailscaleState.READY,
        "connected",
        backend_state="Running",
        tailnet="example-tailnet",
    )


def ready_name_preflight() -> TailscalePreflight:
    return TailscalePreflight(
        TailscaleState.READY,
        "connected",
        backend_state="Running",
        tailnet="example-tailnet",
        status_devices=(
            _StatusDevice(
                "kratos", "kratos.example-tailnet.ts.net.", ("100.90.122.48",)
            ),
        ),
    )


def test_help_includes_ai_environment_setup() -> None:
    result = runner.invoke(cli.app, ["--help"])

    assert result.exit_code == 0
    assert "NEBIUS_API_KEY" in result.stdout
    assert "--allow-ai" not in result.stdout
    assert "--ai-timeout" in result.stdout
    assert "--tailnet" in result.stdout
    assert "--allow-api" not in result.stdout
    assert "--tavily-timeout" in result.stdout
    assert "Default AI timeout: 30 seconds." in result.stdout
    assert "review-required ACL or grant fragment" in result.stdout


def test_interactive_reporter_renders_only_human_output(monkeypatch) -> None:
    output = StringIO()
    monkeypatch.setattr(cli, "console", Console(file=output, force_terminal=True))

    reporter, renderer = cli._interactive_reporter(False)
    assert reporter is not None
    assert renderer is not None
    reporter.milestone("Checked requested connectivity.")
    reporter.assistant_text("Safe final text.")
    reporter.finish_text()
    renderer.finish()

    assert "Checked requested connectivity." in output.getvalue()
    assert "Safe final text." in output.getvalue()
    assert cli._interactive_reporter(True) == (None, None)


def test_question_renders_local_verdict(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443"])

    assert result.exit_code == 0
    assert "You asked whether you could reach" in result.stdout
    assert "connectivity exists" in result.stdout
    assert "100.64.0.10" in result.stdout


def test_device_name_uses_resolved_ip_for_probes_and_configuration(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def collect(request):
        captured["probe_target"] = request.target
        return ConnectivityEvaluation(
            request=request,
            tailscale_ping=ProbeResult(
                "tailscale_ping", ProbeStatus.REACHABLE, "success"
            ),
            tcp=ProbeResult("tcp", ProbeStatus.REACHABLE, "success"),
        )

    class Investigator:
        def __init__(self, client, preflight, request, max_calls):
            captured["configuration_target"] = request.target

        @staticmethod
        def initial_evidence():
            return ConfigurationAssessment()

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_name_preflight()
    )
    monkeypatch.setattr(cli, "collect_connectivity", collect)
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: False)

    result = runner.invoke(cli.app, ["can I reach kratos on port 80", "--json"])

    payload = json.loads(result.stdout)
    assert result.exit_code == 0
    assert captured == {
        "probe_target": "100.90.122.48",
        "configuration_target": "100.90.122.48",
    }
    assert payload["requested_target"] == "kratos"
    assert payload["resolved_target"] == "100.90.122.48"


def test_unresolved_device_name_skips_probes_api_and_providers(monkeypatch) -> None:
    def fail_if_called(*args, **kwargs):
        raise AssertionError("target-specific work must not run")

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(cli, "collect_connectivity", fail_if_called)
    monkeypatch.setattr(cli, "create_api_client", fail_if_called)
    monkeypatch.setattr(cli, "nebius_api_key_configured", fail_if_called)
    monkeypatch.setattr(cli, "run_configuration_agent", fail_if_called)

    result = runner.invoke(cli.app, ["can I reach kratos on port 80", "--json"])

    payload = json.loads(result.stdout)
    assert result.exit_code == 1
    assert payload["requested_target"] == "kratos"
    assert payload["resolved_target"] is None
    assert payload["resolution_reason"] == "device_name_not_found"


def test_ambiguous_device_name_skips_probes_api_and_providers(monkeypatch) -> None:
    ambiguous = TailscalePreflight(
        TailscaleState.READY,
        "connected",
        status_devices=(
            _StatusDevice("kratos", None, ("100.90.122.48",)),
            _StatusDevice("Kratos", None, ("100.90.122.49",)),
        ),
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("target-specific work must not run")

    monkeypatch.setattr(cli, "check_tailscale_connection", lambda **kwargs: ambiguous)
    monkeypatch.setattr(cli, "collect_connectivity", fail_if_called)
    monkeypatch.setattr(cli, "create_api_client", fail_if_called)
    monkeypatch.setattr(cli, "nebius_api_key_configured", fail_if_called)
    monkeypatch.setattr(cli, "run_configuration_agent", fail_if_called)

    result = runner.invoke(cli.app, ["can I reach kratos", "--json"])

    payload = json.loads(result.stdout)
    assert result.exit_code == 1
    assert payload["resolved_target"] is None
    assert payload["resolution_reason"] == "device_name_ambiguous"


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


def test_debug_json_is_opt_in_and_omits_sensitive_provider_values(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )

    class Investigator:
        def __init__(self, *args):
            pass

        @staticmethod
        def initial_evidence():
            return ConfigurationAssessment()

    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: False)
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: unreachable_evaluation()
    )

    result = runner.invoke(
        cli.app, ["can I access 100.64.0.10 on port 443", "--json", "--debug"]
    )

    payload = json.loads(result.stdout)
    assert result.exit_code == 1
    assert "debug_trace" in payload
    trace_json = json.dumps(payload["debug_trace"])
    assert "secret-value" not in trace_json
    assert "tag:production" not in trace_json
    assert '"src"' not in trace_json


def test_debug_human_trace_is_written_to_stderr(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(cli, "create_api_client", lambda *args, **kwargs: (None, None))

    result = runner.invoke(cli.app, ["can I access 100.64.0.10", "--debug"])

    assert result.exit_code == 0
    assert "The user asked to connect to device" in result.stdout
    assert "You asked whether you could reach" not in result.stdout
    assert "Debug trace:" in result.stderr


def test_debug_does_not_bypass_required_api_evidence(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(cli, "create_api_client", lambda *args, **kwargs: (None, None))
    monkeypatch.setattr(
        cli,
        "run_configuration_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("Nebius must not run")
        ),
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10", "--debug"])

    assert result.exit_code == 0


def test_configured_nebius_runs_without_an_opt_in_flag(monkeypatch) -> None:
    assessment = ConfigurationAssessment()
    captured: dict[str, object] = {}

    class Investigator:
        def __init__(self, *args):
            pass

        @staticmethod
        def initial_evidence():
            return assessment

    def run_agent(investigator, subject, **kwargs):
        captured["investigator"] = investigator
        captured["subject"] = subject
        captured.update(kwargs)
        return subject

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: True)
    monkeypatch.setattr(cli, "run_configuration_agent", run_agent)

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443"])

    assert result.exit_code == 0
    assert captured["subject"] is assessment


def test_interrupted_agent_exits_without_rendering_a_final_result(monkeypatch) -> None:
    assessment = ConfigurationAssessment()

    class Investigator:
        def __init__(self, *args):
            pass

        @staticmethod
        def initial_evidence():
            return assessment

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: True)
    monkeypatch.setattr(
        cli,
        "run_configuration_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(KeyboardInterrupt),
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443"])

    assert result.exit_code == 130
    assert "Connectivity result" not in result.stdout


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
        "create_api_client",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("API must not run")
        ),
    )
    monkeypatch.setattr(
        cli,
        "run_configuration_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("AI must not run")
        ),
    )

    result = runner.invoke(
        cli.app,
        ["can I access 100.64.0.10 on port 443"],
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


def test_api_warning_is_rendered_without_constructing_an_agent(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli,
        "create_api_client",
        lambda *args, **kwargs: (
            None,
            ApiWarning(
                "api_key_missing", "Set TAILSCALE_API_KEY to enable API evaluation."
            ),
        ),
    )
    monkeypatch.setattr(
        cli,
        "run_configuration_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("agent must not run without API evidence")
        ),
    )

    result = runner.invoke(
        cli.app,
        ["can I access 100.64.0.10", "--json"],
    )

    assert result.exit_code == 0
    assert '"configuration_assessment"' in result.stdout
    assert '"api_key_missing"' in result.stdout


def test_ai_without_available_api_does_not_construct_an_agent(monkeypatch) -> None:
    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli,
        "create_api_client",
        lambda *args, **kwargs: (
            None,
            ApiWarning(
                "api_key_missing", "Set TAILSCALE_API_KEY to enable API evaluation."
            ),
        ),
    )
    monkeypatch.setattr(
        cli,
        "run_configuration_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("agent must require available API evidence")
        ),
    )

    result = runner.invoke(cli.app, ["can I access 100.64.0.10"])

    assert result.exit_code == 0
    assert "Optional tailnet configuration was not reviewed" in result.stdout


def test_failed_acl_evidence_waits_for_agent_selected_documentation(
    monkeypatch,
) -> None:
    assessment = ConfigurationAssessment(
        evidence=[
            ApiEvidence("source_device", ("device_resolved",)),
            ApiEvidence("target_device", ("device_resolved",)),
            ApiEvidence("acl_policy", ("policy_document_available",)),
        ]
    )

    class Investigator:
        def __init__(self, *args):
            pass

        def initial_evidence(self):
            return assessment

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: unreachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: False)

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443", "--json"])

    assert result.exit_code == 1
    assert '"remediation": null' in result.stdout


def test_established_connectivity_skips_tavily(monkeypatch) -> None:
    class Investigator:
        def __init__(self, *args):
            pass

        def initial_evidence(self):
            return ConfigurationAssessment(
                evidence=[
                    ApiEvidence("source_device", ("device_resolved",)),
                    ApiEvidence("target_device", ("device_resolved",)),
                    ApiEvidence("acl_policy", ("policy_document_available",)),
                ]
            )

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: reachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: False)

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443"])

    assert result.exit_code == 0


def test_json_renders_local_policy_fragment_without_changing_exit_status(
    monkeypatch,
) -> None:
    assessment = ConfigurationAssessment(
        policy_analysis=PolicyAnalysis(
            "missing_allow",
            ("no_supported_policy_allow_matches_requested_flow",),
            "high",
            ("Review required.",),
            {
                "src": ["person@example.test"],
                "dst": ["tag:ssh-server"],
                "ip": ["tcp:22"],
            },
        )
    )

    class Investigator:
        def __init__(self, *args):
            pass

        def initial_evidence(self):
            return assessment

    monkeypatch.setattr(
        cli, "check_tailscale_connection", lambda **kwargs: ready_preflight()
    )
    monkeypatch.setattr(
        cli, "collect_connectivity", lambda request: unreachable_evaluation()
    )
    monkeypatch.setattr(
        cli, "create_api_client", lambda *args, **kwargs: (object(), None)
    )
    monkeypatch.setattr(cli, "ConfigurationInvestigator", Investigator)
    monkeypatch.setattr(cli, "nebius_api_key_configured", lambda: False)

    result = runner.invoke(cli.app, ["can I access 100.64.0.10 on port 443", "--json"])

    assert result.exit_code == 1
    assert '"policy_analysis"' in result.stdout
    assert '"proposed_fragment"' in result.stdout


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
