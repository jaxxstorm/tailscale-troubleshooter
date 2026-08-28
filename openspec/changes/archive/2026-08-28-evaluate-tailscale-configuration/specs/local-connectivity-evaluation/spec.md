## MODIFIED Requirements

### Requirement: Diagnosis is deferred
The system SHALL limit unaided local checks to recording probe evidence and
SHALL NOT diagnose or recommend remediation for ACLs, DNS, routes, NAT,
firewalls, DERP, exit nodes, or suspected product defects. After ready local
preflight, it MAY render API-backed configuration evidence; when AI evaluation
is explicitly authorized, it MAY also render a sourced, confidence-labelled
assessment for ACL and posture evidence while preserving unresolved checks and
safe non-mutating guidance.

#### Scenario: A local probe fails without AI evaluation
- **WHEN** either local probe is not reachable and AI evaluation is not authorized
- **THEN** the output SHALL describe the failed check, include any available API evidence, and state that root-cause diagnosis is not included

#### Scenario: AI configuration evaluation is authorized
- **WHEN** a local connectivity request has completed and AI evaluation is authorized
- **THEN** the system SHALL render the configuration assessment separately from the local probe verdict
