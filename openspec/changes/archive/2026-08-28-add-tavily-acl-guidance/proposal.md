## Why

When local probes and configuration evidence indicate that ACLs or grants may
block a requested connection, the CLI currently stops at an inconclusive
assessment. Operators need current, authoritative documentation and safe,
source-linked next steps to investigate the policy without the tool mutating a
tailnet or inventing a policy change.

## What Changes

- Add automatic, bounded Tavily retrieval of official Tailscale ACL and grants
  documentation when `TAVILY_API_KEY` is configured and API-backed evidence
  identifies an ACL-related configuration candidate.
- Render sanitized source citations and actionable, non-mutating ACL or grant
  guidance separately from observed local and API evidence.
- Surface deterministic device-inventory findings, such as a requested target
  absent from the active tailnet, before suggesting an ACL or grant review.
- Let the authorized Nebius assessment correlate sanitized evidence with
  retrieved official sources, while preserving uncertainty and never treating
  model output as authoritative policy analysis.
- Keep runs without a Tavily key offline from retrieval, and keep GitHub
  retrieval out of this initial ACL-focused change.

## Capabilities

### New Capabilities
- `tavily-acl-remediation-guidance`: Retrieves and renders bounded official
  Tailscale ACL and grants documentation for supported configuration evidence.

### Modified Capabilities
- `ai-service-wireframes`: Replace the inert Tavily contract with explicit
  consent, redaction, bounded retrieval, and provider-failure behavior.
- `local-connectivity-evaluation`: Permit source-backed, non-mutating ACL and
  grant guidance after API-backed configuration evidence, while retaining the
  local connectivity verdict as authoritative.

## Impact

- Affects CLI consent and output, configuration assessment rendering, provider
  services, environment documentation, and tests.
- Adds runtime Tavily usage through `TAVILY_API_KEY`; only sanitized evidence
  and a tightly scoped documentation query may leave the process after ready
  local and API evidence.
- Does not change Tailscale policy, device state, local probe behavior, or exit
  status semantics.
