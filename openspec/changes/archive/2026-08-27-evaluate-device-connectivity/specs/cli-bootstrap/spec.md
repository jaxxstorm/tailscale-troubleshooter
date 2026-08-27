## MODIFIED Requirements

### Requirement: Safe initial readiness command
The console command SHALL accept a natural-language connectivity question and
optional connectivity-check options. When invoked with a valid question, it
SHALL run the bounded local connectivity workflow. It SHALL not collect
diagnostics beyond the specified target probes or make an external request
unless AI evaluation is explicitly enabled.

#### Scenario: Run a connectivity question
- **WHEN** a user invokes the console command with a connectivity question containing one target
- **THEN** the CLI SHALL execute the local connectivity workflow for that target

#### Scenario: Invoke without a question
- **WHEN** a user invokes the console command without a question
- **THEN** the CLI SHALL display usage guidance and exit without running a probe

### Requirement: Standard command help
The console command SHALL expose standard help output through the CLI framework
and SHALL document the question argument, `--port`, `--timeout`, `--json`,
`--allow-ai`, `--model`, and `--ai-timeout` options. It SHALL include new-user
setup guidance for `NEBIUS_API_KEY` and optional `NEBIUS_MODEL`, the default
model and AI timeout, an `export` example, and the supported `.env` alternative.

#### Scenario: Request command help
- **WHEN** a user invokes the console command with `--help`
- **THEN** the CLI SHALL display option and environment-variable guidance without requiring credentials, contacting external services, or running probes

### Requirement: Direct uv script invocation
The repository SHALL provide a root-level `run_troubleshooter.py` shim that
delegates to the same Typer application as the console command. The shim name
MUST NOT shadow the `tailscale_troubleshooter` package.

#### Scenario: Run the requested script form
- **WHEN** a user runs `uv run run_troubleshooter.py "why can't I access 100.64.0.10 on port 80"`
- **THEN** the shim SHALL invoke the same connectivity-question workflow as the console command
