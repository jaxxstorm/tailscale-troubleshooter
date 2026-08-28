## Context

Tavily retrieval and Nebius agent calls are bounded and sanitized, but their
runtime decisions are invisible. A user cannot distinguish an ineligible call,
missing credential, cache reuse, timeout, provider failure, model response, or
tool loop. This change adds explicit observability without changing activation,
diagnostic conclusions, or safety boundaries.

## Goals / Non-Goals

**Goals:**

- Enable debug tracing with `--debug` or `TAILSCALE_TROUBLESHOOTER_DEBUG`.
- Record ordered, timestamped lifecycle events for Tavily and Nebius eligibility,
  cache status, invocation, duration, sanitized response/tool metadata, and
  outcome.
- Add bounded filesystem caching for validated Tavily retrievals and sanitized
  Nebius responses so repeat invocations can report cache hits.
- Preserve normal human/JSON output and exit status when debug mode is absent.

**Non-Goals:**

- Enabling Tavily or Nebius solely because debug mode is enabled.
- Logging authorization headers, API keys, raw policy, device selectors, raw
  command output, arbitrary model messages, or unvalidated Tavily payloads.
- Persisting raw provider requests or complete agent conversations.
- Live streaming, distributed tracing, telemetry export, or an unbounded cache.

## Decisions

### Use one structured trace collector

Provider adapters and the CLI will receive an optional trace collector. Events
use a stable schema: sequence, stage, outcome, elapsed milliseconds, cache state,
and optional sanitized detail. Providers record an explicit skip event for
ineligible work, an invoke event immediately before a network call, and a finish
event after success or failure.

A shared collector avoids ad-hoc prints and makes unit tests assert event order
without requiring a real provider. Debug mode is activated by the CLI flag or
truthy environment variable; no debug data is collected or rendered otherwise.

### Render without breaking machine-readable output

Human runs render a compact debug trace to stderr so the primary Rich result on
stdout retains its current form. JSON runs add `debug_trace` to the existing JSON
document and write no trace events to stderr. The trace never alters exit status.

This preserves script compatibility while making debug mode auditable. Separate
debug files were rejected because they make a single invocation harder to inspect
and risk retaining sensitive information.

### Cache only validated, sanitized provider outputs

Use a private cache directory under the platform cache location with restrictive
permissions. Keys are SHA-256 hashes of a versioned, sanitized provider request;
the trace displays only the opaque key prefix. Cache entries store validated
Tavily citations or sanitized Nebius response text/tool metadata, expire after a
bounded TTL, and are atomically written. Invalid, expired, failed, or disabled
cache entries produce trace events and never become a diagnosis source.

Tavily and Nebius each have distinct keys. Raw policy, API keys, selectors,
target IPs, and model prompts are excluded from keys and cache entries. In-memory
only caching was rejected because a CLI invocation normally performs one request
and cannot demonstrate reuse across troubleshooting runs.

### Limit debug response detail

Debug events include bounded model response text and validated Tavily source
metadata/excerpts only after existing sanitization. Tool events include tool name
and sanitized evidence/warning category, never arguments or raw results. Model
content is truncated to a documented limit. Cache reads and writes use the same
sanitization path as fresh provider responses.

## Risks / Trade-offs

- [Debug output can expose sensitive diagnostics] -> Require explicit opt-in,
  reuse sanitizers, cap response details, and keep human trace output on stderr.
- [Filesystem cache can become stale] -> Version keys, bound TTL, record expiry,
  and present cache output only as provider reuse, not new evidence.
- [Cache permissions vary by platform] -> Create a user-only directory and fall
  back to a traced cache-unavailable event without failing diagnostics.
- [Provider timing changes under caching] -> Trace cache hit/miss separately from
  network duration and retain provider outcome categories.

## Migration Plan

1. Add trace event and cache abstractions with unit tests for redaction, TTL,
   permissions, and atomic writes.
2. Thread the optional collector/cache through Tavily retrieval and Nebius agent
   invocations, including skip and failure paths.
3. Add CLI/debug environment configuration and human/JSON rendering.
4. Document debug privacy behavior and verify normal, JSON, cache-hit, provider
   failure, and no-provider paths without real credentials.

Rollback removes the optional trace/cache layer and leaves provider behavior and
local connectivity output unchanged. Existing cache files are ignored.

## Open Questions

- Select a default cache TTL that balances repeated diagnosis speed with current
  documentation and model response freshness.
- Confirm whether the cache directory should be user-configurable in this change
  or deferred until cache behavior is established.
