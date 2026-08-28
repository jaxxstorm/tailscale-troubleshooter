## 1. API Configuration and Evidence

- [x] 1.1 Add automatic read-only API collection with `--api-timeout` and `--api-max-calls` CLI options plus documented `TAILSCALE_API_KEY` setup; do not load the key before ready local preflight.
- [x] 1.2 Add typed investigation, API-error, sanitized-evidence, and configuration-conclusion models that preserve sources without secrets or raw policy data.
- [x] 1.3 Implement a read-only, timeout-bound Tailscale API client with no retries and named operations for source/target device resolution, ACL policy, and source/target posture evidence.
- [x] 1.4 Validate the active tailnet and source-target scope for every API operation; reject arbitrary endpoints, hosts, device references, and tool arguments.
- [x] 1.5 Transform API responses into minimum-necessary evidence records that exclude credentials, headers, raw policy, node keys, IPs, device names, user identifiers, and unrelated tailnet data.

## 2. Bounded Configuration Agent

- [x] 2.1 Add `--agent-max-turns` and enforce bounded agent turns and API calls with safe defaults.
- [x] 2.2 Expose only allowlisted configuration tools to the Nebius model and append every sanitized tool result to the same agent conversation state.
- [x] 2.3 Reject unknown, duplicate, or out-of-scope tool calls without making API requests, then force a final conclusion when the model completes or a limit is reached.
- [x] 2.4 Render an evidence-sourced configuration conclusion with observations, candidate causes, confidence, unresolved checks, and safe non-mutating next steps; keep the local connectivity verdict authoritative.

## 3. CLI and Documentation

- [x] 3.1 Gate automatic API collection on ready local preflight and gate Nebius configuration evaluation on `--allow-ai`; preserve useful local-only and API-only output.
- [x] 3.2 Add configuration-assessment fields to human and JSON output without exposing raw API data or secrets.
- [x] 3.3 Update `--help`, README, `.env.example`, and API-key guidance with explicit consent, least-required read permissions, bounded limits, and no-mutation guarantees.

## 4. Tests and Verification

- [x] 4.1 Add synthetic, sanitized fixtures and mocked unit tests for device, ACL, posture, authentication, authorization, rate-limit, timeout, malformed-response, and redaction paths.
- [x] 4.2 Add mocked multi-turn agent tests covering retained prior evidence, valid follow-up calls, invalid/duplicate calls, call and turn limits, conclusive output, and inconclusive fallback.
- [x] 4.3 Verify non-ready local preflight prevents API and Nebius access; verify Tavily remains unused.
- [x] 4.4 Add a separate credential-gated, read-only Tailscale API integration-test marker excluded from the default suite; do not require a live target device.
- [x] 4.5 Run formatting, linting, the default mocked suite, both CLI help forms, and strict OpenSpec validation without API or provider credentials.

## 5. Automatic API Collection

- [x] 5.1 Remove `--allow-api` and collect read-only API evidence automatically after ready local preflight; preserve no-key and API-failure warnings.
- [x] 5.2 Update tests and user documentation for automatic API collection while retaining explicit Nebius consent.

## 6. ACL Response Format

- [x] 6.1 Request JSON ACL responses with `Accept: application/json` and add regression coverage for the negotiated response format.

## 7. Nebius Authentication Feedback

- [x] 7.1 Render an actionable sanitized warning when Nebius rejects `NEBIUS_API_KEY`, and add regression coverage.

## 8. Current Nebius Endpoint

- [x] 8.1 Send Nebius requests to the current Token Factory endpoint and verify the configured model factory receives that endpoint.

## 9. Available Nebius Model

- [x] 9.1 Use a Token Factory model available to the configured account as the default and update user-facing model guidance.

## 10. Nebius Request Timeout

- [x] 10.1 Increase the default Nebius request timeout to 30 seconds so the supported default model can complete bounded agent turns.

## 11. Low-Latency Nebius Model

- [x] 11.1 Use `deepseek-ai/DeepSeek-V4-Flash` as the default Token Factory model because it completes the bounded configuration-agent loop within the request timeout.
