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

## Optional AI Summary

The local result is authoritative and needs no provider credentials. To request
an additional Nebius evidence summary, explicitly opt in:

```console
export NEBIUS_API_KEY="..."
export NEBIUS_MODEL="meta-llama/Llama-3.3-70B-Instruct-fast" # optional
uv run tailscale-troubleshooter "can I access 100.64.0.10 on port 443" --allow-ai --ai-timeout 10
```

Alternatively, copy `.env.example` to `.env` and set the same values. The CLI
uses a 10-second Nebius request timeout by default; override it with
`--ai-timeout`. It loads `.env` only with `--allow-ai`; it never sends target
IPs, ports, raw command output, or secrets to Nebius.

## Current Scope

Tavily retrieval, GitHub issue research, and root-cause diagnosis are not
implemented yet. The optional Nebius integration summarizes only sanitized
local probe status and cannot change the local verdict.

## Development

```console
uv run ruff format .
uv run pytest
```

Both commands run locally and do not require provider credentials.
