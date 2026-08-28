## Why

The current configuration assessment privileges ACL evidence and does not give
Nebius the sanitized outcome of the local Tailscale probes. It can therefore
recommend policy changes when the available evidence instead points to an
expired node key, missing device, routing, or host firewall problem.

## What Changes

- Make sanitized local connectivity probe facts available to the bounded Nebius
  agent and require its conclusion to weigh them with API and policy evidence.
- Expand the agent's investigation scope to node authorization/key state, target
  identity, ACLs/grants, routes, and local or remote service/firewall hypotheses.
- Let the model choose relevant bounded follow-up evidence and official Tavily
  research from the full evidence context, rather than following a fixed ACL
  decision tree.
- Require evidence-linked diagnoses to distinguish observed facts, supported
  candidates, and unresolved checks; neither an ACL candidate nor node-key state
  may be presented as a universal explanation.
- Preserve read-only boundaries, provider redaction, local verdict authority,
  provider limits, and the existing non-provider fallback.

## Capabilities

### New Capabilities
- `evidence-driven-connectivity-diagnosis`: Bounded multi-hypothesis diagnosis
  that correlates sanitized probe, tailnet, policy, and documentation evidence.

### Modified Capabilities
- `ai-service-wireframes`: Give the bounded Nebius agent sanitized local probe
  facts and broader evidence-selection/reasoning requirements.
- `tavily-acl-remediation-guidance`: Permit bounded official documentation
  research for relevant supported non-ACL configuration and host-firewall
  hypotheses without sending private diagnostic data.
- `plain-language-connectivity-guidance`: Render the highest-confidence
  evidence-backed diagnosis without overemphasizing ACL candidates.

## Impact

- Affects configuration evidence contracts, Nebius prompt/tool orchestration,
  Tavily retrieval scoping, and human guidance rendering.
- Adds mocked scenarios for expired/unauthorized devices, missing targets,
  policy candidates, and local/remote firewall or service hypotheses.
- Does not add policy mutation, arbitrary provider tools, raw command-output
  sharing, or unbounded web search.
