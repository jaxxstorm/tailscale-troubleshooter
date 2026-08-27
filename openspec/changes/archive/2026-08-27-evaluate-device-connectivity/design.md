## Context

The initial CLI only confirms that the package is runnable. This change adds a
single bounded workflow for a user who asks whether the local device can reach
a Tailscale IP and, when a port is known, its TCP service. The workflow needs
to make local evidence useful without prematurely attributing failures to ACLs,
DNS, routes, NAT, or Tailscale defects.

## Goals / Non-Goals

**Goals:**

- Accept a natural-language connectivity question with a Tailscale IP and an
  optional port or URL-derived port.
- Execute exactly one read-only `tailscale ping` and, when a port is available,
  one timeout-bound TCP socket connection.
- Render a deterministic finding that says whether each requested check
  established reachability and identifies any check that could not run.
- Offer a Nebius Token Factory summary only after `--allow-ai` is supplied and
  `NEBIUS_API_KEY` is present.
- Make subprocess, socket, parsing, rendering, and model evaluation testable
  through injected collaborators.

**Non-Goals:**

- Root-cause diagnosis or remediation for any failed check.
- Tailscale status, netcheck, ACL, DNS, routing, NAT, firewall, DERP, or
  exit-node analysis.
- Tavily retrieval, GitHub search, or any web request.
- Scanning ports, retries across targets, UDP checks, or automatic execution of
  netcat.
- Sending the target address, raw command output, or secrets to Nebius.

## Decisions

### Parse one explicit target and optional service port

The command accepts a quoted Typer positional question. A parser extracts one
IPv4 or IPv6 literal target and accepts a TCP port only from `--port`, an
explicit `port N` phrase, or an `http://` or `https://` URL. URL schemes map to
ports 80 and 443 respectively. If no port is available, the command runs only
the Tailscale ping and reports that TCP reachability was not evaluated.

This avoids assuming that a word such as "webserver" means HTTP rather than
HTTPS or a nonstandard port. Supplying a separate required host and port was
rejected because the requested natural-language invocation remains the primary
interface.

### Use direct, bounded local probes

The collector runs `tailscale ping` with a single probe and a short configurable
timeout through `subprocess` without a shell. A TCP probe uses
`socket.create_connection` with the same bounded timeout. Each collector
returns a structured result with `reachable`, `unreachable`, `indeterminate`,
or `not_run`, and a concise sanitized reason.

The design deliberately does not call netcat. Python's socket library is
portable, avoids a second external executable, and provides a testable timeout
boundary. A socket success establishes only that the local device reached the
target TCP listener; it does not prove application health.

### Keep local output authoritative

The renderer produces an evidence-first human summary and optional JSON result.
It identifies the target and port locally, lists the Tailscale and TCP outcomes,
and uses only the executed checks to conclude whether requested connectivity was
established. Exit status is 0 when every requested check is reachable, 1 when a
requested check is unreachable or indeterminate, and 2 for invalid input.

The model output is a separately labelled "AI evidence summary". It cannot
change the local verdict or exit status. JSON output includes the deterministic
result and, if present, the separately labelled model text.

### Make Nebius evaluation explicitly opt-in and minimized

`--allow-ai` is required before loading `.env`, reading `NEBIUS_API_KEY`,
importing `ChatNebius`, or making a provider request. The model defaults to
`meta-llama/Llama-3.3-70B-Instruct-fast`, the fast model shipped as the
installed Nebius integration default, and can be overridden by `--model` or
`NEBIUS_MODEL`. `--ai-timeout` defaults to 10 seconds and is passed to the
provider with retries disabled. The evaluation prompt receives only check names,
statuses, and sanitized reason categories; target addresses, ports, raw output,
and environment values remain local.

If AI evaluation is requested but unavailable, the command renders the local
result with an AI warning and retains the exit status derived from local probes.
This satisfies the explicit-consent requirement while retaining useful offline
behavior. Importing provider classes at module import time was rejected because
the default command must remain usable without provider configuration.

### Provide both package and requested script invocation

The canonical command remains `uv run tailscale-troubleshooter`. A minimal
root-level `run_troubleshooter.py` shim delegates to the same entry point so
`uv run run_troubleshooter.py "why can't I access ..."` behaves identically.
Its name intentionally differs from the package name so it cannot shadow package
imports from the repository root. The shim contains no business logic.

## Risks / Trade-offs

- [A successful Tailscale ping does not prove a TCP service is available] ->
  Run the socket probe only for an explicit or URL-derived port and label the
  checks separately.
- [A local socket failure can reflect service state rather than Tailscale]
  -> Report only that TCP reachability was not established and defer diagnosis.
- [Natural-language parsing can be ambiguous] -> Reject zero or multiple IP
  targets and conflicting ports with an actionable input error.
- [Provider unavailability can obscure local evidence] -> Make AI optional and
  keep local collection, rendering, and exit status independent of it.
- [Launching `tailscale ping` executes local software] -> Use an argument list,
  a single probe, a strict timeout, no shell, and no configuration mutation.

## Migration Plan

1. Add domain result types, parser, local collectors, renderer, and the Typer
   options while preserving the existing console entry point.
2. Add the non-conflicting root script shim, help text, `.env.example`, and documentation.
3. Add mocked unit tests for every outcome and an opt-in, credential-gated
   Nebius integration test outside the default suite.
4. Verify package and script invocation without a configured provider.

Rollback restores the prior readiness-only command and removes the script shim;
the change persists no connectivity data or Tailscale configuration.

## Open Questions

- The exact Token Factory model identifier should be confirmed against the
  account's available fast, low-cost models before implementation; `--model`
  and `NEBIUS_MODEL` provide an immediate override.
