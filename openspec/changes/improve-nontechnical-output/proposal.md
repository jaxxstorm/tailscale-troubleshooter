## Why

The default human output exposes raw probe and policy evidence before explaining
what it means. Non-technical operators need a short, evidence-backed answer
that states whether connectivity works, why it does not when a supported cause
is known, and the safest next step.

## What Changes

- Replace the non-debug human result with a conversational summary that names
  the requested device and connection type, then clearly states the observed
  connectivity outcome.
- Translate supported high-confidence configuration evidence, especially a
  missing ACL or direct grant, into plain language and present any local policy
  candidate as review-required, never applied.
- Present uncertainty and unavailable evidence as clear next checks rather than
  claiming a root cause.
- Preserve the current technical detail in `--debug` and the existing JSON
  schema for machine consumers.
- Keep local probes authoritative; Nebius and Tavily material may supplement
  guidance but cannot turn a hypothesis into a confirmed cause.

## Capabilities

### New Capabilities
- `plain-language-connectivity-guidance`: Evidence-backed conversational human
  summaries and safe remediation guidance for non-debug CLI output.

### Modified Capabilities
- `local-connectivity-evaluation`: Distinguish the human-friendly default
  rendering from technical debug and JSON representations.
- `acl-policy-change-suggestions`: Explain supported missing-policy findings and
  review-required ACL/grant candidates in plain language.
- `cli-bootstrap`: Define the default human output as a non-technical guided
  result while preserving option and JSON behavior.

## Impact

- Affects human rendering and orchestration in `src/tailscale_troubleshooter`.
- Adds deterministic rendering tests for established, failed, supported-policy,
  and uncertain outcomes.
- Does not add provider calls, credentials, policy writes, or Tailscale commands.
