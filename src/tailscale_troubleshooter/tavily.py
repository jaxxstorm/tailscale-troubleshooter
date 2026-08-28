"""Bounded retrieval of fixed-topic official Tailscale documentation."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from typing import Any, Literal
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from tailscale_troubleshooter.configuration import (
    AclRemediation,
    ConfigurationAssessment,
    SourceCitation,
    TavilyWarning,
)
from tailscale_troubleshooter.debug import (
    ProviderCache,
    TraceCollector,
    sanitize_response,
)
from tailscale_troubleshooter.provider_context import ProviderDiagnosticContext

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
DEFAULT_TAVILY_TIMEOUT = 10.0
DEFAULT_TAVILY_MAX_RESULTS = 3
MAX_TAVILY_LIMIT = 10
MAX_EXCERPT_LENGTH = 500
OFFICIAL_TAILSCALE_HOSTS = {"tailscale.com", "www.tailscale.com"}
ACL_DOCUMENTATION_QUERY = "Tailscale ACL grants configuration documentation"
DocumentationTopic = Literal[
    "peer_authorization", "acl_grants", "routing", "host_firewall"
]
DOCUMENTATION_QUERIES: dict[DocumentationTopic, str] = {
    "peer_authorization": "Tailscale node key authorization documentation",
    "acl_grants": ACL_DOCUMENTATION_QUERY,
    "routing": "Tailscale subnet route connectivity troubleshooting documentation",
    "host_firewall": "Tailscale host firewall service connectivity documentation",
}

Requester = Callable[[str, dict[str, str], dict[str, Any], float], Any]


class TavilyError(RuntimeError):
    """A sanitized Tavily failure category."""

    def __init__(self, category: str) -> None:
        super().__init__(category)
        self.category = category


class TavilyDocumentationClient:
    """A narrow client that can only retrieve official ACL documentation."""

    def __init__(
        self,
        api_key: str,
        timeout: float,
        max_results: int,
        requester: Requester | None = None,
    ) -> None:
        if not 0 < timeout <= 30:
            raise TavilyError("tavily_timeout_invalid")
        if not 1 <= max_results <= MAX_TAVILY_LIMIT:
            raise TavilyError("tavily_result_limit_invalid")
        self._api_key = api_key
        self._timeout = timeout
        self._max_results = max_results
        self._requester = requester or _default_requester

    def search_acl_documentation(self) -> list[SourceCitation]:
        return self.search_documentation("acl_grants")

    def search_documentation(
        self, topic: DocumentationTopic, diagnostic_context: str | None = None
    ) -> list[SourceCitation]:
        payload = {
            "query": _contextual_query(
                DOCUMENTATION_QUERIES[topic], diagnostic_context
            ),
            "include_domains": sorted(OFFICIAL_TAILSCALE_HOSTS),
            "max_results": self._max_results,
            "search_depth": "basic",
            "include_answer": False,
            "include_raw_content": False,
        }
        response = self._requester(
            TAVILY_SEARCH_URL,
            {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            payload,
            self._timeout,
        )
        if not isinstance(response, dict) or not isinstance(
            response.get("results"), list
        ):
            raise TavilyError("tavily_response_invalid")
        return [
            source
            for result in response["results"][: self._max_results]
            if (source := _sanitize_source(result)) is not None
        ]


def retrieve_official_guidance(
    topic: object,
    *,
    timeout: float,
    max_results: int,
    requester: Requester | None = None,
    diagnostic_context: ProviderDiagnosticContext | None = None,
) -> tuple[list[SourceCitation], TavilyWarning | None]:
    """Retrieve one fixed documentation topic without accepting a free-form query."""
    if topic not in DOCUMENTATION_QUERIES:
        return [], TavilyWarning(
            "guidance_topic_rejected",
            "The requested documentation topic is unsupported.",
        )
    client, warning = create_tavily_client(
        timeout=timeout, max_results=max_results, requester=requester
    )
    if warning:
        return [], warning
    assert client is not None
    try:
        return (
            client.search_documentation(
                topic,
                diagnostic_context.serialized if diagnostic_context else None,
            ),
            None,
        )
    except TavilyError as exc:
        return [], TavilyWarning(
            exc.category, "Official documentation retrieval was unavailable."
        )
    except TimeoutError:
        return [], TavilyWarning(
            "tavily_timeout", "Official documentation retrieval timed out."
        )
    except Exception:  # noqa: BLE001 - provider failures have no common base
        return [], TavilyWarning(
            "tavily_request_failed", "Official documentation retrieval was unavailable."
        )


def retrieve_acl_remediation(
    assessment: ConfigurationAssessment,
    *,
    timeout: float,
    max_results: int,
    requester: Requester | None = None,
    trace: TraceCollector | None = None,
    cache: ProviderCache | None = None,
    on_progress: Callable[[str], None] | None = None,
) -> AclRemediation | None:
    """Retrieve cited guidance only for failed requests with ACL evidence."""
    if not _has_acl_policy_evidence(assessment):
        if trace:
            trace.record("tavily", "skipped", detail={"reason": "ineligible"})
        return None
    remediation = _remediation_for_policy_analysis(assessment)
    if on_progress:
        on_progress("Searching official Tailscale ACL guidance.")
    if trace:
        trace.record("tavily", "eligible")
    cache_key = ProviderCache.key(
        "tavily",
        {"query": ACL_DOCUMENTATION_QUERY, "max_results": max_results},
    )
    if cache:
        cache_state, cached = cache.get("tavily", cache_key)
        if trace:
            trace.record(
                "tavily.cache",
                cache_state,
                cache_state=cache_state,
                detail={"key_prefix": cache_key[:12]},
            )
        if cache_state == "hit" and cached:
            sources = _cached_sources(cached, max_results)
            if sources:
                remediation.sources = sources
                if trace:
                    trace.record(
                        "tavily",
                        "completed",
                        elapsed_ms=0,
                        cache_state="hit",
                        detail=_source_debug_detail(sources),
                    )
                return remediation
            cache.discard("tavily", cache_key)
            if trace:
                trace.record("tavily.cache", "invalid", cache_state="invalid")
    elif trace:
        trace.record("tavily.cache", "bypassed", cache_state="bypassed")
    if trace:
        trace.record("tavily", "key_lookup")
    client, warning = create_tavily_client(
        timeout=timeout, max_results=max_results, requester=requester
    )
    if warning:
        if trace:
            trace.record(
                "tavily",
                "skipped",
                detail={"reason": "unconfigured", "category": warning.category},
            )
        remediation.warnings.append(warning)
        return remediation
    assert client is not None
    if trace:
        trace.record("tavily.invoke", "started")
    started = time.monotonic()
    try:
        remediation.sources = client.search_acl_documentation()
    except TavilyError as exc:
        remediation.warnings.append(
            TavilyWarning(
                exc.category, "Tavily documentation retrieval was unavailable."
            )
        )
        if trace:
            trace.record(
                "tavily",
                "failed",
                elapsed_ms=_elapsed_ms(started),
                detail={"category": exc.category},
            )
        return remediation
    except TimeoutError:
        remediation.warnings.append(
            TavilyWarning("tavily_timeout", "Tavily documentation retrieval timed out.")
        )
        if trace:
            trace.record(
                "tavily",
                "failed",
                elapsed_ms=_elapsed_ms(started),
                detail={"category": "tavily_timeout"},
            )
        return remediation
    except Exception:  # noqa: BLE001 - injected/provider failures have no common base
        remediation.warnings.append(
            TavilyWarning(
                "tavily_request_failed",
                "Tavily documentation retrieval was unavailable.",
            )
        )
        if trace:
            trace.record(
                "tavily",
                "failed",
                elapsed_ms=_elapsed_ms(started),
                detail={"category": "tavily_request_failed"},
            )
        return remediation
    if trace:
        trace.record(
            "tavily",
            "completed",
            elapsed_ms=_elapsed_ms(started),
            detail=_source_debug_detail(remediation.sources),
        )
    if cache and remediation.sources:
        state = cache.set(
            "tavily",
            cache_key,
            {
                "sources": [
                    {
                        "title": sanitize_response(source.title),
                        "url": sanitize_response(source.url),
                        "excerpt": sanitize_response(source.excerpt),
                    }
                    for source in remediation.sources
                ]
            },
        )
        if trace:
            trace.record(
                "tavily.cache",
                state,
                cache_state=state,
                detail={"key_prefix": cache_key[:12]},
            )
    if not remediation.sources:
        remediation.warnings.append(
            TavilyWarning(
                "tavily_no_valid_sources",
                "No validated official Tailscale documentation sources were returned.",
            )
        )
    return remediation


def _cached_sources(value: dict[str, Any], max_results: int) -> list[SourceCitation]:
    sources = value.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= max_results:
        return []
    sanitized = [
        source
        for item in sources
        if isinstance(item, dict)
        and (source := _sanitize_source({**item, "content": item.get("excerpt")}))
        is not None
    ]
    return sanitized if len(sanitized) == len(sources) else []


def _elapsed_ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def _contextual_query(topic: str, diagnostic_context: str | None) -> str:
    if not diagnostic_context:
        return topic
    return f"{topic}\n\nDiagnostic context:\n{diagnostic_context}"


def _source_debug_detail(sources: list[SourceCitation]) -> dict[str, Any]:
    return {
        "source_count": len(sources),
        "sources": [
            {
                "title": source.title,
                "url": source.url,
                "excerpt": source.excerpt,
            }
            for source in sources
        ],
    }


def _remediation_for_policy_analysis(
    assessment: ConfigurationAssessment,
) -> AclRemediation:
    if (
        assessment.policy_analysis
        and assessment.policy_analysis.outcome == "missing_allow"
    ):
        return AclRemediation(
            observations=(
                "Local policy analysis found no matching supported ACL allow or direct grant.",
            ),
            candidate_guidance=(
                "Review the proposed local policy addition above with a tailnet policy administrator.",
            ),
            confidence="high",
            unresolved_checks=(
                "This command does not apply or validate the proposed policy addition.",
            ),
        )
    return AclRemediation(
        observations=("ACL policy evidence is available for review.",),
        candidate_guidance=(
            (
                "Review an ACL or grant that permits the requested source-to-target "
                "direction and requested protocol or port."
            ),
        ),
        unresolved_checks=(
            "The collected evidence does not prove that an ACL or grant denied access.",
        ),
    )


def create_tavily_client(
    *,
    timeout: float,
    max_results: int,
    requester: Requester | None = None,
) -> tuple[TavilyDocumentationClient | None, TavilyWarning | None]:
    """Load Tavily credentials only after caller has qualifying evidence."""
    load_dotenv()
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return None, TavilyWarning(
            "tavily_key_missing",
            "Set TAVILY_API_KEY to enable ACL documentation guidance.",
        )
    try:
        return TavilyDocumentationClient(api_key, timeout, max_results, requester), None
    except TavilyError as exc:
        return None, TavilyWarning(exc.category, "Tavily configuration is invalid.")


def remediation_context(remediation: AclRemediation | None) -> dict[str, Any] | None:
    """Return only validated public source context for Nebius."""
    if not remediation:
        return None
    return {
        "sources": [
            {"title": source.title, "url": source.url, "excerpt": source.excerpt}
            for source in remediation.sources
        ],
        "observations": list(remediation.observations),
        "warnings": [warning.category for warning in remediation.warnings],
    }


def _has_acl_policy_evidence(assessment: ConfigurationAssessment) -> bool:
    if (
        assessment.policy_analysis
        and assessment.policy_analysis.outcome == "matching_allow"
    ):
        return False
    required_evidence = {
        "source_device": "device_resolved",
        "target_device": "device_resolved",
        "acl_policy": "policy_document_available",
    }
    return all(
        any(
            evidence.source == source and finding in evidence.findings
            for evidence in assessment.evidence
        )
        for source, finding in required_evidence.items()
    )


def _sanitize_source(result: Any) -> SourceCitation | None:
    if not isinstance(result, dict):
        return None
    title = result.get("title")
    url = _canonical_official_url(result.get("url"))
    content = result.get("content")
    if not isinstance(title, str) or not title.strip() or not url:
        return None
    excerpt = content.strip()[:MAX_EXCERPT_LENGTH] if isinstance(content, str) else ""
    return SourceCitation(title.strip()[:200], url, excerpt)


def _canonical_official_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urlsplit(value)
    if parsed.scheme != "https" or parsed.hostname not in OFFICIAL_TAILSCALE_HOSTS:
        return None
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def _default_requester(
    url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float
) -> Any:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise TavilyError("tavily_authorization_failed") from None
        if exc.code == 429:
            raise TavilyError("tavily_rate_limited") from None
        raise TavilyError("tavily_request_failed") from None
    except TimeoutError:
        raise TavilyError("tavily_timeout") from None
    except (URLError, ValueError, OSError):
        raise TavilyError("tavily_request_failed") from None
