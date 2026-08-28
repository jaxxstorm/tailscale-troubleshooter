## 1. Streaming Interfaces and Safety

- [x] 1.1 Add typed semantic progress and sanitized assistant-text callback contracts that can be omitted without changing the current synchronous behavior.
- [x] 1.2 Add bounded streamed-response aggregation and redaction helpers; reject tool-call chunks, arguments, raw tool output, policy fragments, selectors, credentials, and malformed provider content from human streaming.
- [x] 1.3 Add unit tests for callback ordering, text bounds and redaction, chunk aggregation, and streaming-capability fallback.

## 2. Bounded Nebius Streaming

- [x] 2.1 Extend the Nebius configuration agent to emit evaluation and bounded-tool milestones through the optional reporter without changing turn limits, tool allowlists, timeouts, warnings, or cache eligibility.
- [x] 2.2 Stream and aggregate final compatible Nebius responses, parse the completed structured conclusion, and fall back to the existing synchronous invocation when streaming is unavailable or unsuitable.
- [x] 2.3 Handle interruption and provider failures during streaming without additional tool calls, preserving collected evidence and sanitized warning categories.
- [x] 2.4 Add mocked Nebius tests for streamed final text, tool-turn suppression, synchronous fallback, timeout/failure, and cancellation behavior.

## 3. Interactive CLI Rendering

- [x] 3.1 Add a compact Rich renderer for the fixed safe milestones and sanitized final assistant text, activated only for interactive human output.
- [x] 3.2 Thread the reporter through local checks, API evidence, policy evaluation, Tavily retrieval, and Nebius orchestration without exposing provider trace details or payloads.
- [x] 3.3 Preserve single-document JSON and non-interactive human output, final result rendering, debug trace behavior, and existing exit statuses.
- [x] 3.4 Add CLI tests for interactive milestone order, no live output for JSON or redirected stdout, local-only/provider-unavailable paths, and interruption exit status.

## 4. Documentation and Verification

- [x] 4.1 Document the interactive progress and streaming behavior, terminal/JSON limitations, cancellation behavior, and privacy guarantees in README and CLI help.
- [x] 4.2 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without provider credentials.
