## Why

The current connectivity workflow reports target probes as unreachable when the
local Tailscale client is inactive or disconnected, obscuring the immediate
cause. Users need the troubleshooter to establish local daemon and tailnet
readiness before it evaluates reachability to another device.

## What Changes

- Add a read-only local Tailscale preflight that inspects daemon availability,
  backend connection state, and current tailnet identity before peer probes.
- Render an explicit local-state result when Tailscale is unavailable,
  stopped, logged out, or otherwise not connected, and skip `tailscale ping`
  and TCP checks in those cases.
- Include the connected tailnet name in successful local output when the CLI
  provides it, without sending it to Nebius or external services.
- Preserve the existing target, TCP, JSON, and optional AI workflows only when
  the local Tailscale state establishes that peer checks can run.
- Do not start, log in to, reconfigure, or otherwise mutate Tailscale, and do
  not add root-cause diagnosis or external retrieval.

## Capabilities

### New Capabilities
- `tailscale-connection-state`: Collect and report local daemon, login, and
  tailnet-connection state as a prerequisite for connectivity checks.

### Modified Capabilities

None.

## Impact

- Adds a structured local-state collector and renderer integration before the
  existing probe workflow.
- Updates CLI output, JSON output, documentation, fixtures, and mocked tests.
- Uses only local `tailscale status --json` data; it requires no provider
  credentials and sends no preflight data externally.
