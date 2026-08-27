## Why

The project needs an executable, dependency-managed Python foundation before
connectivity diagnostics can be specified and implemented. A deliberately
non-diagnostic first run makes the installation path, command interface, and
future AI integration boundaries testable without collecting device data or
calling external services.

## What Changes

- Add `uv` project metadata for a Python 3.11+ command-line application and
  the LangChain, Tavily, Nebius, dotenv, Rich, and Typer dependencies.
- Add a runnable Tailscale troubleshooter CLI whose initial command displays a
  hello-world-style readiness message and accepts no diagnostic input.
- Establish internal interfaces for a future Tavily retrieval client and
  Nebius Token Factory LangChain model client without creating clients, making
  network requests, requiring credentials, or invoking an agent.
- Add setup documentation and automated tests for the initial command and the
  dependency-free wireframe boundaries.
- Defer all Tailscale inspection, diagnostics, redaction, consent prompts,
  Tavily search, Nebius evaluation, and GitHub issue investigation to later
  changes.

## Capabilities

### New Capabilities
- `cli-bootstrap`: A `uv`-runnable Python CLI with a stable entry point and a
  safe, no-input initial readiness command.
- `ai-service-wireframes`: Explicit, non-operational interfaces for future
  Tavily retrieval and Nebius Token Factory LangChain integration.

### Modified Capabilities

None.

## Impact

- Adds Python project metadata, application package modules, CLI tests, and
  user setup documentation.
- Declares the runtime dependencies from the reference agent without making
  external API calls or exposing credentials.
- Establishes the module boundaries that later diagnostic and AI-assisted
  changes will extend.
