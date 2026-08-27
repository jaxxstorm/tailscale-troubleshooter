## Why

Users need a quick, bounded answer to whether the local device can reach a
specified Tailscale peer and TCP service before deeper troubleshooting begins.
The existing readiness CLI has no input or diagnostics, so it cannot turn a
connectivity question into observable local evidence or a concise summary.

## What Changes

- Accept a natural-language connectivity question through the Typer CLI,
  including the `uv run run_troubleshooter.py "..."` convenience workflow.
- Extract a target Tailscale IP address and an optional TCP port; run
  `tailscale ping` for the target and perform a bounded TCP socket probe only
  when a port is explicitly supplied or derived from a URL.
- Render a deterministic local summary that identifies the requested target and
  port, the checks run, and whether each check established reachability.
- Add optional, explicit-opt-in Nebius Token Factory evaluation of sanitized
  local check results using a configurable fast, budget-oriented model. The
  evaluation summarizes evidence and does not diagnose root cause or retrieve
  web content.
- Load `NEBIUS_API_KEY` and optional model configuration from the environment
  or `.env` only when AI evaluation is requested; document those variables in
  CLI help for new users.
- Do not add ACL, DNS, routing, NAT, firewall, exit-node, or GitHub-issue
  diagnosis, automated remediation, Tavily retrieval, or external network
  probes other than the requested target socket check.

## Capabilities

### New Capabilities
- `local-connectivity-evaluation`: Run bounded local Tailscale and optional
  TCP checks for a requested device, then report evidence-based reachability.

### Modified Capabilities
- `cli-bootstrap`: Replace the no-input readiness-only command with a safe
  connectivity-question interface and environment-variable guidance in help.
- `ai-service-wireframes`: Add an explicit-opt-in concrete Nebius evaluation
  path while retaining inert Tavily behavior and provider-free imports until
  requested.

## Impact

- Updates the CLI package, non-conflicting root execution shim, user
  documentation, and tests.
- Adds read-only local process execution for `tailscale ping`, a timeout-bound
  TCP socket connection, `.env` loading when AI is enabled, and optional
  outbound Nebius API requests.
- Requires a configured `NEBIUS_API_KEY` only for `--allow-ai`; no Tavily key
  or real tailnet is required for default tests.
