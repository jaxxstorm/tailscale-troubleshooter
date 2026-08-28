## Why

Current ACL guidance identifies policy review as a candidate but cannot explain
whether the requested source-to-target TCP flow matches an allow rule or show a
specific, reviewable change. Operators need a deterministic, evidence-backed
policy recommendation when the active tailnet policy is insufficient, not a
generic link to ACL documentation.

## What Changes

- Add local policy-semantic evaluation for the resolved source device, target
  device, and requested protocol/port against the active ACL or grants policy.
- Produce a minimal, cited, non-mutating ACL or grant policy fragment when the
  evaluator can identify a missing allow path and derive safe selectors from
  available tailnet configuration.
- Distinguish confirmed matching allows, missing/insufficient policy candidates,
  unsupported policy constructs, and unresolved device identity conditions.
- Retain source citations and explain why a suggested fragment is a candidate
  requiring administrator review; never apply or automatically validate a policy
  change.

## Capabilities

### New Capabilities
- `acl-policy-change-suggestions`: Evaluates a requested flow against sanitized
  local policy/device evidence and renders a minimal, review-required ACL or
  grants change when supported.

### Modified Capabilities

- `local-connectivity-evaluation`: Render deterministic policy-analysis findings
  separately from the local connectivity verdict.

## Impact

- Affects Tailscale API evidence handling, configuration assessment data models,
  CLI human/JSON rendering, Tavily citations, and Nebius context.
- Keeps raw policy and device metadata local; only minimal public policy
  selectors required for the proposed fragment may be rendered, while Tavily and
  Nebius continue to receive redacted evidence and source material only.
- Does not mutate a tailnet, execute a policy update, or change connectivity
  probe exit statuses.
