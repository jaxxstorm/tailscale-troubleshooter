## 1. Safe Local Probe Evidence

- [x] 1.1 Classify recognized Tailscale ping node-key and peer-authorization output locally into a finite sanitized reason vocabulary without retaining raw command output.
- [x] 1.2 Preserve the existing generic probe outcome for unknown output and add unit fixtures for recognized and unrecognized failures.
- [x] 1.3 Thread sanitized local probe status and reason categories into configuration-agent context without changing JSON public fields or external-data boundaries.

## 2. Bounded Evidence-Driven Agent

- [x] 2.1 Expand the configuration agent prompt and conclusion validation to weigh local probe, device identity, authorization, ACL/grant, route, service, and firewall evidence as ranked candidates.
- [x] 2.2 Add a validated bounded official-guidance agent tool with fixed enum topics for peer authorization, ACL/grants, routing, and host firewall/service; reject arbitrary topics or query text.
- [x] 2.3 Refactor Tavily retrieval to map allowed topics to fixed official Tailscale documentation queries, validate citations, preserve timeout/result bounds, and prevent private data from leaving the process.
- [x] 2.4 Retain local/API evidence and safe warnings when the model, tool, or Tavily retrieval is unavailable; preserve turn and API-call limits.

## 3. Diagnosis Presentation

- [x] 3.1 Update plain-language guidance to prioritize evidence-backed peer key/authorization, missing device, matching-policy service/firewall, or supported missing-allow candidates without asserting a universal root cause.
- [x] 3.2 Retain review-required policy fragments only when no more direct evidence takes priority and preserve citations and unresolved checks.
- [x] 3.3 Add mocked end-to-end tests for node-key expiry, missing target, supported missing allow, matching policy with service/firewall hypothesis, inconclusive evidence, and no raw private data in provider contexts.

## 4. Documentation and Verification

- [x] 4.1 Document the broader evidence-driven diagnosis scope, official documentation research boundaries, and candidate-versus-observed language in README and CLI help.
- [x] 4.2 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without provider credentials.
