## Context

The repository has no Python application yet. This change establishes the
smallest runnable foundation for a future Tailscale connectivity troubleshooter
without collecting diagnostics, reading credentials, or making network calls.
The reference agent establishes the intended dependency family: Typer and Rich
for the command line, plus LangChain, Tavily, and Nebius for later
AI-assisted research.

## Goals / Non-Goals

**Goals:**

- Make the project runnable with `uv run tailscale-troubleshooter` on Python
  3.11 or later.
- Provide a stable package and CLI entry-point boundary with a deterministic
  readiness message and successful exit status.
- Declare the future LangChain, Tavily, and Nebius dependencies.
- Define typed, dependency-free interfaces for future retrieval and model
  creation so later changes can add adapters without restructuring the CLI.
- Make the initial command and wireframes testable without a tailnet,
  credentials, or network access.

**Non-Goals:**

- Collecting or parsing Tailscale state, logs, or command output.
- Accepting a troubleshooting question, device identifiers, or diagnostic
  options.
- Loading `.env`, validating API keys, constructing LangChain objects, or
  calling Tavily, Nebius, or Tailscale.
- Producing a diagnosis, documentation remediation, GitHub search, JSON
  diagnosis output, consent prompts, retries, or timeouts.

## Decisions

### Use a PEP 621 `pyproject.toml` managed by uv

The project will use `pyproject.toml` with a Python `>=3.11` requirement,
declared runtime dependencies, and a console-script entry point. `uv` is the
supported execution path and resolves the lockfile during installation.

This is preferred to a standalone PEP 723 script because the project needs a
package, tests, and extendable integration boundaries. A requirements file was
rejected because it does not define a console entry point or project metadata.

### Keep the initial command intentionally inert

The console script will delegate to a Typer application. Invoking it without
arguments will render a concise Rich readiness message and exit with code 0.
Typer will provide standard `--help` behavior; diagnostic flags, positional
arguments, interactive prompts, and JSON output are intentionally absent.

This ensures a first run demonstrates that uv and the CLI are installed while
guaranteeing that no local or external data is accessed. Starting with the
reference agent's free-form question command was rejected because it would
imply functionality and credential requirements that this change does not add.

### Separate future service contracts from adapters

A dedicated integration module will declare typed contracts for Tavily retrieval
and Nebius-hosted LangChain model creation, plus small value types needed to
exchange results. The contracts will expose no concrete service client, perform
no environment access, and make no network request at import time or during the
readiness command.

This is preferred to adding partially configured `TavilySearch` and
`ChatNebius` instances because those would blur the safety boundary and make
the initial command dependent on credentials or provider behavior. Concrete
adapters, redaction, consent, query construction, timeouts, and error handling
belong to later specifications.

### Test behavior at the public boundary

Tests will invoke the Typer application through its CLI test runner and import
the wireframe module. They will verify the readiness output, exit status, and
that the contracts can be referenced without configured credentials. No test
will require a real tailnet or live provider.

## Risks / Trade-offs

- [Declared AI dependencies increase the first uv resolution/install size] →
  Keep the initial runtime path free of service imports and document that no
  credentials are needed for the readiness command.
- [Placeholder contracts may need adjustment when real diagnostic data shapes
  are defined] → Keep them narrow and service-focused; introduce diagnostic
  domain models in a later change.
- [Users may expect the command to troubleshoot immediately] → Make the
  readiness message explicitly state that diagnostics are not implemented yet.
- [No JSON output exists in this change] → Define JSON output with the first
  diagnostic command rather than publishing a premature schema.

## Migration Plan

1. Add the project metadata, package skeleton, CLI entry point, wireframe
   module, documentation, and tests.
2. Run the CLI through uv and the default test suite without credentials.
3. Future changes add diagnostic arguments and concrete integrations behind
   the established contracts.

Rollback is removal of the new scaffold because no existing application API,
data, configuration, or runtime behavior is being migrated.

## Open Questions

- The command name and initial readiness wording will be finalized in the
  implementation artifacts; neither affects future diagnostic behavior.
- The first diagnostic change will define the exact sanitized evidence and
  retrieval result schemas before concrete Tavily and Nebius adapters exist.
