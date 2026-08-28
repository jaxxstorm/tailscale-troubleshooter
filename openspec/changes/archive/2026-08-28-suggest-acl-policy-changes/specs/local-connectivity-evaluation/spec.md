## MODIFIED Requirements

### Requirement: Diagnosis is deferred
The system SHALL limit local probes to recording probe evidence and SHALL NOT
diagnose or recommend remediation for ACLs, DNS, routes, NAT, firewalls, DERP,
exit nodes, or suspected product defects from local probes alone. After ready
local/API evidence resolves source and target devices and a supported local ACL
policy evaluation is available, it SHALL render evidence-labelled,
non-mutating policy analysis separately from the local verdict.

#### Scenario: A probe fails without supported configuration evidence
- **WHEN** either local probe is not reachable and supported local/API policy evidence is unavailable
- **THEN** the output SHALL describe the failed check and state that local probes alone do not identify the cause

#### Scenario: A probe fails with a missing policy allow candidate
- **WHEN** either local probe is not reachable and supported policy evaluation finds no matching ACL allow or direct grant
- **THEN** the output SHALL retain the local verdict and render the review-required policy candidate rather than claiming a confirmed root cause

#### Scenario: A probe fails with a matching policy allow
- **WHEN** either local probe is not reachable and supported policy evaluation finds a matching ACL allow or direct grant
- **THEN** the output SHALL retain the local verdict and direct further investigation to non-policy connectivity layers
