## Why

Configuration assessment currently waits until the bounded Nebius agent loop has
finished before presenting its conclusion. During provider work, an operator
cannot tell which safe diagnostic stage is active or whether the command is
still making progress.

## What Changes

- Stream concise, stage-oriented progress to interactive human terminals while
  a configured Nebius configuration assessment runs.
- Surface a small set of safe milestones: local connectivity completion, API
  evidence collection, local policy evaluation, Tavily retrieval, Nebius model
  evaluation, and the final assessment.
- Stream final Nebius text incrementally when the provider supports it, while
  retaining the current bounded tool loop and structured conclusion handling.
- Preserve non-interactive, JSON, local-only, and provider-unavailable output
  behavior without progress noise or changed exit statuses.
- Keep progress and streamed content sanitized: never display credentials, raw
  policy, selectors, tool arguments, raw command output, or unvalidated
  provider payloads.

## Capabilities

### New Capabilities
- `interactive-agent-streaming`: Safe, bounded terminal progress and streamed
  final-answer behavior for configuration assessment.

### Modified Capabilities
- `ai-service-wireframes`: Allow the configured Nebius configuration agent to
  expose sanitized final-answer streaming without changing its evidence or tool
  boundaries.
- `cli-bootstrap`: Define interactive-only progress rendering while preserving
  stable JSON and non-interactive command behavior.

## Impact

- Affects CLI orchestration and Rich terminal rendering in
  `src/tailscale_troubleshooter/cli.py`.
- Affects the Nebius agent adapter in `src/tailscale_troubleshooter/services.py`
  and its mocked tests.
- May require a narrow streaming-capable model contract, but no new provider,
  credential, or policy mutation capability.
