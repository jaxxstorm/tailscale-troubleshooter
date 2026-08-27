"""Provider contracts and lazy Nebius evaluation helpers."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from tailscale_troubleshooter.connectivity import ProbeResult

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


DEFAULT_NEBIUS_MODEL = "meta-llama/Llama-3.3-70B-Instruct-fast"
DEFAULT_NEBIUS_TIMEOUT = 10.0
MAX_NEBIUS_TIMEOUT = 30.0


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
        from openai import APITimeoutError

        if model_factory is None:
            from langchain_nebius import ChatNebius

            model_factory = ChatNebius
        chat_model = model_factory(
            model=selected_model,
            temperature=0,
            timeout=timeout,
            max_retries=0,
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
    except Exception:  # noqa: BLE001 - provider SDK failures have no common base class
        return ModelEvaluation(None, "Nebius evaluation was unavailable.")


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
