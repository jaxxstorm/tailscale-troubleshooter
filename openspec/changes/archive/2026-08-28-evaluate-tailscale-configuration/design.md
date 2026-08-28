## Context

The CLI now determines local Tailscale readiness and basic peer/TCP reachability.
It cannot inspect the tailnet policy that governs source-to-target access. This
change adds explicitly authorized, read-only Tailscale API collection and a
stateful Nebius investigation loop that can request additional bounded evidence
before it concludes.

## Goals / Non-Goals

**Goals:**

- Use the Tailscale API to resolve the local source and requested target device,
  their posture evidence, and the tailnet ACL policy.
- Allow the model to choose follow-up API calls from a narrow allowlist while
  retaining prior sanitized tool results in its conversation state.
- Produce a conclusive configuration assessment when evidence supports one, or
  an explicit inconclusive conclusion with missing evidence when it does not.
- Preserve a useful local-only result when API or AI consent, credentials, or
  services are unavailable.

**Non-Goals:**

- Modifying devices, ACLs, posture attributes, users, routes, or tailnet state.
- Arbitrary Tailscale API requests, arbitrary URLs, or user-supplied API paths.
- Sending API keys, auth headers, raw ACL documents, node keys, device names,
  IP addresses, or raw API responses to Nebius.
- Tavily retrieval, GitHub research, or general product-bug investigation.

## Decisions

### Collect API evidence automatically and require AI consent

After ready local preflight, the CLI automatically attempts read-only Tailscale
API collection. `TAILSCALE_API_KEY` is loaded from the environment or `.env`
only at that point. `--allow-ai` remains required for Nebius evaluation;
`NEBIUS_API_KEY` is loaded only for the agent. `--api-timeout`,
`--api-max-calls`, and `--agent-max-turns` are bounded options with safe defaults.

This enables useful configuration evidence by default while retaining explicit
consent before any data is transmitted to a model. A combined API-and-AI flag
was rejected because users may want local API evidence without model evaluation.

### Constrain API collection to named read-only tools

The API client exposes only: resolve source device, resolve target device, read
ACL policy, and read source or target posture evidence. Each operation is mapped
to a documented read-only Tailscale API endpoint; request construction always
uses the tailnet derived from local preflight or the validated `--tailnet`
selection. Tool arguments cannot introduce an endpoint, host, device identifier,
or tailnet outside the current investigation.

The agent sees tool schemas, not a generic HTTP client. Responses are transformed
into minimal evidence records before being added to agent history. A generic API
tool was rejected because it could expose unnecessary configuration data and
cannot be meaningfully tested for least privilege.

### Run a bounded stateful agent loop

After initial local and API evidence is available, the model can issue one or
more allowlisted tool calls. The orchestrator appends each sanitized tool result
to the same conversation state before invoking the next turn, rejects duplicate
or invalid calls, and stops at configured API-call or turn limits. It then asks
the model for a final structured conclusion; if the agent cannot conclude, the
renderer reports the evidence and unresolved checks rather than fabricating a
cause.

The final conclusion includes observed evidence, candidate configuration causes,
confidence, unresolved checks, and safe next steps. Tool output never determines
the verdict by itself, and the model cannot claim a policy denial unless the
retrieved policy and device/posture evidence support it.

### Keep API and model failures non-destructive

API calls use short request timeouts, no retries by default, and structured
authentication, authorization, rate-limit, transport, and invalid-response
errors. API or model failures are rendered as warnings alongside local evidence.
The existing local connectivity exit result remains authoritative; configuration
evaluation adds evidence but does not change a successful local connectivity
result into a failure.

## Risks / Trade-offs

- [ACL evaluation is semantically complex] -> Present policy and posture
  evidence to the model, require uncertainty and source attribution, and defer
  definitive policy simulation until separately specified.
- [API tokens may be over-privileged] -> Document least-required read scopes,
  avoid logs, and make API collection explicitly opt-in.
- [An agent may waste calls or loop] -> Enforce turn/call limits, deduplicate
  calls, validate tool names, and always force a final conclusion.
- [Model output could leak evidence] -> Send only redacted evidence records and
  render no raw API response or secret.
- [API schema changes] -> Validate response shapes and surface an inconclusive
  result rather than failing the CLI.

## Migration Plan

1. Add API configuration, read-only client, sanitized evidence types, and
   fixture-driven API contract tests.
2. Add the allowlisted agent tools and bounded multi-turn orchestrator with
   mocked Nebius model responses.
3. Add CLI consent and limit options, rendered conclusions, help, and setup
   documentation.
4. Verify local-only, API-only, AI-assisted, limit, authentication, and failure
   paths without real credentials; keep any live API test opt-in.

Rollback removes the optional configuration evaluation path and leaves local
preflight and reachability behavior intact. No tailnet configuration or local
data is migrated.

## Open Questions

- Exact API-token scopes and endpoint response fields will be confirmed against
  the target tailnet's Tailscale API documentation during implementation.
