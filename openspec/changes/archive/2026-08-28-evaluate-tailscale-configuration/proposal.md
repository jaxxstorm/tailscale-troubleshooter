## Why

Local probes establish whether connectivity works, but cannot determine whether
a failed path is explained by tailnet configuration. Administrators need an
evidence-based way to inspect the source and target devices, ACL policy, and
posture requirements before escalating a connectivity problem.

## What Changes

- Add automatic, read-only Tailscale API access after ready local preflight,
  using a runtime API key to resolve source and target devices, relevant posture
  evidence, and ACL configuration for the active tailnet.
- Add a bounded Nebius agent loop that receives sanitized accumulated evidence,
  chooses from an allowlisted set of API tools, and carries prior tool responses
  into later decisions until it reaches a conclusion or an investigation limit.
- Render a sourced, confidence-labelled configuration conclusion that separates
  observed API evidence, candidate configuration causes, unresolved checks, and
  safe next steps.
- Require explicit consent for Nebius evaluation; never expose API keys, auth
  headers, node keys, raw policy data, or unnecessary device metadata in output
  or model prompts.
- Do not modify ACLs, device posture, tailnet configuration, or device state;
  do not use Tavily or GitHub research in this change.

## Capabilities

### New Capabilities
- `tailscale-api-configuration-evaluation`: Read-only, scoped Tailscale API
  collection for device identity, posture, and ACL evidence.

### Modified Capabilities
- `local-connectivity-evaluation`: Extend the local connectivity result with an
  optional configuration-evaluation conclusion after local preflight and probes.
- `ai-service-wireframes`: Replace the single Nebius evidence summary with a
  bounded, stateful agent loop over allowlisted configuration tools.

## Impact

- Adds an HTTP client dependency or standard-library transport, API credential
  configuration, consent flags, structured evidence models, and agent tooling.
- Updates the CLI, JSON and human output, documentation, mocked API fixtures,
  and offline agent-loop tests.
- Sends redacted, minimum-necessary evidence to Nebius only after opt-in; API
  requests are authenticated but read-only and scoped to the current tailnet.
