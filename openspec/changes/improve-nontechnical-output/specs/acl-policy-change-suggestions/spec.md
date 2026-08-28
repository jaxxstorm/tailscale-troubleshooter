## MODIFIED Requirements

### Requirement: Policy-analysis output
The system SHALL render policy-analysis outcome, evidence categories, confidence,
proposed fragment when available, citations, and unresolved checks separately
from the local connectivity verdict. Non-debug human output SHALL translate a
high-confidence no-match result into a restrictive-policy candidate and label
the fragment as a possible resolution requiring review. A matching allow SHALL
state that other connectivity layers remain unresolved; a no-match result SHALL
state that the fragment is a candidate rather than a confirmed end-to-end cause.

#### Scenario: Plain-language no-match result
- **WHEN** supported policy evaluation finds no matching ACL allow or direct grant for a failed request
- **THEN** the output SHALL explain that the supported policy subset has no rule permitting the flow and SHALL present a safe candidate only when one exists

#### Scenario: JSON policy analysis output
- **WHEN** a user supplies `--json` for a request with policy analysis
- **THEN** the output SHALL include the same public policy-analysis fields and citations as human output
