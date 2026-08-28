## Purpose

Define safe, bounded interactive progress and final-answer streaming for
Tailscale configuration assessment.

## Requirements

### Requirement: Interactive configuration progress
For human output attached to an interactive terminal, the CLI SHALL render a
concise ordered progress experience while it performs configuration assessment.
It SHALL report only sanitized semantic milestones for completed local checks,
configuration evidence, local policy evaluation when available, official
documentation retrieval when eligible, Nebius evaluation when configured, and
the final assessment. It SHALL not render provider debug payloads, tool
arguments, raw tool results, credentials, raw policy, selectors, or command
output.

#### Scenario: Failed connectivity with configured providers
- **WHEN** local connectivity is not established and qualifying provider credentials are configured in an interactive terminal
- **THEN** the CLI SHALL render concise ordered milestones for evidence collection, policy or documentation work, Nebius evaluation, and the final assessment

#### Scenario: No eligible provider
- **WHEN** local-only evaluation completes without eligible provider work
- **THEN** the CLI SHALL render the local result without provider progress lines

### Requirement: Bounded final-answer streaming
When the bounded Nebius configuration agent reaches a final response and the model supports streaming, the system SHALL incrementally render only bounded sanitized assistant text to an interactive human terminal. It SHALL preserve the same structured conclusion validation, tool limits, timeout, warning categories, and final result rendering as the synchronous path.

#### Scenario: Streaming final response
- **WHEN** Nebius emits a final streamed response after bounded agent evaluation
- **THEN** the CLI SHALL append sanitized text incrementally and render the parsed conclusion in the final assessment

#### Scenario: Streaming unavailable or malformed
- **WHEN** the configured model does not support compatible streaming or a stream cannot produce a valid final conclusion
- **THEN** the system SHALL use or retain the bounded synchronous fallback and render collected evidence with a sanitized warning when required

### Requirement: Non-interactive and machine-readable compatibility
The CLI SHALL suppress live progress and assistant text for `--json` output and
non-interactive stdout. It SHALL preserve the existing JSON document shape when
debug is disabled, append only the existing `debug_trace` when debug is enabled,
and preserve the local verdict and exit status in all modes.

#### Scenario: JSON assessment
- **WHEN** a user supplies `--json` while Nebius evaluation runs
- **THEN** the command SHALL emit one valid JSON document without progress or streamed-text lines

#### Scenario: Redirected human output
- **WHEN** human output is redirected rather than attached to an interactive terminal
- **THEN** the command SHALL emit only the final human result without live progress noise

### Requirement: Streaming cancellation and failure containment
The system SHALL stop streaming immediately when interrupted and SHALL not make
additional provider or tool calls after interruption. Streaming timeouts,
authentication failures, and provider failures SHALL preserve collected
local/API evidence, render the ordinary sanitized warning outcome, and not
change a completed local connectivity verdict.

#### Scenario: User interrupts streaming
- **WHEN** a user interrupts an interactive configuration assessment
- **THEN** the CLI SHALL stop output cleanly and exit with status 130 without additional agent turns

#### Scenario: Provider fails during streaming
- **WHEN** Nebius fails while an interactive assessment is streaming
- **THEN** the CLI SHALL stop streamed text and render the collected evidence with the corresponding sanitized provider warning
