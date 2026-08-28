## Context

The CLI currently renders a complete Rich result after local probes, Tailscale
API collection, Tavily retrieval, and the bounded Nebius agent loop finish. The
recent provider trace makes those decisions inspectable, but it is intentionally
debug-only and too detailed for an operator waiting on a normal assessment.

The starter agent demonstrates token and tool streaming, but its unrestricted
Tavily tool, raw argument display, and general-research prompt do not preserve
this CLI's narrow troubleshooting and privacy boundaries.

## Goals / Non-Goals

**Goals:**
- Provide a calm, human-readable live experience for interactive terminals.
- Show a small, fixed set of sanitized diagnostic milestones and incrementally
  render the final Nebius answer where the model supports streaming.
- Preserve the local verdict as authoritative, bounded tools and timeouts,
  JSON shape, non-interactive output, and debug trace behavior.
- Keep rendering and agent execution independently testable through a narrow
  progress/stream callback contract.

**Non-Goals:**
- Replacing the bounded configuration agent with a general-purpose LangChain
  agent or giving it unrestricted Tavily search.
- Streaming raw model messages, chain-of-thought, tool arguments, tool results,
  policy fragments, or provider payloads.
- Adding a new provider, a new credential, retries, background execution, or
  changing Tailscale configuration.

## Decisions

### Use semantic milestone events rather than raw trace events

The CLI will emit a fixed progress vocabulary through an optional reporter:
local checks complete, configuration evidence collected, local policy evaluated,
official documentation lookup, Nebius evaluation, and final assessment. Rich
will render one concise line per milestone for interactive human output.

This keeps the normal experience informative without reproducing the verbose
debug trace. A generic event bus was rejected because it would make it easy to
render provider internals or unreviewed event data.

### Gate live output on terminal mode and retain final rendering

Streaming UI will activate only for human output attached to an interactive
terminal. JSON and redirected stdout continue to render once, after the
assessment completes, with their existing exit code and schema. The final Rich
result remains the durable summary after the live lines.

This avoids corrupting JSON or log pipelines. An explicit `--stream` option was
rejected because interactive terminal detection requires no new user decision
and the configured-key behavior is already automatic.

### Stream only sanitized assistant text from the bounded agent

The Nebius adapter will use its streaming interface for model turns when
available, aggregate chunks into the same response representation used by the
existing bounded tool loop, and emit only bounded sanitized text deltas to the
reporter. Tool-call chunks remain internal; the adapter reports a semantic
milestone before executing an allowlisted tool and preserves its current tool
and turn limits. Models without a compatible stream method fall back to the
existing synchronous invocation.

Streaming the starter agent's raw tool calls and Tavily results was rejected:
those payloads can contain query text and provider content that are outside the
safe human-progress contract.

### Treat cancellation and provider failures as normal bounded outcomes

`KeyboardInterrupt` stops live rendering, prevents subsequent agent turns, and
returns the existing command interruption exit status. Provider timeouts,
authentication errors, malformed chunks, and streaming failures append the same
sanitized warning categories used by synchronous evaluation and retain all
collected local/API evidence. The adapter performs no retries beyond the
existing model configuration.

## Risks / Trade-offs

- [Token streams can interleave poorly with Rich output] -> Render semantic
  milestones as complete lines and route final text through one dedicated
  renderer that finishes before the final panel.
- [A provider may not support the expected streaming contract] -> Detect the
  capability and use the existing synchronous model call without changing the
  conclusion or exit status.
- [Streamed text could expose unsafe content] -> Apply the same bounded response
  sanitizer used by debug traces and never render tool arguments or raw results.
- [Interactive tests can be flaky] -> Inject reporter callbacks and model
  stream fakes; test terminal gating separately from provider behavior.

## Migration Plan

1. Add the semantic progress and safe streamed-text interfaces with unit tests.
2. Instrument CLI stages and extend the bounded Nebius adapter with streaming
   aggregation and synchronous fallback.
3. Add interactive Rich rendering, JSON/non-TTY suppression, cancellation, and
   provider-failure coverage.
4. Document the interactive behavior. Rollback removes the optional reporter
   and leaves the synchronous conclusion path intact.

## Open Questions

- None. The implementation will use the installed Nebius model's supported
  streaming interface and retain synchronous fallback if it is unavailable.
