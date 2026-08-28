## 1. Provider Context and Redaction

- [x] 1.1 Add a bounded, deterministic provider-context builder that gathers the parsed target, collected device names, raw policy, relevant command output, probes, evidence, and warnings.
- [x] 1.2 Implement recursive key- and value-based removal or replacement of API keys, auth keys, node keys, cookies, authorization headers, credential-bearing URLs, and credential values before serialization.
- [x] 1.3 Add unit tests proving complete collected context retains target IPs, names, policy, and command output while unavailable sources are omitted and all representative forbidden values are absent.
- [x] 1.4 Add deterministic per-field and total context bounds, context metadata, and failure handling; test truncation and unusable-context fallback.

## 2. Provider Integration

- [x] 2.1 Build the canonical context after local/API collection and pass it through CLI orchestration to the Nebius configuration agent without changing local output or exit behavior.
- [x] 2.2 Replace the agent's narrow assessment prompt context with the canonical redacted context, retain redacted follow-up tool results, and include context-sensitive opaque cache-key input.
- [x] 2.3 Extend fixed-topic Tavily retrieval to append the canonical redacted context while retaining topic enums, official-domain allowlisting, timeout, result-limit, and no-retry constraints.
- [x] 2.4 Pass the existing canonical context to the agent's `official_guidance` tool and include its digest-derived opaque cache-key input without persisting context in cache values.

## 3. Safe Observability and Regression Tests

- [x] 3.1 Record only safe provider-context availability, field categories, bounded size/count metadata, and redaction count in debug traces; reject context values, digests, prompt content, and cache inputs.
- [x] 3.2 Add mocked Nebius and Tavily integration tests asserting each provider receives the required redacted diagnostic fields and never receives API/auth/node keys or credentials.
- [x] 3.3 Add regression tests for context-sensitive cache reuse, provider context-build failure fallback, Tavily official-domain filtering, and unchanged local-only behavior.

## 4. Verification

- [x] 4.1 Run the relevant unit tests and full default test suite without live Tailscale, Tavily, or Nebius credentials.
- [x] 4.2 Run formatter, linter, CLI help checks, `openspec validate share-diagnostic-context-with-providers --strict`, and `git diff --check`.
