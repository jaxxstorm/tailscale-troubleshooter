## 1. Trace and Cache Foundations

- [x] 1.1 Add typed trace-event and collector models with stable sequence, stage, outcome, elapsed-time, cache-state, and bounded sanitized-detail fields.
- [x] 1.2 Add debug activation parsing for `--debug` and `TAILSCALE_TROUBLESHOOTER_DEBUG` without loading any provider configuration.
- [x] 1.3 Implement a versioned private filesystem cache with bounded TTL, opaque hashed keys, restrictive permissions, atomic writes, invalid-entry handling, and non-fatal cache errors.
- [x] 1.4 Add shared sanitizers and length limits for debug response details; reject keys, headers, raw policy, selectors, prompts, tool arguments, unvalidated payloads, and raw command output.

## 2. Provider Instrumentation and Caching

- [x] 2.1 Thread optional trace collection through Tavily qualification, key lookup, cache lookup, invocation, validated result handling, provider failure, and cache write paths.
- [x] 2.2 Cache only validated Tavily sources and emit hit, miss, expiry, write, bypass, and unavailable trace events without changing retrieval eligibility.
- [x] 2.3 Thread optional trace collection through Nebius eligibility, key lookup, model construction, every agent invocation, bounded tool call, response, failure, and completion path.
- [x] 2.4 Cache and reuse only a validated final Nebius response with no tool calls; do not cache/replay an agent tool turn or send policy fragments/selectors to the cache or provider trace.

## 3. CLI Rendering and Provider Boundaries

- [x] 3.1 Add `--debug` to the CLI and create the trace collector only when the flag or environment variable enables debug mode.
- [x] 3.2 Record explicit Tavily and Nebius skip events for non-ready, non-qualifying, unconfigured, or unavailable-API-evidence paths without constructing the skipped provider.
- [x] 3.3 Render compact human debug events on stderr and append a `debug_trace` field for JSON output without changing normal output or exit status.

## 4. Documentation and Tests

- [x] 4.1 Document `--debug`, `TAILSCALE_TROUBLESHOOTER_DEBUG`, output destinations, cache behavior, response truncation, and debug redaction guarantees in README, `.env.example`, and CLI help.
- [x] 4.2 Add unit tests for debug activation, stable event ordering, redaction, response truncation, TTL expiry, cache permissions, cache hits/misses, and cache failures.
- [x] 4.3 Add mocked Tavily and Nebius tests covering invocation duration, provider failures, tool metadata, eligible/ineligible skips, cache reuse, and no provider construction from debug mode alone.
- [x] 4.4 Add CLI tests for human stderr traces, JSON `debug_trace`, unchanged non-debug output/exit status, and omitted credentials/selectors/fragments.
- [x] 4.5 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without provider credentials.
