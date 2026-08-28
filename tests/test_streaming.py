"""Tests for safe interactive assessment reporting."""

from tailscale_troubleshooter.services import _stream_agent_response
from tailscale_troubleshooter.streaming import (
    MAX_STREAMED_TEXT_LENGTH,
    AssessmentReporter,
)


def test_reporter_orders_milestones_and_sanitizes_text() -> None:
    events: list[tuple[str, str]] = []
    reporter = AssessmentReporter(
        lambda message: events.append(("milestone", message)),
        lambda text: events.append(("text", text)),
    )

    reporter.milestone("Checked requested connectivity.")
    reporter.assistant_text("Bearer secret-value for tag:production at 100.64.0.1")
    reporter.finish_text()

    assert events == [
        ("milestone", "Checked requested connectivity."),
        ("text", "[redacted] for [redacted-selector] at [redacted-ip]"),
    ]


def test_reporter_bounds_and_rejects_policy_shaped_text() -> None:
    text: list[str] = []
    reporter = AssessmentReporter(on_text=text.append)

    reporter.assistant_text('{"acls": [{"src": ["tag:production"]}]}')
    reporter.finish_text()
    for _ in range(8):
        reporter.assistant_text("x" * 600)
    reporter.finish_text()

    assert "".join(text) == "x" * MAX_STREAMED_TEXT_LENGTH


def test_tool_call_chunks_are_not_streamed_to_the_user() -> None:
    text: list[str] = []
    reporter = AssessmentReporter(on_text=text.append)
    chunks = [
        type(
            "Chunk",
            (),
            {
                "content": "hidden provider text",
                "tool_call_chunks": [
                    {"id": "tool-1", "name": "acl_policy", "args": "{}"}
                ],
            },
        )()
    ]

    response = _stream_agent_response(chunks, reporter)

    assert text == []
    assert response.tool_calls == [{"id": "tool-1", "name": "acl_policy"}]
