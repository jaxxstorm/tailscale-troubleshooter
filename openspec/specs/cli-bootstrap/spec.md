## Purpose

Provide a safe, `uv`-runnable foundation for the Tailscale troubleshooter CLI.

## Requirements

### Requirement: uv-managed executable CLI
The project SHALL define Python project metadata compatible with `uv`, require
Python 3.11 or later, declare the reference LangChain, Tavily, Nebius, dotenv,
Rich, and Typer runtime dependencies, and expose a console command for the
Tailscale troubleshooter package.

#### Scenario: Run the installed command through uv
- **WHEN** a user runs `uv run tailscale-troubleshooter` in a supported Python environment
- **THEN** uv SHALL resolve the project and invoke the console command without requiring Tailscale, Tavily, or Nebius credentials

### Requirement: Safe initial readiness command
The console command SHALL accept a natural-language connectivity question and
optional connectivity-check options. When invoked with a valid question, it
SHALL run the bounded local connectivity workflow. It SHALL not collect
diagnostics beyond the specified target probes or make an external request
unless an eligible provider is configured. For interactive human output, it
SHALL render concise sanitized configuration-progress milestones and permitted
final assistant text while preserving the final local result. It SHALL suppress
live progress for `--json` and non-interactive output.

#### Scenario: Run a connectivity question
- **WHEN** a user invokes the console command with a connectivity question containing one target
- **THEN** the CLI SHALL execute the local connectivity workflow for that target

#### Scenario: Invoke without a question
- **WHEN** a user invokes the console command without a question
- **THEN** the CLI SHALL display usage guidance and exit without running a probe

#### Scenario: Interactive configuration assessment
- **WHEN** an interactive terminal runs a request that reaches configuration assessment
- **THEN** the CLI SHALL display concise sanitized milestones before the final result

#### Scenario: Machine-readable output
- **WHEN** a user supplies `--json`
- **THEN** the CLI SHALL emit one valid JSON document without live progress output

### Requirement: Standard command help
The console command SHALL expose standard help output through the CLI framework
and SHALL document the question argument, `--port`, `--timeout`, `--json`,
`--model`, and `--ai-timeout` options. It SHALL include new-user
setup guidance for `NEBIUS_API_KEY` and optional `NEBIUS_MODEL`, the default
model and AI timeout, an `export` example, and the supported `.env` alternative.

#### Scenario: Request command help
- **WHEN** a user invokes the console command with `--help`
- **THEN** the CLI SHALL display usage information and exit successfully without requiring credentials or contacting external services

### Requirement: Documented local bootstrap
The repository SHALL document the supported `uv` installation and execution
command, the Python version requirement, local Tailscale prerequisite, and that
provider credentials are required only for configured provider evaluation.

#### Scenario: New user follows setup documentation
- **WHEN** a user follows the documented bootstrap instructions
- **THEN** they SHALL understand how to run local connectivity checks without an external-service account

### Requirement: Direct uv script invocation
The repository SHALL provide a root-level `run_troubleshooter.py` shim that
delegates to the same Typer application as the console command. The shim name
MUST NOT shadow the `tailscale_troubleshooter` package.

#### Scenario: Run the requested script form
- **WHEN** a user runs `uv run run_troubleshooter.py "why can't I access 100.64.0.10 on port 80"`
- **THEN** the shim SHALL invoke the same connectivity-question workflow as the console command
