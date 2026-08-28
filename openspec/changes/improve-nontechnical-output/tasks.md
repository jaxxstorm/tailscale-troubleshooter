## 1. Plain-Language Rendering

- [x] 1.1 Add deterministic helpers that turn local connectivity and public configuration assessment outcomes into a concise conversational human result.
- [x] 1.2 Render evidence-backed established, failed, matching-policy, indeterminate, and supported missing-allow explanations without presenting a candidate as a confirmed cause.
- [x] 1.3 Render review-required ACL or grant candidates, citations, and unresolved checks as safe next actions; omit a policy fragment when no safe candidate exists.

## 2. CLI Mode Selection

- [x] 2.1 Select the conversational renderer only for non-debug human output while retaining the existing technical human renderer for debug mode.
- [x] 2.2 Preserve JSON payload shape, debug trace behavior, local verdict authority, and exit status in all modes.
- [x] 2.3 Add tests for conversational established and failed results, restrictive-policy guidance, uncertainty, debug technical output, and unchanged JSON output.

## 3. Documentation and Verification

- [x] 3.1 Document the evidence-backed conversational default, review requirement for policy fragments, and `--debug` technical-output alternative in README and CLI help.
- [x] 3.2 Run formatting, linting, default mocked tests, both CLI help forms, strict OpenSpec validation, and a diff whitespace check without provider credentials.
