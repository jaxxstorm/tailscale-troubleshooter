"""Tests for bounded official Tailscale documentation retrieval."""

import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from tailscale_troubleshooter import tavily
from tailscale_troubleshooter.configuration import ApiEvidence, ConfigurationAssessment
from tailscale_troubleshooter.debug import ProviderCache, TraceCollector
from tailscale_troubleshooter.policy import PolicyAnalysis
from tailscale_troubleshooter.provider_context import ProviderDiagnosticContext
from tailscale_troubleshooter.tavily import (
    ACL_DOCUMENTATION_QUERY,
    DOCUMENTATION_QUERIES,
    TavilyDocumentationClient,
    TavilyError,
    retrieve_acl_remediation,
    retrieve_official_guidance,
)

FIXTURES = Path(__file__).parent / "fixtures" / "diagnostics"


def acl_assessment() -> ConfigurationAssessment:
    return ConfigurationAssessment(
        evidence=[
            ApiEvidence("source_device", ("device_resolved",)),
            ApiEvidence("target_device", ("device_resolved",)),
            ApiEvidence("acl_policy", ("policy_document_available", "acls_count=1")),
        ]
    )


def fixture_requester(captured):
    payload = json.loads((FIXTURES / "tavily-acl-results.json").read_text())

    def request(url, headers, query, timeout):
        captured.update(url=url, headers=headers, query=query, timeout=timeout)
        return payload

    return request


def test_client_uses_fixed_official_documentation_query() -> None:
    captured: dict[str, object] = {}
    client = TavilyDocumentationClient(
        "test-key", 5, 2, requester=fixture_requester(captured)
    )

    sources = client.search_acl_documentation()

    assert captured["query"]["query"] == ACL_DOCUMENTATION_QUERY
    assert captured["query"]["include_domains"] == [
        "tailscale.com",
        "www.tailscale.com",
    ]
    assert "100.64" not in json.dumps(captured)
    assert len(sources) == 1
    assert sources[0].url == "https://tailscale.com/kb/1018/acls"


def test_fixed_topic_guidance_rejects_free_form_search(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)
    captured: dict[str, object] = {}
    client = TavilyDocumentationClient(
        "test-key", 5, 2, requester=fixture_requester(captured)
    )

    client.search_documentation("host_firewall")
    _, warning = retrieve_official_guidance(
        "user supplied raw query", timeout=5, max_results=2
    )

    assert captured["query"]["query"] == DOCUMENTATION_QUERIES["host_firewall"]
    assert warning.category == "guidance_topic_rejected"


def test_fixed_topic_guidance_includes_redacted_diagnostic_context(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)
    captured: dict[str, object] = {}
    context = ProviderDiagnosticContext(
        '{"tailnet_policy":{"grants":[{"ip":["tcp:80"]}]}}',
        "opaque-digest",
        {"available": True, "bytes": 1, "redactions": 0, "sections": []},
    )

    retrieve_official_guidance(
        "acl_grants",
        timeout=5,
        max_results=2,
        requester=fixture_requester(captured),
        diagnostic_context=context,
    )

    assert "Diagnostic context" in captured["query"]["query"]
    assert '"grants"' in captured["query"]["query"]


def test_remediation_is_cited_and_does_not_claim_a_denial(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)

    remediation = retrieve_acl_remediation(
        acl_assessment(), timeout=5, max_results=3, requester=fixture_requester({})
    )

    assert remediation.sources
    assert "does not prove" in remediation.unresolved_checks[0]
    assert "Review an ACL or grant" in remediation.candidate_guidance[0]


def test_remediation_reinforces_a_missing_policy_allow(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)
    assessment = acl_assessment()
    assessment.policy_analysis = PolicyAnalysis(
        "missing_allow",
        ("no_supported_policy_allow_matches_requested_flow",),
        "high",
        ("Review required.",),
        {"src": ["person@example.test"]},
    )

    remediation = retrieve_acl_remediation(
        assessment, timeout=5, max_results=3, requester=fixture_requester({})
    )

    assert remediation.confidence == "high"
    assert "proposed local policy addition" in remediation.candidate_guidance[0]


def test_remediation_reports_missing_key_without_request(monkeypatch) -> None:
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)

    remediation = retrieve_acl_remediation(
        acl_assessment(),
        timeout=5,
        max_results=3,
        requester=lambda *args: pytest.fail("request must not run"),
    )

    assert remediation.warnings[0].category == "tavily_key_missing"


def test_client_rejects_malformed_and_limits_results() -> None:
    malformed = TavilyDocumentationClient(
        "test-key", 5, 3, requester=lambda *args: {"results": "invalid"}
    )
    with pytest.raises(TavilyError, match="tavily_response_invalid"):
        malformed.search_acl_documentation()

    sources = TavilyDocumentationClient(
        "test-key",
        5,
        1,
        requester=lambda *args: {
            "results": [
                {
                    "title": "ACLs",
                    "url": "https://tailscale.com/kb/1018/acls",
                    "content": "first",
                },
                {
                    "title": "Grants",
                    "url": "https://tailscale.com/kb/1327/grants",
                    "content": "second",
                },
            ]
        },
    ).search_acl_documentation()

    assert len(sources) == 1


@pytest.mark.parametrize(
    ("status", "category"),
    [(401, "tavily_authorization_failed"), (429, "tavily_rate_limited")],
)
def test_default_requester_sanitizes_http_errors(monkeypatch, status, category) -> None:
    def fail(*args, **kwargs):
        raise HTTPError("https://api.tavily.com", status, "hidden", {}, None)

    monkeypatch.setattr(tavily, "urlopen", fail)
    client = TavilyDocumentationClient("test-key", 5, 3)

    with pytest.raises(TavilyError, match=category):
        client.search_acl_documentation()


@pytest.mark.parametrize(
    "category",
    ["tavily_authorization_failed", "tavily_timeout", "tavily_response_invalid"],
)
def test_remediation_preserves_sanitized_provider_failures(
    monkeypatch, category
) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)

    def fail(*args):
        raise TavilyError(category)

    trace = TraceCollector()
    remediation = retrieve_acl_remediation(
        acl_assessment(), timeout=5, max_results=3, requester=fail, trace=trace
    )

    assert remediation.warnings[0].category == category
    assert any(
        event["outcome"] == "failed" and event["detail"] == {"category": category}
        for event in trace.public_events()
    )


def test_non_acl_evidence_does_not_load_tavily(monkeypatch) -> None:
    monkeypatch.setattr(
        "tailscale_troubleshooter.tavily.create_tavily_client",
        lambda **kwargs: pytest.fail("client must not be created"),
    )

    assert (
        retrieve_acl_remediation(ConfigurationAssessment(), timeout=5, max_results=3)
        is None
    )


def test_unresolved_target_skips_acl_documentation_retrieval(monkeypatch) -> None:
    monkeypatch.setattr(
        "tailscale_troubleshooter.tavily.create_tavily_client",
        lambda **kwargs: pytest.fail("client must not be created"),
    )
    assessment = ConfigurationAssessment(
        evidence=[
            ApiEvidence("source_device", ("device_resolved",)),
            ApiEvidence("target_device", ("device_not_resolved",)),
            ApiEvidence("acl_policy", ("policy_document_available",)),
        ]
    )

    assert retrieve_acl_remediation(assessment, timeout=5, max_results=3) is None


def test_remediation_reuses_only_validated_cached_sources(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr("tailscale_troubleshooter.tavily.load_dotenv", lambda: None)
    calls = 0

    def request(*args):
        nonlocal calls
        calls += 1
        return json.loads((FIXTURES / "tavily-acl-results.json").read_text())

    cache = ProviderCache(tmp_path)
    first_trace = TraceCollector()
    first = retrieve_acl_remediation(
        acl_assessment(),
        timeout=5,
        max_results=3,
        requester=request,
        trace=first_trace,
        cache=cache,
    )
    second_trace = TraceCollector()
    second = retrieve_acl_remediation(
        acl_assessment(),
        timeout=5,
        max_results=3,
        requester=lambda *args: pytest.fail("cached request must not run"),
        trace=second_trace,
        cache=cache,
    )

    assert calls == 1
    assert first.sources == second.sources
    assert any(
        event["stage"] == "tavily" and event["elapsed_ms"] is not None
        for event in first_trace.public_events()
    )
    assert any(event["cache_state"] == "hit" for event in second_trace.public_events())
