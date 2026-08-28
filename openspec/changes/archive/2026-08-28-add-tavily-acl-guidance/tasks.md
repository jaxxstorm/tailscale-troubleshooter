## 1. Tavily Retrieval and Remediation Models

- [x] 1.1 Add typed, public remediation, citation, and warning models that retain only validated official source titles, canonical URLs, bounded excerpts, and sanitized evidence categories.
- [x] 1.2 Implement a lazily constructed, injectable Tavily adapter that loads `TAVILY_API_KEY` only after qualifying evidence, uses a bounded timeout/result limit with no retries, and issues one fixed ACL/grants documentation query.
- [x] 1.3 Enforce official Tailscale documentation URL validation, reject non-official or malformed results, and prevent raw ACLs, IPs, device names, user identifiers, command output, and credentials from reaching Tavily or Nebius.
- [x] 1.4 Generate deterministic candidate ACL/grant review guidance that cites validated sources, distinguishes observations from candidates, and never renders an executable policy change or a confirmed denial without supporting evidence.

## 2. Evaluation and Rendering Integration

- [x] 2.1 Automatically invoke Tavily retrieval after ready preflight, non-established connectivity, and available ACL policy evidence when `TAVILY_API_KEY` is present; do not add a Tavily consent flag.
- [x] 2.2 Preserve local/API output and exit status when Tavily is unconfigured, unavailable, unauthorized, timed out, or returns no valid sources.
- [x] 2.3 Add cited remediation fields to human and JSON output separately from the local verdict and configuration assessment.
- [x] 2.4 Pass only validated citation metadata, bounded public excerpts, and sanitized evidence into the authorized Nebius assessment; prevent the model from invoking Tavily or adding uncited sources.

## 3. CLI and Documentation

- [x] 3.1 Add bounded Tavily timeout and result-limit CLI options with safe defaults and validation, without interactive prompts or new exit codes.
- [x] 3.2 Document automatic key-present Tavily behavior, `TAVILY_API_KEY` setup, official-documentation scope, data redaction, source citations, failure warnings, and no-mutation guarantees in `--help`, README, and `.env.example`.

## 4. Tests and Verification

- [x] 4.1 Add sanitized Tavily fixtures and mocked tests for successful official ACL/grants sources, source citations, candidate guidance, non-official URLs, malformed responses, authentication failures, timeouts, result limits, and redaction.
- [x] 4.2 Add CLI/orchestration tests proving Tavily runs automatically only for qualifying failed ACL-evidence requests, does not load a key or run for established/non-qualifying requests, and preserves local/API results on provider failure.
- [x] 4.3 Add mocked Nebius tests proving only validated sanitized source context is available and local/API evidence remains authoritative when source synthesis fails.
- [x] 4.4 Verify Tavily GitHub retrieval remains unused for ACL candidates and add separate credential-gated, opt-in live Tavily coverage excluded from the default suite.
- [x] 4.5 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without provider credentials.

## 5. Deterministic Target Diagnosis

- [x] 5.1 Render a confidence-labelled target or tailnet candidate when API evidence cannot resolve the requested address to a device in the active tailnet.
- [x] 5.2 Skip Tavily ACL retrieval for unresolved source or target devices and add regression coverage for diagnosis priority and rendering.
