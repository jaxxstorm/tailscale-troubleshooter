## 1. Project Setup

- [x] 1.1 Create PEP 621 `pyproject.toml` for Python 3.11+ with the specified runtime dependencies, a uv-compatible build configuration, and the `tailscale-troubleshooter` console entry point.
- [x] 1.2 Create the `src/tailscale_troubleshooter` package structure and generate the uv lockfile.
- [x] 1.3 Add repository ignore rules for Python caches, virtual environments, local environment files, and coverage artifacts without ignoring tracked project metadata.

## 2. Initial CLI

- [x] 2.1 Implement the Typer application and console entry point with no diagnostic arguments.
- [x] 2.2 Render a concise Rich readiness message that identifies the tool and states that diagnostics are not implemented yet.
- [x] 2.3 Confirm positional input and unsupported diagnostic options are rejected without starting a diagnostic run.

## 3. AI Service Wireframes

- [x] 3.1 Add typed, dependency-free value types and a Tavily retrieval contract that can preserve future source URLs and content without constructing a client.
- [x] 3.2 Add a typed, dependency-free Nebius Token Factory LangChain model contract without reading credentials or constructing a chat model.
- [x] 3.3 Ensure the CLI execution path does not load dotenv, Tailscale, Tavily, LangChain, or Nebius integration behavior.

## 4. Documentation and Tests

- [x] 4.1 Document Python and uv prerequisites, `uv run tailscale-troubleshooter`, and the fact that the initial command requires neither credentials nor Tailscale access.
- [x] 4.2 Add offline unit tests for the readiness command, help output, rejected input, and importable Tavily/Nebius contracts with no configured credentials.
- [x] 4.3 Add a sanitized diagnostic-fixture policy and placeholder fixture layout for later ACL, DNS, route, exit-node, indeterminate, and version-specific regression tests; do not add live tailnet or provider tests.
- [x] 4.4 Run the formatter, test suite, and `uv run tailscale-troubleshooter` without provider credentials or network access.
