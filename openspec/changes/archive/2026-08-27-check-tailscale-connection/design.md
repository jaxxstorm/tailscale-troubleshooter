## Context

The local connectivity workflow currently interprets a failed `tailscale ping`
as a target reachability failure even when the local daemon is stopped or the
client is logged out. This change adds a local preflight so the tool can state
whether target probing is meaningful before it attempts a peer or TCP check.

## Goals / Non-Goals

**Goals:**

- Inspect the local Tailscale daemon, backend state, and tailnet identity before
  target-specific checks.
- Stop target probes and AI evaluation when local Tailscale is unavailable,
  inactive, logged out, or connected to a user-specified unexpected tailnet.
- Render concise human and JSON local-state evidence with actionable next steps
  that do not mutate the user's system.
- Keep the collector testable with mocked command execution and sanitized JSON
  fixtures.

**Non-Goals:**

- Starting the daemon, logging in, switching tailnets, or otherwise changing
  Tailscale configuration.
- Diagnosing why the daemon is inactive, why login failed, or why a tailnet
  mismatch exists.
- Collecting peer, route, DNS, ACL, or network-path diagnostics when the
  preflight is not ready.
- Sending local state, tailnet identity, or target data to Nebius or Tavily.

## Decisions

### Use one bounded `tailscale status --json` command

The preflight will invoke `tailscale status --json` with an argument list, no
shell, and a short timeout. It will classify a missing executable, timeout,
nonzero exit, invalid JSON, non-`Running` backend state, and a ready state.
Only structured fields required for the result are retained; raw command output
is not rendered or sent externally.

`tailscale status` text output was rejected because it is intended for humans
and changes more readily than the JSON contract. Calling multiple Tailscale
commands was rejected because a single state snapshot is sufficient to decide
whether target probes can begin.

### Make expected tailnet validation explicit

When status reports a tailnet name, the CLI will render it locally. An optional
`--tailnet` argument lets a user require a specific tailnet name; a mismatch is
not ready and skips target probes. Without that option, the tool reports the
observed tailnet but cannot infer which tailnet the user intended.

Exact matching avoids hidden assumptions about tailnet naming and does not send
the name to external services. The option is not required because many users
only need to establish that they are connected to any tailnet.

### Gate the existing workflow on preflight readiness

The CLI runs preflight after input validation and before `tailscale ping`, TCP,
dotenv loading, or Nebius evaluation. A non-ready result is rendered as the
local verdict and exits with status 1. A ready result is attached to the normal
connectivity evaluation and preserves the existing exit code behavior.

This makes local state authoritative and prevents an inactive local client from
being represented as evidence about the target device. Invalid user input
continues to exit with status 2 before any local command runs.

## Risks / Trade-offs

- [A state snapshot can become stale before the peer probe runs] -> Keep the
  preflight immediately before target probes and report it as an observation,
  not a guarantee.
- [Tailnet name formats can vary across Tailscale versions] -> Treat the name as
  optional display data and classify a requested comparison as indeterminate if
  the CLI does not provide one.
- [The status JSON contract may change] -> Validate only required fields and
  classify malformed or missing state as indeterminate rather than crashing.
- [Users may expect automatic recovery] -> Provide a safe next-step message and
  explicitly state that the tool did not alter Tailscale.

## Migration Plan

1. Add typed local-state result models and the bounded status collector.
2. Gate the CLI workflow and render local-state results in human and JSON modes.
3. Add `--tailnet` help, documentation, synthetic fixtures, and mocked tests.
4. Verify inactive, logged-out, mismatch, ready, and collector-error behavior
   without a real tailnet or provider credentials.

Rollback removes the gate and restores direct target probing; no configuration
or persisted state is migrated.

## Open Questions

None.
