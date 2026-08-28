"""Tests for lazy, sanitized Nebius evaluation."""

import sys
from types import SimpleNamespace

from httpx import Request, Response
from openai import AuthenticationError

from tailscale_troubleshooter.connectivity import ProbeResult, ProbeStatus
from tailscale_troubleshooter.services import (
    DEFAULT_NEBIUS_MODEL,
    DEFAULT_NEBIUS_TIMEOUT,
    NEBIUS_API_BASE_URL,
    evaluate_evidence,
)


def probe_results() -> list[ProbeResult]:
    return [
        ProbeResult("tailscale_ping", ProbeStatus.REACHABLE, "success"),
        ProbeResult("tcp", ProbeStatus.UNREACHABLE, "socket_failed"),
    ]


def test_evaluation_requires_credentials_without_importing_provider(
    monkeypatch,
) -> None:
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)
    sys.modules.pop("langchain_nebius", None)

    result = evaluate_evidence(probe_results())

    assert result.summary is None
    assert "NEBIUS_API_KEY" in result.warning
    assert "langchain_nebius" not in sys.modules
    assert "langchain_tavily" not in sys.modules


def test_evaluation_sends_only_sanitized_probe_evidence(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FakeModel:
        def invoke(self, messages):
            captured["messages"] = messages
            return SimpleNamespace(content="The TCP probe was not reachable.")

    def factory(**kwargs):
        captured["kwargs"] = kwargs
        return FakeModel()

    result = evaluate_evidence(probe_results(), model_factory=factory)

    assert result.summary == "The TCP probe was not reachable."
    assert result.warning is None
    assert captured["kwargs"] == {
        "model": DEFAULT_NEBIUS_MODEL,
        "temperature": 0,
        "timeout": DEFAULT_NEBIUS_TIMEOUT,
        "max_retries": 0,
        "base_url": NEBIUS_API_BASE_URL,
    }
    prompt = captured["messages"][1]["content"]
    assert "tailscale_ping" in prompt
    assert "100.64" not in prompt
    assert "test-key" not in prompt


def test_provider_failure_preserves_a_warning(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    def factory(**kwargs):
        raise RuntimeError("provider unavailable")

    result = evaluate_evidence(probe_results(), model_factory=factory)

    assert result.summary is None
    assert result.warning == "Nebius evaluation was unavailable."


def test_authentication_failure_identifies_the_api_key(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    class FakeModel:
        def invoke(self, messages):
            raise AuthenticationError(
                "rejected",
                response=Response(401, request=Request("POST", "https://example.test")),
                body=None,
            )

    result = evaluate_evidence(
        probe_results(), model_factory=lambda **kwargs: FakeModel()
    )

    assert result.summary is None
    assert (
        result.warning
        == "Nebius rejected NEBIUS_API_KEY. Verify the Token Factory API key."
    )


def test_evaluation_applies_model_and_timeout_overrides(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    captured: dict[str, object] = {}

    class FakeModel:
        def invoke(self, messages):
            return SimpleNamespace(content="Summary")

    def factory(**kwargs):
        captured["kwargs"] = kwargs
        return FakeModel()

    result = evaluate_evidence(
        probe_results(),
        model="custom/model",
        timeout=4,
        model_factory=factory,
    )

    assert result.summary == "Summary"
    assert captured["kwargs"] == {
        "model": "custom/model",
        "temperature": 0,
        "timeout": 4,
        "max_retries": 0,
        "base_url": NEBIUS_API_BASE_URL,
    }


def test_timeout_returns_a_distinct_warning_without_retrying(monkeypatch) -> None:
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")

    def factory(**kwargs):
        raise TimeoutError

    result = evaluate_evidence(probe_results(), model_factory=factory)

    assert result.summary is None
    assert result.warning == "Nebius evaluation timed out."
