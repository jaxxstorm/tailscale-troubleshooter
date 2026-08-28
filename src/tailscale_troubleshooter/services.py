"""Provider contracts and lazy Nebius evaluation helpers."""

import json
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from tailscale_troubleshooter.configuration import (
    AclRemediation,
    ApiEvidence,
    ApiWarning,
    ConfigurationAssessment,
    ConfigurationConclusion,
    ConfigurationInvestigator,
)
from tailscale_troubleshooter.connectivity import ProbeResult
from tailscale_troubleshooter.debug import (
    ProviderCache,
    TraceCollector,
    sanitize_response,
)
from tailscale_troubleshooter.policy import policy_context
from tailscale_troubleshooter.provider_context import ProviderDiagnosticContext
from tailscale_troubleshooter.streaming import AssessmentReporter
from tailscale_troubleshooter.tavily import (
    DEFAULT_TAVILY_MAX_RESULTS,
    DEFAULT_TAVILY_TIMEOUT,
    remediation_context,
    retrieve_official_guidance,
)

RetrievalScope = Literal["official_tailscale_docs", "tailscale_github"]


@dataclass(frozen=True, slots=True)
class RetrievedSource:
    """A source returned by a future retrieval adapter."""

    title: str
    url: str
    content: str


class TavilyRetriever(Protocol):
    """Retrieve future Tailscale documentation or GitHub sources."""

    def search(self, query: str, *, scope: RetrievalScope) -> Sequence[RetrievedSource]:
        """Return source-linked results for a sanitized query."""
        ...


class NebiusChatModelFactory(Protocol):
    """Create a future Nebius Token Factory LangChain chat model."""

    def create_chat_model(self, model: str) -> object:
        """Return a provider-specific chat model for a later agent workflow."""
        ...


DEFAULT_NEBIUS_MODEL = "deepseek-ai/DeepSeek-V4-Flash"
DEFAULT_NEBIUS_TIMEOUT = 30.0
MAX_NEBIUS_TIMEOUT = 30.0
NEBIUS_API_BASE_URL = "https://api.tokenfactory.nebius.com/v1/"
CONFIGURATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "source_posture",
            "description": "Retrieve sanitized posture evidence for the fixed source device.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "official_guidance",
            "description": "Retrieve fixed-topic official Tailscale guidance when current evidence needs it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "enum": [
                            "peer_authorization",
                            "acl_grants",
                            "routing",
                            "host_firewall",
                        ],
                    }
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "target_posture",
            "description": "Retrieve sanitized posture evidence for the fixed target device.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "acl_policy",
            "description": "Retrieve sanitized ACL policy evidence for the fixed tailnet.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


@dataclass(frozen=True, slots=True)
class ModelEvaluation:
    summary: str | None
    warning: str | None


@dataclass(frozen=True, slots=True)
class _StreamedResponse:
    content: str
    tool_calls: list[dict[str, Any]]


def nebius_api_key_configured() -> bool:
    """Load local configuration after preflight and report whether Nebius can run."""
    import os

    from dotenv import load_dotenv

    load_dotenv()
    return bool(os.getenv("NEBIUS_API_KEY"))


def evaluate_evidence(
    probes: Sequence[ProbeResult],
    *,
    model: str | None = None,
    timeout: float = DEFAULT_NEBIUS_TIMEOUT,
    model_factory: Any | None = None,
) -> ModelEvaluation:
    """Request an evidence-only summary after the caller obtains consent."""
    import os

    from dotenv import load_dotenv

    load_dotenv()
    if not os.getenv("NEBIUS_API_KEY"):
        return ModelEvaluation(None, "Set NEBIUS_API_KEY to enable AI evaluation.")
    if not 0 < timeout <= MAX_NEBIUS_TIMEOUT:
        return ModelEvaluation(
            None,
            f"AI timeout must be greater than 0 and at most {MAX_NEBIUS_TIMEOUT:g} seconds.",
        )

    selected_model = model or os.getenv("NEBIUS_MODEL") or DEFAULT_NEBIUS_MODEL
    try:
        from openai import APITimeoutError, AuthenticationError

        if model_factory is None:
            from langchain_nebius import ChatNebius

            model_factory = ChatNebius
        chat_model = model_factory(
            model=selected_model,
            temperature=0,
            timeout=timeout,
            max_retries=0,
            base_url=NEBIUS_API_BASE_URL,
        )
        response = chat_model.invoke(
            [
                {
                    "role": "system",
                    "content": (
                        "Summarize only the supplied connectivity evidence. "
                        "Do not diagnose root cause or recommend remediation."
                    ),
                },
                {"role": "user", "content": _sanitized_evidence(probes)},
            ]
        )
        return ModelEvaluation(_message_text(response), None)
    except (APITimeoutError, TimeoutError):
        return ModelEvaluation(None, "Nebius evaluation timed out.")
    except AuthenticationError:
        return ModelEvaluation(
            None,
            "Nebius rejected NEBIUS_API_KEY. Verify the Token Factory API key.",
        )
    except Exception:  # noqa: BLE001 - provider SDK failures have no common base class
        return ModelEvaluation(None, "Nebius evaluation was unavailable.")


def run_configuration_agent(
    investigator: ConfigurationInvestigator,
    assessment: ConfigurationAssessment,
    *,
    model: str | None = None,
    timeout: float = DEFAULT_NEBIUS_TIMEOUT,
    max_turns: int = 4,
    model_factory: Any | None = None,
    trace: TraceCollector | None = None,
    cache: ProviderCache | None = None,
    reporter: AssessmentReporter | None = None,
    probes: Sequence[ProbeResult] = (),
    documentation_timeout: float = DEFAULT_TAVILY_TIMEOUT,
    documentation_max_results: int = DEFAULT_TAVILY_MAX_RESULTS,
    diagnostic_context: ProviderDiagnosticContext | None = None,
) -> ConfigurationAssessment:
    """Run a bounded tool loop while retaining each sanitized result in context."""
    import os

    from dotenv import load_dotenv

    if not 1 <= max_turns <= 10:
        if trace:
            trace.record("nebius", "skipped", detail={"reason": "invalid_turn_limit"})
        assessment.warnings.append(
            ApiWarning(
                "agent_limit_invalid", "Agent turn limit must be between 1 and 10."
            )
        )
        return assessment
    if not 0 < timeout <= MAX_NEBIUS_TIMEOUT:
        if trace:
            trace.record("nebius", "skipped", detail={"reason": "invalid_timeout"})
        assessment.warnings.append(
            ApiWarning("agent_timeout_invalid", "AI timeout is invalid.")
        )
        return assessment

    load_dotenv()
    if trace:
        trace.record("nebius", "key_lookup")
    if not os.getenv("NEBIUS_API_KEY"):
        if trace:
            trace.record(
                "nebius",
                "skipped",
                detail={"reason": "unconfigured", "category": "nebius_key_missing"},
            )
        assessment.warnings.append(
            ApiWarning(
                "nebius_key_missing", "Set NEBIUS_API_KEY to enable AI evaluation."
            )
        )
        return assessment

    selected_model = model or os.getenv("NEBIUS_MODEL") or DEFAULT_NEBIUS_MODEL
    if trace:
        trace.record(
            "nebius",
            "eligible",
            detail={
                "model": selected_model,
                "context_available": diagnostic_context is not None,
                "context_bytes": diagnostic_context.metadata["bytes"]
                if diagnostic_context
                else 0,
                "context_redactions": diagnostic_context.metadata["redactions"]
                if diagnostic_context
                else 0,
                "context_sections": diagnostic_context.metadata["sections"]
                if diagnostic_context
                else [],
            },
        )
    assessment_context = (
        diagnostic_context.serialized
        if diagnostic_context
        else _assessment_context(assessment, probes)
    )
    cache_key = ProviderCache.key(
        "nebius",
        {
            "model": selected_model,
            "context_digest": diagnostic_context.digest
            if diagnostic_context
            else json.loads(assessment_context),
        },
    )
    if cache:
        cache_state, cached = cache.get("nebius", cache_key)
        if trace:
            trace.record(
                "nebius.cache",
                cache_state,
                cache_state=cache_state,
                detail={"key_prefix": cache_key[:12]},
            )
        response = cached.get("response") if cached else None
        if (
            cache_state == "hit"
            and isinstance(response, str)
            and _is_valid_final_response(response)
        ):
            assessment.conclusion = _parse_conclusion(response, assessment)
            if trace:
                trace.record(
                    "nebius",
                    "completed",
                    elapsed_ms=0,
                    cache_state="hit",
                    detail={"response": response},
                )
            return assessment
        if cache_state == "hit":
            cache.discard("nebius", cache_key)
        if cache_state == "hit" and trace:
            trace.record("nebius.cache", "invalid", cache_state="invalid")
    elif trace:
        trace.record("nebius.cache", "bypassed", cache_state="bypassed")
    try:
        from openai import APITimeoutError, AuthenticationError

        if model_factory is None:
            from langchain_nebius import ChatNebius

            model_factory = ChatNebius
        if trace:
            trace.record(
                "nebius", "constructing_model", detail={"model": selected_model}
            )
        chat_model = model_factory(
            model=selected_model,
            temperature=0,
            timeout=timeout,
            max_retries=0,
            base_url=NEBIUS_API_BASE_URL,
        )
        if hasattr(chat_model, "bind_tools"):
            chat_model = chat_model.bind_tools(CONFIGURATION_TOOLS)
        messages: list[Any] = [
            {
                "role": "system",
                "content": (
                    "Investigate only the supplied redacted local probe and Tailscale "
                    "configuration evidence. Weigh peer authorization or node-key state, "
                    "device identity, ACL/grants, routing, service, and host-firewall "
                    "hypotheses; do not assume ACLs explain a failed probe. Use tools only "
                    "when they add needed evidence. official_guidance accepts only its fixed "
                    "topic enum. Do not invent findings or citations. Final responses must be "
                    "JSON with observations, candidate_causes, confidence, unresolved_checks, "
                    "and next_steps."
                ),
            },
            {"role": "user", "content": assessment_context},
        ]
        for turn in range(max_turns):
            if reporter and turn == 0:
                reporter.milestone("Evaluating configuration with Nebius.")
            if trace:
                trace.record("nebius.invoke", "started", detail={"turn": turn + 1})
            started = time.monotonic()
            response = _agent_response(
                chat_model,
                messages,
                stream=reporter is not None and turn > 0,
                reporter=reporter,
            )
            elapsed_ms = _elapsed_ms(started)
            tool_calls = getattr(response, "tool_calls", []) or []
            response_text = _message_text(response)
            if trace:
                trace.record(
                    "nebius.invoke",
                    "completed",
                    elapsed_ms=elapsed_ms,
                    detail={
                        "turn": turn + 1,
                        "tool_call_count": len(tool_calls),
                        "response": response_text,
                    },
                )
            if not tool_calls:
                cached_response = sanitize_response(response_text)
                assessment.conclusion = _parse_conclusion(cached_response, assessment)
                if cache and turn == 0 and _is_valid_final_response(cached_response):
                    cache_state = cache.set(
                        "nebius", cache_key, {"response": cached_response}
                    )
                    if trace:
                        trace.record(
                            "nebius.cache",
                            cache_state,
                            cache_state=cache_state,
                            detail={"key_prefix": cache_key[:12]},
                        )
                if trace:
                    trace.record(
                        "nebius", "completed", detail={"response": cached_response}
                    )
                return assessment
            messages.append(
                {
                    "role": "assistant",
                    "content": _message_text(response),
                    "tool_calls": tool_calls,
                }
            )
            for tool_call in tool_calls:
                name = tool_call.get("name") if isinstance(tool_call, dict) else None
                if reporter:
                    reporter.milestone("Collecting additional configuration evidence.")
                if name == "official_guidance":
                    evidence, warning = _run_official_guidance_tool(
                        tool_call,
                        assessment,
                        timeout=documentation_timeout,
                        max_results=documentation_max_results,
                        diagnostic_context=diagnostic_context,
                    )
                else:
                    evidence, warning = investigator.run_tool(name or "")
                if trace:
                    trace.record(
                        "nebius.tool",
                        "completed",
                        detail={
                            "name": name or "unknown",
                            "result": "evidence"
                            if evidence
                            else "warning"
                            if warning
                            else "empty",
                        },
                    )
                if evidence:
                    assessment.evidence.append(evidence)
                if warning:
                    assessment.warnings.append(warning)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": (
                            tool_call.get("id", name or "configuration_tool")
                            if isinstance(tool_call, dict)
                            else "configuration_tool"
                        ),
                        "content": _tool_context(evidence, warning),
                    }
                )
        assessment.conclusion = ConfigurationConclusion(
            observations=tuple(_evidence_observations(assessment.evidence)),
            candidate_causes=(),
            confidence="low",
            unresolved_checks=("Configuration investigation limit reached.",),
            next_steps=("Review the collected configuration evidence manually.",),
        )
        if trace:
            trace.record("nebius", "limit_reached", detail={"max_turns": max_turns})
        return assessment
    except (APITimeoutError, TimeoutError):
        if trace:
            trace.record("nebius", "failed", detail={"category": "nebius_timeout"})
        assessment.warnings.append(
            ApiWarning("nebius_timeout", "Nebius evaluation timed out.")
        )
    except AuthenticationError:
        if trace:
            trace.record(
                "nebius", "failed", detail={"category": "nebius_authentication_failed"}
            )
        assessment.warnings.append(
            ApiWarning(
                "nebius_authentication_failed",
                "Nebius rejected NEBIUS_API_KEY. Verify the Token Factory API key.",
            )
        )
    except Exception:  # noqa: BLE001 - provider SDK failures have no common base class
        if trace:
            trace.record("nebius", "failed", detail={"category": "nebius_unavailable"})
        assessment.warnings.append(
            ApiWarning("nebius_unavailable", "Nebius evaluation was unavailable.")
        )
    return assessment


def _assessment_context(
    assessment: ConfigurationAssessment, probes: Sequence[ProbeResult] = ()
) -> str:
    return json.dumps(
        {
            "evidence": [
                {"source": evidence.source, "findings": list(evidence.findings)}
                for evidence in assessment.evidence
            ],
            "local_probes": [
                {"name": probe.name, "status": probe.status, "reason": probe.reason}
                for probe in probes
            ],
            "warnings": [warning.category for warning in assessment.warnings],
            "official_documentation": remediation_context(assessment.remediation),
            "policy_analysis": policy_context(assessment.policy_analysis),
        },
        sort_keys=True,
    )


def _tool_context(evidence: ApiEvidence | None, warning: ApiWarning | None) -> str:
    if evidence:
        return json.dumps(
            {"source": evidence.source, "findings": list(evidence.findings)}
        )
    return json.dumps({"warning": warning.category if warning else "tool_unavailable"})


def _run_official_guidance_tool(
    tool_call: Any,
    assessment: ConfigurationAssessment,
    *,
    timeout: float,
    max_results: int,
    diagnostic_context: ProviderDiagnosticContext | None,
) -> tuple[ApiEvidence | None, ApiWarning | None]:
    arguments = tool_call.get("args") if isinstance(tool_call, dict) else None
    topic = arguments.get("topic") if isinstance(arguments, dict) else None
    sources, warning = retrieve_official_guidance(
        topic,
        timeout=timeout,
        max_results=max_results,
        diagnostic_context=diagnostic_context,
    )
    if warning:
        return None, ApiWarning(warning.category, warning.message)
    if assessment.remediation is None:
        assessment.remediation = AclRemediation()
    assessment.remediation.sources.extend(sources)
    return ApiEvidence(
        "official_guidance", (f"topic={topic}", f"sources={len(sources)}")
    ), None


def _parse_conclusion(
    text: str, assessment: ConfigurationAssessment
) -> ConfigurationConclusion:
    payload = _json_payload(text)
    if isinstance(payload, dict):
        return ConfigurationConclusion(
            observations=_string_tuple(payload.get("observations"))
            or tuple(_evidence_observations(assessment.evidence)),
            candidate_causes=_string_tuple(payload.get("candidate_causes")),
            confidence=str(payload.get("confidence", "low")),
            unresolved_checks=_string_tuple(payload.get("unresolved_checks")),
            next_steps=_string_tuple(payload.get("next_steps")),
        )
    return ConfigurationConclusion(
        observations=tuple(_evidence_observations(assessment.evidence)),
        candidate_causes=(),
        confidence="low",
        unresolved_checks=("The agent did not return a structured conclusion.",),
        next_steps=("Review the collected configuration evidence manually.",),
    )


def _string_tuple(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _is_valid_final_response(text: str) -> bool:
    payload = _json_payload(text)
    required_fields = {
        "observations",
        "candidate_causes",
        "confidence",
        "unresolved_checks",
        "next_steps",
    }
    return isinstance(payload, dict) and required_fields <= payload.keys()


def _json_payload(text: str) -> Any:
    candidate = text.strip()
    if candidate.startswith("```"):
        _, _, candidate = candidate.partition("\n")
        candidate = candidate.rsplit("```", 1)[0].strip()
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _evidence_observations(evidence: Sequence[ApiEvidence]) -> list[str]:
    return [f"{item.source}: {', '.join(item.findings)}" for item in evidence]


def _sanitized_evidence(probes: Sequence[ProbeResult]) -> str:
    return "\n".join(
        f"{probe.name}: status={probe.status}; reason={probe.reason}"
        for probe in probes
    )


def _message_text(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return str(content)


def _agent_response(
    chat_model: Any,
    messages: list[Any],
    *,
    stream: bool,
    reporter: AssessmentReporter | None,
) -> Any:
    if not stream or not callable(getattr(chat_model, "stream", None)):
        return chat_model.invoke(messages)
    try:
        response = _stream_agent_response(chat_model.stream(messages), reporter)
        if not response.content and not response.tool_calls:
            return chat_model.invoke(messages)
        return response
    except (AttributeError, NotImplementedError, TypeError):
        return chat_model.invoke(messages)


def _stream_agent_response(
    stream: Any, reporter: AssessmentReporter | None
) -> _StreamedResponse:
    content: list[str] = []
    tool_calls: dict[str, dict[str, Any]] = {}
    for chunk in stream:
        chunk_calls = getattr(chunk, "tool_calls", []) or []
        for index, call in enumerate(chunk_calls):
            if not isinstance(call, dict):
                continue
            key = str(call.get("id") or call.get("name") or index)
            tool_calls[key] = {
                "id": call.get("id", key),
                "name": call.get("name", ""),
            }
        for index, call in enumerate(getattr(chunk, "tool_call_chunks", []) or []):
            if not isinstance(call, dict):
                continue
            key = str(call.get("id") or call.get("index") or index)
            existing = tool_calls.setdefault(
                key, {"id": call.get("id", key), "name": ""}
            )
            if call.get("name"):
                existing["name"] += str(call["name"])
        text = _message_text(chunk)
        if text:
            content.append(text)
            if reporter and not tool_calls:
                reporter.assistant_text(text)
    if reporter:
        if tool_calls:
            reporter.discard_text()
        else:
            reporter.finish_text()
    return _StreamedResponse("".join(content), list(tool_calls.values()))


def _elapsed_ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)
