## Why

The model and documentation search currently receive summaries that omit the
requested IPs, device names, raw policy, and relevant command output. That
prevents them from correlating the actual failed flow with policy and diagnostic
evidence, producing weak or generic conclusions.

## What Changes

- Send a bounded full diagnostic context to Nebius and Tavily, including target
  IPs, device names, raw tailnet policy, and relevant local command output.
- Apply mandatory provider-boundary redaction for API keys, auth keys, node
  keys, cookies, authorization headers, and credential-bearing URLs or values.
- Give Tavily diagnostic context in its bounded research request so retrieved
  documentation can match the affected flow and observed output.
- Record context-sharing metadata in debug traces without logging the context
  itself, secrets, or provider request payloads.
- Preserve read-only operation, provider limits, local verdict authority, JSON
  schema, and non-provider fallback behavior.

## Capabilities

### New Capabilities
- `provider-diagnostic-context-sharing`: Bounded context construction,
  secret-redaction, provider delivery, and safe observability for diagnostics.

### Modified Capabilities
- `ai-service-wireframes`: Permit Nebius to receive the full redacted diagnostic
  context for evidence-driven analysis.
- `tavily-acl-remediation-guidance`: Permit Tavily diagnostic research requests
  to include the full redacted diagnostic context.
- `provider-debug-tracing`: Require debug traces to describe context sharing
  without retaining raw context or secrets.

## Impact

- Affects local diagnostic collection, provider request construction, Tavily
  retrieval, Nebius prompts, redaction tests, and debug rendering.
- Does not add credentials, provider retries, policy writes, or arbitrary tools.
