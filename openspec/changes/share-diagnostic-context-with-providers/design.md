## Context

The CLI already collects the requested target, local probe results, Tailscale API
evidence, local policy analysis, and provider traces. Nebius currently receives
only finding categories and safe probe reasons; Tavily receives only a fixed
documentation-topic query. This loses the concrete target address, device names,
policy text, and command diagnostics that are needed to correlate a failure.

The requested context must cross two external provider boundaries without
exposing API keys, auth keys, node keys, cookies, authorization headers, or
credential-bearing values. Debug traces and the on-disk provider cache are also
provider-adjacent persistence boundaries and must not retain the context.

## Goals / Non-Goals

**Goals:**

- Build one bounded, deterministic diagnostic-context payload after local and API
  collection, retaining target IPs, device names, raw policy, and relevant raw
  command output.
- Redact forbidden credential and node-key material before any external use.
- Deliver the same redacted context to Nebius and, for a selected fixed topic,
  Tavily while keeping Tavily domain and result limits intact.
- Keep provider calls optional based on their existing eligibility and configured
  credentials, with existing timeout, no-retry, cancellation, and local fallback
  behavior.
- Make redaction and context construction independently unit-testable.

**Non-Goals:**

- Adding credentials, changing provider activation, or making configuration
  changes.
- Sending arbitrary user-supplied questions, environment values, headers, or
  unrelated local files to either provider.
- Rendering or persisting complete provider context in normal output, debug
  output, JSON output, traces, or cache values.

## Decisions

### Canonical redacted provider context

Create a dedicated provider-context builder that accepts the parsed request,
local probes, configuration assessment, collected policy document, and relevant
command results. It SHALL produce a structured, size-bounded JSON-safe payload
with the requested target IPs, resolved device names, policy, command output,
evidence categories, warnings, and selected documentation topic.

The builder performs recursive, key-aware and value-pattern redaction before it
returns. It drops credential-bearing fields and replaces detected secret or node
key values with a stable redaction marker. It preserves IPs, device names, and
policy/command content unless they themselves contain forbidden values. Inputs
and each field have explicit size/count limits so a provider request remains
bounded.

Using a single builder avoids divergent Nebius and Tavily rules. Passing raw
objects directly to each adapter was rejected because it risks a new collector
bypassing redaction and makes cache/debug behavior inconsistent.

### Provider-specific delivery

Nebius receives the canonical serialized context as its user diagnostic evidence,
including on later agent turns as relevant. Tavily retains fixed-topic selection,
official-domain filtering, result limits, and no arbitrary search terms, but its
query includes a bounded serialized diagnostic-context section alongside the
fixed topic. This lets Tavily match the documented flow to the observed policy
and command evidence without broadening its search scope.

The agent tool passes the already-built context to Tavily rather than rebuilding
it from tool-call arguments. This preserves the model's fixed enum boundary.

### No context persistence or trace content

Provider cache keys SHALL derive from a cryptographic digest of the canonical
context plus provider settings, never the serialized context. Cache values remain
validated sources or sanitized model responses only. Traces record provider name,
context availability, field categories, size/count metadata, and redaction count;
they never record context values, payloads, prompts, hashes, or cache inputs.

Persisting the redacted context was rejected because policy and command output
still contain sensitive operational information even after required secrets are
removed.

### Failure behavior

If context construction fails or exceeds a hard bound, the affected provider is
skipped with a sanitized warning/trace category and the local assessment renders
normally. Provider errors, timeouts, unavailable keys, and `KeyboardInterrupt`
retain their existing no-retry, fallback, and exit-code behavior.

## Risks / Trade-offs

- [Raw diagnostic content can include unrecognized secrets] -> Apply recursive
  key/value redaction, test representative secret formats, and omit fields whose
  key indicates credentials or node keys.
- [Context can make Tavily queries long or less precise] -> Use field and total
  byte bounds, retain fixed topic/domain constraints, and exclude arbitrary user
  prose.
- [Context-sensitive results could be reused incorrectly] -> Incorporate a
  digest of canonical context into opaque provider cache keys.
- [Provider prompt size can reduce model quality] -> Include only relevant
  collected diagnostic sources and enforce deterministic truncation markers.
- [A future debug change can leak context] -> Keep context/prompt/payload keys
  forbidden in the trace sanitizer and assert that traces omit test fixtures.

## Migration Plan

1. Add the context/redaction module and focused unit tests before wiring a
   provider.
2. Pass the canonical context through the CLI, Nebius agent, and Tavily retrieval
   boundaries; update opaque cache-key inputs and trace metadata.
3. Run the full suite, formatting/lint checks, CLI help checks, and strict
   OpenSpec validation.
4. Roll back by removing provider-context construction and restoring existing
   narrow Nebius/fixed-topic Tavily inputs; local diagnosis remains independent.

## Open Questions

- None. The requested fields are included whenever collected, subject only to the
  mandatory secret/node-key redaction and bounded request limits.
