## ADDED Requirements

### Requirement: Evidence-prioritized plain-language diagnosis
The non-debug human result SHALL prioritize the highest-confidence
evidence-linked diagnosis over a policy candidate. It SHALL explain a recognized
peer authorization or node-key category, missing target identity, matching
policy allow with service/firewall hypothesis, or supported missing policy allow
in plain language only when the corresponding safe evidence exists. It SHALL
describe all candidates as candidates unless the observed fact itself is
conclusive.

#### Scenario: Recognized peer key category
- **WHEN** a recognized safe peer node-key or authorization category supports a failed request
- **THEN** the output SHALL explain that peer state is the primary next check and SHALL not lead with an ACL fragment

#### Scenario: Supported policy candidate remains relevant
- **WHEN** supported policy evaluation finds no matching allow and no more direct evidence explains the failure
- **THEN** the output SHALL present the review-required policy candidate as a likely configuration issue rather than a confirmed cause

#### Scenario: Host firewall or service remains unresolved
- **WHEN** policy allows the requested flow but the service probe fails
- **THEN** the output SHALL direct the user to service or host-firewall checks with cited guidance when available and SHALL not recommend a policy change
