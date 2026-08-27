## 1. Connectivity Evidence Domain

- [x] 1.1 Add typed request, probe-result, verdict, and sanitized-reason domain models for a single local connectivity evaluation.
- [x] 1.2 Implement and unit-test natural-language parsing for one IP-literal target, explicit ports, HTTP(S) URL ports, invalid targets, conflicting ports, and valid timeout bounds.
- [x] 1.3 Add deterministic human and JSON renderers that keep the target local and separate local evidence from AI text.

## 2. Local Probes

- [x] 2.1 Implement a one-probe, timeout-bound `tailscale ping` runner using an argument list and no shell, with structured success, failure, missing-executable, and timeout results.
- [x] 2.2 Implement a one-attempt, timeout-bound TCP socket probe that runs only when a port is available and never invokes netcat or scans ports.
- [x] 2.3 Unit-test both collectors with mocked subprocess and socket collaborators, including reachable, unreachable, indeterminate, and not-run outcomes.

## 3. CLI Workflow

- [x] 3.1 Replace the readiness-only command with the question argument and `--port`, `--timeout`, `--json`, `--allow-ai`, and `--model` options.
- [x] 3.2 Add the root `tailscale_troubleshooter.py` shim so its uv invocation delegates to the same Typer application.
- [x] 3.3 Map deterministic local verdicts to exit codes 0, 1, and 2, and confirm invalid input never launches a local probe.
- [x] 3.4 Extend CLI help and README with examples, `NEBIUS_API_KEY`, optional `NEBIUS_MODEL`, and `.env` setup guidance that does not expose secrets.

## 4. Optional Nebius Evaluation

- [x] 4.1 Implement lazy `.env` loading and Nebius Token Factory chat-model creation only after `--allow-ai`, using a configurable fast, budget-oriented default model.
- [x] 4.2 Build a sanitized evidence-only prompt and render the resulting text as an AI evidence summary that cannot change the local verdict or exit code.
- [x] 4.3 Handle missing credentials and provider failures as AI warnings while retaining the completed local result; keep Tavily retrieval non-operational.
- [x] 4.4 Unit-test lazy imports, missing credentials, sanitized model input, successful mocked model evaluation, provider failure fallback, and no-Tavily behavior.

## 5. Test Fixtures and Verification

- [x] 5.1 Add synthetic, sanitized fixtures for local probe outcomes and retain the existing policy for future ACL, DNS, route, exit-node, indeterminate, and version-specific regression fixtures.
- [x] 5.2 Add a separate credential-gated Nebius integration-test marker that is excluded from the default suite and does not require a real tailnet.
- [x] 5.3 Run formatting, linting, the default mocked test suite, both uv invocation forms, and strict OpenSpec validation without provider credentials.

## 6. Verification Fixes

- [x] 6.1 Replace the package-shadowing root shim and add regression coverage for direct package imports and the renamed script invocation.
- [x] 6.2 Parse HTTP(S) URLs with explicit ports without treating the port as part of the IP address.
- [x] 6.3 Configure and document the Nebius default model and bounded AI timeout, including mocked timeout behavior.
