# Tailscale Troubleshooter

A local CLI foundation for diagnosing connectivity between Tailscale devices.

## Requirements

- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/)

## Connectivity Check

Ask a question containing one Tailscale IP address, short device name, or exact
MagicDNS fully qualified device name. Add a port explicitly when you want a TCP
check:

```console
uv run tailscale-troubleshooter "why can't I access 100.64.0.10 on port 8080"
uv run tailscale-troubleshooter "can I reach kratos on port 8080"
uv run tailscale-troubleshooter "can I reach kratos.example-tailnet.ts.net on port 8080"
uv run run_troubleshooter.py "can I access https://100.64.0.10"
```

The CLI runs one read-only `tailscale ping` and, when a port is supplied, one
TCP socket check. Before either probe, it verifies that the local Tailscale
daemon is connected. It reports whether those checks established connectivity;
it does not diagnose the cause of a failure or change Tailscale configuration.
Device names resolve only from the local `tailscale status --json` snapshot. The
CLI does not use system or public DNS, and an unknown or ambiguous device name
runs no target probe or provider request.

Use `--help` for all options, including `--port`, `--timeout`, and `--json`.
Use `--tailnet <name>` to require a specific local tailnet before
the target probes run.

## Reading Results

Normal human output starts with a plain-language answer to the requested
connection, then explains only the supported evidence that may matter. When the
local policy evaluator finds no supported rule for the requested flow, it calls
that a likely policy issue, not a confirmed root cause. Any displayed ACL or
grant fragment is a **review-required, non-applied** suggestion for a tailnet
policy administrator.

Use `--debug` for the technical probe, configuration, provider-trace, and cache
details. `--json` retains the machine-readable result schema.

The diagnosis weighs the local Tailscale and TCP checks alongside target identity,
peer authorization or node-key state, policy, routes, and host service/firewall
evidence. A failed ACL subset check is only one candidate: it is not presented
as the cause when the local probe or device evidence points more directly to a
peer key, authorization, or missing-device problem.

## Provider Debug Tracing

Use `--debug` or set `TAILSCALE_TROUBLESHOOTER_DEBUG=1` to inspect the bounded
Tavily and Nebius provider workflow. Human-readable trace lines are written to
stderr; `--json` adds a `debug_trace` field while leaving normal JSON unchanged
when debug is off. Enabling debug alone does not load credentials or construct a
provider client.

The trace records eligibility and skip reasons, cache state, model/tool metadata,
provider failure categories, and invocation durations. It never includes API
keys, headers, raw policy, proposed fragments, selectors, prompts, tool
arguments, raw provider payloads, or command output. Any provider response
excerpt is redacted and limited to 600 characters.

While debug is enabled, validated Tavily sources and a first-turn, structured
Nebius final response can be reused for 15 minutes from the private local cache
at `$XDG_CACHE_HOME/tailscale-troubleshooter`, `~/.cache/tailscale-troubleshooter`,
or `~/Library/Caches/tailscale-troubleshooter` on macOS. Cache keys are opaque
SHA-256 values, entries use restrictive permissions, failed cache operations are
ignored, and the cache retains at most 50 entries. Tool turns and unvalidated
provider responses are never cached.

## Interactive Assessment Progress

When human output is attached to an interactive terminal, the CLI displays a
small set of safe milestones while it collects configuration evidence, checks
local policy, retrieves eligible official documentation, and evaluates it with
Nebius. After an agent tool round, compatible Nebius models can stream the final
assessment text as it arrives.

Progress and streamed text are suppressed for `--json` and redirected output so
those modes retain one final document or result. The live display never includes
tool arguments or results, credentials, raw policy, policy fragments, selectors,
or command output. Press `Ctrl-C` to stop an interactive assessment; it exits
with status 130 and does not start another agent turn.

## Optional Configuration Evaluation

Read-only tailnet configuration evaluation runs automatically after ready local
preflight when a least-privileged Tailscale API key is available. It does not
alter ACLs, devices, posture, or tailnet configuration:

```console
export TAILSCALE_API_KEY="..."
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443"
```

When `NEBIUS_API_KEY` is configured, the CLI automatically lets the Nebius model
make bounded follow-up calls over sanitized device, ACL, and posture evidence.
The defaults permit at most six API calls and four agent turns; adjust them with
`--api-max-calls` and `--agent-max-turns`. API and agent access are skipped when
local Tailscale preflight is not ready.

## ACL Documentation Guidance

When bounded configuration assessment needs documentation, the configured model
can select one fixed official Tailscale topic: peer authorization/node keys,
ACLs and grants, routing, or host firewall/service guidance. If `TAVILY_API_KEY`
is configured, the CLI retrieves up to three official sources for that topic. It
sends Tavily only a fixed documentation query, never target addresses, device
names, raw ACL policy, command output, or credentials. Citations support a
candidate diagnosis; they do not prove a cause or change tailnet configuration.

```console
export TAVILY_API_KEY="..."
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443"
```

Use `--tavily-timeout` and `--tavily-max-results` to bound retrieval. Missing
credentials and Tavily failures leave the local and API results intact.

When both devices resolve, the CLI also evaluates a conservative local subset of
ACL `accept` rules and direct grants. If that subset has no matching allow and
the device selectors are unambiguous, it renders a requested-port-only JSON rule
fragment as a **review-required, non-applied** policy candidate. Unsupported or
ambiguous policy constructs remain inconclusive; raw policy, device selectors,
and the proposed fragment never leave the process.

## Automatic AI Assessment

The local result is authoritative and needs no provider credentials. When a
Nebius API key is configured, the CLI automatically requests an additional
configuration assessment after ready preflight and initial API evidence:

```console
export NEBIUS_API_KEY="..."
export NEBIUS_MODEL="deepseek-ai/DeepSeek-V4-Flash" # optional
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443"
```

Alternatively, copy `.env.example` to `.env` and set the same values. The CLI
loads Tailscale and Nebius settings only after ready local preflight and API
evidence are available. It uses a 30-second Nebius request timeout by default;
override it with `--ai-timeout`. It never sends target IPs, ports, raw command
output, or secrets to Nebius. Nebius requests use the current Token Factory API
endpoint: `https://api.tokenfactory.nebius.com/v1/`.

## Current Scope

Tavily GitHub issue research is not implemented yet. The configured Nebius
integration receives only sanitized configuration evidence and validated official
documentation context; it cannot change the local connectivity verdict.

## Development

```console
uv run ruff format .
uv run pytest
```

Both commands run locally and do not require provider credentials.
