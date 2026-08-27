## ADDED Requirements

### Requirement: uv-managed executable CLI
The project SHALL define Python project metadata compatible with `uv`, require
Python 3.11 or later, declare the reference LangChain, Tavily, Nebius, dotenv,
Rich, and Typer runtime dependencies, and expose a console command for the
Tailscale troubleshooter package.

#### Scenario: Run the installed command through uv
- **WHEN** a user runs `uv run tailscale-troubleshooter` in a supported Python environment
- **THEN** uv SHALL resolve the project and invoke the console command without requiring Tailscale, Tavily, or Nebius credentials

### Requirement: Safe initial readiness command
The initial console command SHALL accept no diagnostic input, SHALL render a
human-readable readiness message that identifies the Tailscale troubleshooter,
and SHALL state that connectivity diagnostics are not implemented yet.

#### Scenario: First run without configuration
- **WHEN** a user invokes the console command with no arguments and no environment variables
- **THEN** the command SHALL render the readiness message, make no local diagnostic or external API call, and exit with status code 0

#### Scenario: Unsupported diagnostic input
- **WHEN** a user provides a positional argument or diagnostic option to the initial command
- **THEN** the CLI SHALL reject the input using its normal command-line validation and SHALL NOT begin a diagnostic run

### Requirement: Standard command help
The console command SHALL expose standard help output through the CLI framework.

#### Scenario: Request command help
- **WHEN** a user invokes the console command with `--help`
- **THEN** the CLI SHALL display usage information and exit successfully without requiring credentials or contacting external services

### Requirement: Documented local bootstrap
The repository SHALL document the supported `uv` installation and execution
command, the Python version requirement, and that the first run requires no
API keys or Tailscale access.

#### Scenario: New user follows setup documentation
- **WHEN** a user follows the documented bootstrap instructions
- **THEN** they SHALL have a command that produces the readiness message without needing a tailnet or external-service account
