"""Safe, optional callbacks for interactive configuration assessment output."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from tailscale_troubleshooter.debug import sanitize_response

MAX_STREAMED_TEXT_LENGTH = 4_000
_REDACTION_WINDOW = 128


@dataclass
class AssessmentReporter:
    """Report fixed milestones and bounded sanitized assistant text when enabled."""

    on_milestone: Callable[[str], None] | None = None
    on_text: Callable[[str], None] | None = None
    _remaining_text: int = MAX_STREAMED_TEXT_LENGTH
    _pending_text: str = ""

    def milestone(self, message: str) -> None:
        if self.on_milestone:
            self.on_milestone(message)

    def assistant_text(self, text: str) -> None:
        if not self.on_text or self._remaining_text <= 0:
            return
        self._pending_text += text
        if len(self._pending_text) <= _REDACTION_WINDOW:
            return
        safe_text = self._pending_text[:-_REDACTION_WINDOW]
        self._pending_text = self._pending_text[-_REDACTION_WINDOW:]
        self._emit_text(safe_text)

    def finish_text(self) -> None:
        self._emit_text(self._pending_text)
        self._pending_text = ""

    def discard_text(self) -> None:
        self._pending_text = ""

    def _emit_text(self, text: str) -> None:
        if not self.on_text or self._remaining_text <= 0:
            return
        sanitized = sanitize_response(text)
        if sanitized == "[redacted-policy]":
            return
        sanitized = sanitized[: self._remaining_text]
        if sanitized:
            self._remaining_text -= len(sanitized)
            self.on_text(sanitized)
