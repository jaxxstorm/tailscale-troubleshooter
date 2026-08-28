"""Tests for scoped, read-only configuration evaluation."""

import json
from pathlib import Path
from urllib.error import HTTPError

import pytest
from httpx import Request, Response
from openai import AuthenticationError

from tailscale_troubleshooter import configuration, services
from tailscale_troubleshooter.configuration import (
    AclRemediation,
    ConfigurationAssessment,
    ConfigurationInvestigator,
    SourceCitation,
    TailscaleApiClient,
    TailscaleApiError,
    create_api_client,
    render_configuration_human,
)
from tailscale_troubleshooter.connectivity import (
    ConnectivityRequest,
    ProbeResult,
    ProbeStatus,
    TailscalePreflight,
    TailscaleState,
)
from tailscale_troubleshooter.debug import ProviderCache, TraceCollector
from tailscale_troubleshooter.policy import PolicyAnalysis
from tailscale_troubleshooter.provider_context import build_provider_context
from tailscale_troubleshooter.services import run_configuration_agent
from tailscale_troubleshooter.streaming import AssessmentReporter


def ready_preflight() -> TailscalePreflight:
    return TailscalePreflight(
        TailscaleState.READY,
        "connected",
        backend_state="Running",
        tailnet="example-tailnet",
        source_device_id="source-id",
        source_addresses=("100.64.0.1",),
    )


def requester_from_fixtures(url: str, headers: dict[str, str], timeout: float):
    if url.endswith("/devices"):
        return json.loads((FIXTURES / "tailscale-api-devices.json").read_text())
    if url.endswith("/acl"):
        return json.loads((FIXTURES / "tailscale-api-acl.json").read_text())
    raise AssertionError(f"unexpected URL: {url}")


FIXTURES = Path(__file__).parent / "fixtures" / "diagnostics"


def investigator(max_calls: int = 6) -> ConfigurationInvestigator:
    client = TailscaleApiClient(
        "example-tailnet", "test-key", 5, requester=requester_from_fixtures
    )
    return ConfigurationInvestigator(
        client, ready_preflight(), ConnectivityRequest("100.64.0.10", 443, 5), max_calls
    )


def test_initial_evidence_is_scoped_and_redacted() -> None:
    assessment = investigator().initial_evidence()

    rendered = json.dumps(assessment.public_dict())
    assert {item.source for item in assessment.evidence} == {
        "source_device",
        "target_device",
        "acl_policy",
    }
    assert "100.64" not in rendered
    assert "source-device" not in rendered
    assert "test-key" not in rendered


def test_unresolved_target_generates_a_tailnet_candidate() -> None:
    subject = ConfigurationInvestigator(
        TailscaleApiClient(
            "example-tailnet", "test-key", 5, requester=requester_from_fixtures
        ),
        ready_preflight(),
        ConnectivityRequest("100.64.0.99", 443, 5),
        6,
    )

    assessment = subject.initial_evidence()

    assert assessment.conclusion.confidence == "medium"
    assert "not found in the active tailnet" in assessment.conclusion.observations[0]


def test_investigator_rejects_invalid_and_duplicate_tools() -> None:
    subject = investigator()

    _, invalid = subject.run_tool("arbitrary_request")
    _, duplicate = subject.run_tool("acl_policy")
    _, repeated = subject.run_tool("acl_policy")

    assert invalid.category == "tool_rejected"
    assert duplicate is None
    assert repeated.category == "tool_duplicate"


def test_investigator_enforces_api_call_limit() -> None:
    subject = investigator(max_calls=1)

    evidence, warning = subject.run_tool("source_device")
    _, limit_warning = subject.run_tool("target_device")

    assert evidence is not None
    assert warning is None
    assert limit_warning.category == "api_call_limit"


def test_client_rejects_unknown_api_resource() -> None:
    client = TailscaleApiClient(
        "example-tailnet", "test-key", 5, requester=requester_from_fixtures
    )

    with pytest.raises(TailscaleApiError, match="api_operation_rejected"):
        client._get("devices/source-id")


@pytest.mark.parametrize(
    ("status", "category"),
    [
        (401, "api_authorization_failed"),
        (403, "api_authorization_failed"),
        (429, "api_rate_limited"),
    ],
)
def test_default_transport_sanitizes_api_http_errors(
    monkeypatch, status: int, category: str
) -> None:
    def fail(*args, **kwargs):
        raise HTTPError("https://api.tailscale.com", status, "hidden", {}, None)

    monkeypatch.setattr(configuration, "urlopen", fail)
    client = TailscaleApiClient("example-tailnet", "test-key", 5)

    with pytest.raises(TailscaleApiError, match=category):
        client.list_devices()


def test_default_transport_requests_json_acl_policy(monkeypatch) -> None:
    captured: dict[str, str | None] = {}

    class Response:
        class Headers:
            @staticmethod
            def get_content_type() -> str:
                return "application/json"

        headers = Headers()

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        @staticmethod
        def read() -> bytes:
            return b'{"acls": []}'

    def open_request(request, **kwargs):
        captured["accept"] = request.get_header("Accept")
        return Response()

    monkeypatch.setattr(configuration, "urlopen", open_request)
    client = TailscaleApiClient("example-tailnet", "test-key", 5)

    policy = client.get_acl_policy()

    assert captured["accept"] == "application/json"
    assert configuration._sanitize_policy(policy).findings == (
        "policy_document_available",
        "acls_count=0",
    )


def test_client_rejects_malformed_device_response() -> None:
    client = TailscaleApiClient(
        "example-tailnet", "test-key", 5, requester=lambda *args: {"devices": "invalid"}
    )

    with pytest.raises(TailscaleApiError, match="api_response_invalid"):
        client.list_devices()


def test_create_client_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("TAILSCALE_API_KEY", raising=False)

    client, warning = create_api_client(ready_preflight(), timeout=5)

    assert client is None
    assert warning.category == "api_key_missing"


def test_agent_retains_tool_evidence_and_returns_conclusion(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    subject = investigator()
    assessment = subject.initial_evidence()
    messages_seen: list[list[object]] = []

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            messages_seen.append(messages)
            if len(messages_seen) == 1:
                return type(
                    "Response",
                    (),
                    {
                        "content": "",
                        "tool_calls": [{"id": "1", "name": "source_posture"}],
                    },
                )()
            return type(
                "Response",
                (),
                {
                    "content": json.dumps(
                        {
                            "observations": ["Posture evidence was collected."],
                            "candidate_causes": [],
                            "confidence": "medium",
                            "unresolved_checks": ["ACL semantics require review."],
                            "next_steps": ["Review the ACL policy."],
                        }
                    ),
                    "tool_calls": [],
                },
            )()

    trace = TraceCollector()
    result = run_configuration_agent(
        subject,
        assessment,
        max_turns=3,
        model_factory=lambda **kwargs: FakeModel(),
        trace=trace,
    )

    assert result.conclusion.confidence == "medium"
    assert any(item.source == "source_posture" for item in result.evidence)
    assert len(messages_seen) == 2
    assert any(
        message.get("role") == "tool"
        for message in messages_seen[1]
        if isinstance(message, dict)
    )
    assert any(
        event["stage"] == "nebius.tool"
        and event["detail"] == {"name": "source_posture", "result": "evidence"}
        for event in trace.public_events()
    )


def test_agent_receives_safe_local_probe_context(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FinalModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            captured["messages"] = messages
            return type(
                "Response",
                (),
                {
                    "content": json.dumps(
                        {
                            "observations": ["Peer key state was observed."],
                            "candidate_causes": ["Peer authorization needs review."],
                            "confidence": "high",
                            "unresolved_checks": [],
                            "next_steps": ["Refresh the peer key."],
                        }
                    ),
                    "tool_calls": [],
                },
            )()

    run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: FinalModel(),
        probes=[
            ProbeResult(
                "tailscale_ping", ProbeStatus.UNREACHABLE, "peer_node_key_expired"
            )
        ],
    )

    context = captured["messages"][1]["content"]
    assert "peer_node_key_expired" in context
    assert "100.64" not in context


def test_agent_retrieves_only_validated_official_guidance(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class GuidanceModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if not captured:
                captured["first"] = True
                return type(
                    "Response",
                    (),
                    {
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "1",
                                "name": "official_guidance",
                                "args": {"topic": "host_firewall"},
                            }
                        ],
                    },
                )()
            return type(
                "Response",
                (),
                {
                    "content": json.dumps(
                        {
                            "observations": ["Policy permits the requested flow."],
                            "candidate_causes": [
                                "A host firewall may block the service."
                            ],
                            "confidence": "medium",
                            "unresolved_checks": [],
                            "next_steps": ["Review the host firewall."],
                        }
                    ),
                    "tool_calls": [],
                },
            )()

    monkeypatch.setattr(
        services,
        "retrieve_official_guidance",
        lambda topic, **kwargs: (
            [SourceCitation("Firewall", "https://tailscale.com/kb/firewall", "")],
            None,
        ),
    )
    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: GuidanceModel(),
    )

    assert result.remediation.sources[0].title == "Firewall"
    assert any(item.source == "official_guidance" for item in result.evidence)


def test_agent_reuses_only_first_turn_valid_final_response(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    response = json.dumps(
        {
            "observations": ["Safe observation."],
            "candidate_causes": [],
            "confidence": "medium",
            "unresolved_checks": [],
            "next_steps": ["Review evidence."],
        }
    )
    cache = ProviderCache(tmp_path)
    calls = 0

    class FinalModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            nonlocal calls
            calls += 1
            return type("Response", (), {"content": response, "tool_calls": []})()

    first = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: FinalModel(),
        trace=TraceCollector(),
        cache=cache,
    )
    trace = TraceCollector()
    second = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: pytest.fail("cached model must not construct"),
        trace=trace,
        cache=cache,
    )

    assert calls == 1
    assert first.conclusion == second.conclusion
    assert any(event["cache_state"] == "hit" for event in trace.public_events())


def test_agent_cache_is_scoped_to_the_full_provider_context(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    response = json.dumps(
        {
            "observations": [],
            "candidate_causes": [],
            "confidence": "low",
            "unresolved_checks": [],
            "next_steps": [],
        }
    )
    calls = 0

    class FinalModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            nonlocal calls
            calls += 1
            return type("Response", (), {"content": response, "tool_calls": []})()

    def provider_context(port: int):
        return build_provider_context(
            ConnectivityRequest("100.64.0.10", port, 5),
            [],
            ConfigurationAssessment(),
            {"tailnet_policy": {"grants": [{"ip": [f"tcp:{port}"]}]}},
        )

    cache = ProviderCache(tmp_path)
    run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: FinalModel(),
        cache=cache,
        diagnostic_context=provider_context(80),
    )
    trace = TraceCollector()
    run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: FinalModel(),
        cache=cache,
        trace=trace,
        diagnostic_context=provider_context(443),
    )

    assert calls == 2
    assert not any(event["cache_state"] == "hit" for event in trace.public_events())


def test_agent_streams_sanitized_final_text_after_a_tool_turn(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    response = json.dumps(
        {
            "observations": ["Posture evidence was collected."],
            "candidate_causes": [],
            "confidence": "medium",
            "unresolved_checks": [],
            "next_steps": ["Review evidence."],
        }
    )
    streamed: list[str] = []
    milestones: list[str] = []

    class StreamingModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            return type(
                "Response",
                (),
                {"content": "", "tool_calls": [{"id": "1", "name": "source_posture"}]},
            )()

        def stream(self, messages):
            midpoint = len(response) // 2
            return iter(
                [
                    type("Chunk", (), {"content": response[:midpoint]})(),
                    type("Chunk", (), {"content": response[midpoint:]})(),
                ]
            )

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: StreamingModel(),
        reporter=AssessmentReporter(milestones.append, streamed.append),
    )

    assert result.conclusion.confidence == "medium"
    assert "".join(streamed) == response
    assert milestones == [
        "Evaluating configuration with Nebius.",
        "Collecting additional configuration evidence.",
    ]


def test_agent_falls_back_when_a_stream_is_empty(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    response = json.dumps(
        {
            "observations": ["Fallback conclusion."],
            "candidate_causes": [],
            "confidence": "medium",
            "unresolved_checks": [],
            "next_steps": [],
        }
    )
    calls = 0

    class EmptyStreamModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            nonlocal calls
            calls += 1
            if calls == 1:
                return type(
                    "Response",
                    (),
                    {
                        "content": "",
                        "tool_calls": [{"id": "1", "name": "source_posture"}],
                    },
                )()
            return type("Response", (), {"content": response, "tool_calls": []})()

        @staticmethod
        def stream(messages):
            return iter(())

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: EmptyStreamModel(),
        reporter=AssessmentReporter(),
    )

    assert calls == 2
    assert result.conclusion.confidence == "medium"


def test_agent_stops_when_streaming_is_interrupted(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class InterruptedModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            return type(
                "Response",
                (),
                {"content": "", "tool_calls": [{"id": "1", "name": "source_posture"}]},
            )()

        @staticmethod
        def stream(messages):
            raise KeyboardInterrupt
            yield None

    with pytest.raises(KeyboardInterrupt):
        run_configuration_agent(
            investigator(),
            ConfigurationAssessment(),
            model_factory=lambda **kwargs: InterruptedModel(),
            reporter=AssessmentReporter(),
        )


def test_streaming_timeout_preserves_collected_evidence(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class TimeoutStreamModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            return type(
                "Response",
                (),
                {"content": "", "tool_calls": [{"id": "1", "name": "source_posture"}]},
            )()

        @staticmethod
        def stream(messages):
            raise TimeoutError
            yield None

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: TimeoutStreamModel(),
        reporter=AssessmentReporter(),
    )

    assert any(item.source == "source_posture" for item in result.evidence)
    assert result.warnings[-1].category == "nebius_timeout"


def test_agent_limit_produces_inconclusive_conclusion(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class ToolOnlyModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            return type(
                "Response",
                (),
                {"content": "", "tool_calls": [{"id": "1", "name": "target_posture"}]},
            )()

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        max_turns=1,
        model_factory=lambda **kwargs: ToolOnlyModel(),
    )

    assert result.conclusion.confidence == "low"
    assert "limit reached" in result.conclusion.unresolved_checks[0]


def test_agent_rejects_an_invalid_tool_call(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class InvalidToolModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if any(
                isinstance(message, dict) and message.get("role") == "tool"
                for message in messages
            ):
                return type("Response", (), {"content": "{}", "tool_calls": []})()
            return type(
                "Response",
                (),
                {
                    "content": "",
                    "tool_calls": [{"id": "1", "name": "arbitrary_request"}],
                },
            )()

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        max_turns=2,
        model_factory=lambda **kwargs: InvalidToolModel(),
    )

    assert any(warning.category == "tool_rejected" for warning in result.warnings)


def test_agent_reports_nebius_authentication_failure(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class RejectingModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            raise AuthenticationError(
                "rejected",
                response=Response(401, request=Request("POST", "https://example.test")),
                body=None,
            )

    result = run_configuration_agent(
        investigator(),
        ConfigurationAssessment(),
        model_factory=lambda **kwargs: RejectingModel(),
    )

    assert result.warnings[-1].category == "nebius_authentication_failed"


def test_agent_receives_only_validated_tavily_source_context(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            captured["messages"] = messages
            return type("Response", (), {"content": "{}", "tool_calls": []})()

    assessment = ConfigurationAssessment(
        remediation=AclRemediation(
            sources=[
                SourceCitation(
                    "ACLs", "https://tailscale.com/kb/1018/acls", "Public excerpt"
                )
            ]
        )
    )
    run_configuration_agent(
        investigator(), assessment, model_factory=lambda **kwargs: FakeModel()
    )

    context = captured["messages"][1]["content"]
    assert "https://tailscale.com/kb/1018/acls" in context
    assert "100.64" not in context
    assert "test-key" not in context


def test_agent_receives_policy_outcome_without_fragment_or_selectors(
    monkeypatch,
) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            captured["messages"] = messages
            return type("Response", (), {"content": "{}", "tool_calls": []})()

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
    run_configuration_agent(
        investigator(), assessment, model_factory=lambda **kwargs: FakeModel()
    )

    context = captured["messages"][1]["content"]
    assert "missing_allow" in context
    assert "person@example.test" not in context
    assert "tag:ssh-server" not in context


def test_agent_receives_the_full_redacted_policy_context(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            captured["messages"] = messages
            return type("Response", (), {"content": "{}", "tool_calls": []})()

    assessment = ConfigurationAssessment()
    context = build_provider_context(
        ConnectivityRequest("100.64.0.10", 80, 5),
        [],
        assessment,
        {
            "tailnet_policy": {
                "grants": [{"src": ["tag:web"], "ip": ["tcp:80"]}],
                "nodeKey": "nodekey:private",
            }
        },
    )
    run_configuration_agent(
        investigator(),
        assessment,
        model_factory=lambda **kwargs: FakeModel(),
        diagnostic_context=context,
    )

    prompt = captured["messages"][1]["content"]
    assert '"grants"' in prompt
    assert "tag:web" in prompt
    assert "nodekey:private" not in prompt


def test_human_output_labels_a_direct_grant_as_review_required() -> None:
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

    rendered = render_configuration_human(assessment)

    assert "Proposed direct grant addition" in rendered
    assert "review required; not applied" in rendered
