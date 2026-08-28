"""Provider contracts and lazy Nebius evaluation helpers."""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from tailscale_troubleshooter.configuration import (
    ApiEvidence,
    ApiWarning,
    ConfigurationAssessment,
    ConfigurationConclusion,
    ConfigurationInvestigator,
)
from tailscale_troubleshooter.connectivity import ProbeResult
from tailscale_troubleshooter.policy import policy_context
from tailscale_troubleshooter.tavily import remediation_context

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
) -> ConfigurationAssessment:
    """Run a bounded tool loop while retaining each sanitized result in context."""
    import os

    from dotenv import load_dotenv

    if not 1 <= max_turns <= 10:
        assessment.warnings.append(
            ApiWarning(
                "agent_limit_invalid", "Agent turn limit must be between 1 and 10."
            )
        )
        return assessment
    if not 0 < timeout <= MAX_NEBIUS_TIMEOUT:
        assessment.warnings.append(
            ApiWarning("agent_timeout_invalid", "AI timeout is invalid.")
        )
        return assessment

    load_dotenv()
    if not os.getenv("NEBIUS_API_KEY"):
        assessment.warnings.append(
            ApiWarning(
                "nebius_key_missing", "Set NEBIUS_API_KEY to enable AI evaluation."
            )
        )
        return assessment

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
        if hasattr(chat_model, "bind_tools"):
            chat_model = chat_model.bind_tools(CONFIGURATION_TOOLS)
        messages: list[Any] = [
            {
                "role": "system",
                "content": (
                    "Investigate only the supplied sanitized Tailscale configuration "
                    "evidence. Use tools only when they add needed evidence. Do not "
                    "invent ACL or posture findings or source citations. Final responses must be JSON with "
                    "observations, candidate_causes, confidence, unresolved_checks, and next_steps."
                ),
            },
            {"role": "user", "content": _assessment_context(assessment)},
        ]
        for _turn in range(max_turns):
            response = chat_model.invoke(messages)
            tool_calls = getattr(response, "tool_calls", []) or []
            if not tool_calls:
                assessment.conclusion = _parse_conclusion(
                    _message_text(response), assessment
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
                evidence, warning = investigator.run_tool(name or "")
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
        return assessment
    except (APITimeoutError, TimeoutError):
        assessment.warnings.append(
            ApiWarning("nebius_timeout", "Nebius evaluation timed out.")
        )
    except AuthenticationError:
        assessment.warnings.append(
            ApiWarning(
                "nebius_authentication_failed",
                "Nebius rejected NEBIUS_API_KEY. Verify the Token Factory API key.",
            )
        )
    except Exception:  # noqa: BLE001 - provider SDK failures have no common base class
        assessment.warnings.append(
            ApiWarning("nebius_unavailable", "Nebius evaluation was unavailable.")
        )
    return assessment


def _assessment_context(assessment: ConfigurationAssessment) -> str:
    return json.dumps(
        {
            "evidence": [
                {"source": evidence.source, "findings": list(evidence.findings)}
                for evidence in assessment.evidence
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


def _parse_conclusion(
    text: str, assessment: ConfigurationAssessment
) -> ConfigurationConclusion:
    payload: Any = None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        pass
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
