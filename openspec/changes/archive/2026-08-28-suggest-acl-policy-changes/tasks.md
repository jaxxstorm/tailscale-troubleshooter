## 1. Local Policy Evidence and Evaluation

- [x] 1.1 Retain raw ACL policy and minimum source/target selector metadata only within the configuration investigation boundary; keep it out of public API evidence and provider context.
- [x] 1.2 Add typed policy-analysis outcome, confidence, evidence, unresolved-check, and proposed-fragment models with safe public serialization.
- [x] 1.3 Implement a pure, conservative ACL `accept` and direct grant evaluator for resolved source/target selectors and the requested TCP port; classify matching allow, no matching allow, and indeterminate results.
- [x] 1.4 Reject unsupported ACL/grant constructs, malformed policy, ambiguous selectors, and missing device metadata as indeterminate without a denial claim or fragment.

## 2. Review-Required Change Suggestions

- [x] 2.1 Derive a minimal policy source selector and destination selector only when each is unambiguous, and generate a requested-port-only ACL `accept` or direct grant fragment for a supported no-match result.
- [x] 2.2 Label every fragment as a non-applied policy-admin review candidate, retain existing official documentation citations, and prevent fragments/selectors from reaching Tavily or Nebius.
- [x] 2.3 Report a matching supported allow as an ACL-permitted flow with non-policy unresolved checks; do not propose an addition.

## 3. Assessment and Rendering Integration

- [x] 3.1 Run local policy analysis before generic Tavily ACL guidance for failed requests with resolved devices and policy evidence, and preserve target-inventory diagnosis priority for unresolved devices.
- [x] 3.2 Add separate human and JSON policy-analysis output with outcome, evidence, confidence, fragment when available, citations, and unresolved checks while preserving local exit status.
- [x] 3.3 Update Nebius context and prompts to receive only policy outcome metadata and existing cited sources, never raw policy, selectors, or a proposed fragment.

## 4. Tests and Documentation

- [x] 4.1 Add sanitized policy/device fixtures and unit tests for matching ACLs and grants, missing allows with an exact fragment, ambiguous selectors, malformed/unsupported policy, and requested-port boundaries.
- [x] 4.2 Add CLI and JSON rendering tests for policy-analysis priority, no mutation, no fragment for indeterminate/matching outcomes, and preserved local verdict/exit status.
- [x] 4.3 Add provider-context tests proving raw policy, selectors, and fragments never reach Tavily or Nebius; verify GitHub retrieval remains unused for clear ACL findings.
- [x] 4.4 Update README and CLI help to explain local policy-analysis scope, review-required fragments, supported-subset limits, and no-mutation behavior.
- [x] 4.5 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without credentials.
