## Why

Operators cannot currently tell whether Tavily or Nebius ran, was skipped,
failed, timed out, or reused cached work. This makes provider behavior difficult
to audit and prevents effective troubleshooting of AI-assisted diagnostics.

## What Changes

- Add an explicit `--debug` flag and environment-variable equivalent that render
  structured internal progress and provider lifecycle events.
- Trace Tavily and Nebius eligibility, invocation, cache hit/miss, duration,
  outcome, sanitized response content, tool calls, and failure category.
- Add bounded local caching for eligible provider results and trace whether each
  result was fetched or reused.
- Keep debug output opt-in and redact credentials, raw policies, device
  identities, unredacted command output, and private provider request data.

## Capabilities

### New Capabilities
- `provider-debug-tracing`: Opt-in, sanitized lifecycle tracing and bounded
  caching for Tavily and Nebius provider work.

### Modified Capabilities
- `ai-service-wireframes`: Define debug-mode provider visibility while
  preserving normal provider activation and redaction boundaries.

## Impact

- Affects CLI arguments and environment loading, provider adapters, agent
  orchestration, human/JSON output, local cache lifecycle, documentation, and
  tests.
- Debug tracing can expose sanitized model response text and provider metadata
  only when explicitly enabled; it never enables a provider or changes the local
  connectivity verdict.
