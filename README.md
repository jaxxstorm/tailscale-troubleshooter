# Tailscale Troubleshooter

A local CLI foundation for diagnosing connectivity between Tailscale devices.

## Requirements

- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/)

## Connectivity Check

Ask a question containing one IP address. Add a port explicitly when you want a
TCP check:

```console
uv run tailscale-troubleshooter "why can't I access 100.64.0.10 on port 8080"
uv run run_troubleshooter.py "can I access https://100.64.0.10"
```

The CLI runs one read-only `tailscale ping` and, when a port is supplied, one
TCP socket check. Before either probe, it verifies that the local Tailscale
daemon is connected. It reports whether those checks established connectivity;
it does not diagnose the cause of a failure or change Tailscale configuration.

Use `--help` for all options, including `--port`, `--timeout`, `--json`, and
`--allow-ai`. Use `--tailnet <name>` to require a specific local tailnet before
the target probes run.

## Optional Configuration Evaluation

Read-only tailnet configuration evaluation runs automatically after ready local
preflight when a least-privileged Tailscale API key is available. It does not
alter ACLs, devices, posture, or tailnet configuration:

```console
export TAILSCALE_API_KEY="..."
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443"
```

Add `--allow-ai` to let the configured Nebius model make bounded follow-up calls
over sanitized device, ACL, and posture evidence. The defaults permit at most
six API calls and four agent turns; adjust them with `--api-max-calls` and
`--agent-max-turns`. API and agent access are skipped when local Tailscale
preflight is not ready.

## ACL Documentation Guidance

When a request is not established and read-only API evidence includes an ACL
policy, the CLI automatically retrieves up to three official Tailscale ACL and
grants documentation sources if `TAVILY_API_KEY` is configured. It sends Tavily
only a fixed documentation query, never target addresses, device names, raw ACL
policy, command output, or credentials. The resulting citations and candidate
guidance do not prove an ACL denial or change tailnet configuration.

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

## Optional AI Summary

The local result is authoritative and needs no provider credentials. To request
an additional Nebius configuration assessment, explicitly opt in to AI
evaluation:

```console
export NEBIUS_API_KEY="..."
export NEBIUS_MODEL="deepseek-ai/DeepSeek-V4-Flash" # optional
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443" --allow-ai
```

Alternatively, copy `.env.example` to `.env` and set the same values. The CLI
loads Tailscale API settings only after ready local preflight and Nebius settings
only with `--allow-ai`. It uses a 30-second Nebius request timeout by default;
override it with `--ai-timeout`. It never sends target IPs, ports, raw command
output, or secrets to Nebius. Nebius requests use the current Token Factory API
endpoint: `https://api.tokenfactory.nebius.com/v1/`.

## Current Scope

Tavily GitHub issue research is not implemented yet. The optional Nebius
integration receives only sanitized configuration evidence and validated official
documentation context; it cannot change the local connectivity verdict.

## Development

```console
uv run ruff format .
uv run pytest
```

Both commands run locally and do not require provider credentials.
