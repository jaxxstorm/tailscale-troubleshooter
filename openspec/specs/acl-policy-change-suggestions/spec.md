## Purpose

Evaluate a conservative local subset of Tailscale ACL and grant policy to offer
review-required, non-mutating policy change suggestions for failed flows.

## Requirements

### Requirement: Conservative local ACL flow evaluation
The system SHALL evaluate the active policy locally for a non-established
request with resolved source and target devices against the requested TCP port,
using only documented supported ACL `accept` rules, direct grants, and locally
retained device selector metadata. It SHALL classify the flow as matching, no
matching allow, or indeterminate; it SHALL not treat an indeterminate evaluation
as a policy denial.

#### Scenario: Existing policy allow matches the requested flow
- **WHEN** a supported ACL `accept` rule or direct grant matches the resolved source selector, target selector, and requested TCP port
- **THEN** the system SHALL report that the supported policy subset permits the flow and SHALL not propose a policy addition

#### Scenario: No supported policy allow matches the requested flow
- **WHEN** no supported ACL `accept` rule or direct grant matches the resolved source selector, target selector, and requested TCP port
- **THEN** the system SHALL report a policy insufficiency candidate and continue to selector-based change suggestion

#### Scenario: Policy cannot be evaluated safely
- **WHEN** the policy contains an unsupported ACL or grant construct or source/target selector metadata is absent or ambiguous
- **THEN** the system SHALL render an indeterminate policy result with unresolved checks and SHALL not claim a denial

### Requirement: Review-required minimal ACL change suggestion
The system SHALL render a JSON ACL `accept` rule or direct grant fragment only
when a supported no-match result has exactly one safe source selector and one
safe target destination selector. The fragment SHALL limit its destination to
the requested TCP port, be labelled as a proposed addition requiring
administrator review, and be accompanied by official documentation citations. It
SHALL not apply, test, or automatically validate the fragment.

#### Scenario: Unambiguous missing allow path
- **WHEN** a supported no-match result has one safe source selector and one safe target destination selector
- **THEN** the output SHALL render a review-required ACL `accept` or direct grant fragment for the requested TCP port with its supporting citations

#### Scenario: Selector choice is ambiguous
- **WHEN** the evaluator cannot derive exactly one safe source or target selector
- **THEN** the output SHALL identify the missing selector decision and SHALL not render a fragment or placeholder policy

#### Scenario: Suggested fragment is rendered to external providers
- **WHEN** Tavily retrieval or Nebius evaluation runs after a fragment is generated
- **THEN** the system SHALL not send the fragment or its policy selectors to either provider

### Requirement: Policy-analysis output
The system SHALL render policy-analysis outcome, evidence categories, confidence,
proposed fragment when available, citations, and unresolved checks separately
from the local connectivity verdict. A matching allow SHALL state that other
connectivity layers remain unresolved; a no-match result SHALL state that the
fragment is a candidate rather than a confirmed end-to-end cause.

#### Scenario: JSON policy analysis output
- **WHEN** a user supplies `--json` for a request with policy analysis
- **THEN** the output SHALL include the same public policy-analysis fields and citations as human output
