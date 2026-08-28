## ADDED Requirements

### Requirement: Conversational non-debug connectivity result
For non-debug human output, the CLI SHALL present a concise conversational
answer before technical detail. It SHALL identify the requested target and
connection type, state whether requested connectivity was established, and
summarize the executed local checks in plain language. It SHALL preserve the
local verdict as authoritative and SHALL not alter exit status.

#### Scenario: Connectivity is established
- **WHEN** every requested local probe is reachable
- **THEN** the output SHALL tell the user that the requested connection works and identify which connection type was checked

#### Scenario: Connectivity is not established
- **WHEN** any requested local probe is unreachable or indeterminate
- **THEN** the output SHALL tell the user that the connection could not be established and distinguish the failed local check without claiming a cause from probes alone

### Requirement: Evidence-backed plain-language explanation
The non-debug human result SHALL translate only supported configuration evidence
into plain-language explanations. A supported high-confidence `missing_allow`
outcome MAY be described as a restrictive policy candidate; matching or
indeterminate policy outcomes SHALL state the relevant unresolved layer instead
of claiming an ACL denial. Provider conclusions and citations SHALL remain
supporting guidance rather than proof of cause.

#### Scenario: Supported policy lacks an allow
- **WHEN** local policy analysis has a high-confidence `missing_allow` outcome for a failed request
- **THEN** the output SHALL explain that the supported policy subset has no rule permitting the requested flow and label it as a likely configuration issue rather than a confirmed root cause

#### Scenario: Policy is inconclusive
- **WHEN** policy analysis is absent or indeterminate for a failed request
- **THEN** the output SHALL state that additional configuration review is needed and SHALL not recommend a policy change

### Requirement: Safe plain-language remediation
When a review-required local ACL or grant candidate exists, non-debug human output SHALL present it after the explanation with a clear statement that it is
not applied and requires tailnet administrator review. It SHALL retain cited
official guidance and unresolved checks where available, and SHALL not render a
fragment when selector choice or policy evaluation is ambiguous.

#### Scenario: Review-required policy candidate
- **WHEN** a supported missing-allow finding has a rendered local policy candidate
- **THEN** the output SHALL show the candidate as a possible resolution and tell the user to have a policy administrator review it before applying it

#### Scenario: No safe candidate exists
- **WHEN** no review-required policy candidate is available
- **THEN** the output SHALL give only evidence-backed next checks and SHALL not generate a placeholder rule

### Requirement: Technical mode compatibility
The conversational renderer SHALL apply only to non-debug human output. `--debug`
SHALL retain technical evidence and provider trace rendering, and `--json` SHALL
retain the existing JSON schema without conversational-only fields.

#### Scenario: Debug output requested
- **WHEN** a user enables `--debug` or `TAILSCALE_TROUBLESHOOTER_DEBUG`
- **THEN** the CLI SHALL retain the technical human result and append the sanitized debug trace

#### Scenario: JSON output requested
- **WHEN** a user supplies `--json`
- **THEN** the CLI SHALL emit the existing JSON structure and SHALL not add conversational-only fields
