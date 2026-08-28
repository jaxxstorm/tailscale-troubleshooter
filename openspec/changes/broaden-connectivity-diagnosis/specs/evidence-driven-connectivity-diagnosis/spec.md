## ADDED Requirements

### Requirement: Sanitized probe facts inform configuration diagnosis
The system SHALL retain safe local probe status and recognized reason categories
as configuration-agent context after ready local preflight. It SHALL classify
recognized peer node-key or authorization failures locally without retaining or
sending raw command output. Unknown output SHALL remain a generic local probe
failure and SHALL not be attributed to a peer key state.

#### Scenario: Recognized peer node-key failure
- **WHEN** local Tailscale ping output matches a supported node-key or peer authorization failure category
- **THEN** the configuration agent SHALL receive that safe category and may rank peer authorization or key state as an evidence-backed candidate

#### Scenario: Unrecognized ping failure
- **WHEN** local Tailscale ping fails without a supported safe classification
- **THEN** the system SHALL retain only a generic failure category and SHALL not infer node-key expiry

### Requirement: Bounded multi-hypothesis diagnosis
The configured agent SHALL weigh sanitized probe, device identity, node
authorization, policy, posture, routing, and cited documentation evidence when
forming a conclusion. It SHALL rank only candidates supported by the available
evidence, distinguish observed facts from hypotheses, and include unresolved
checks. A policy candidate, peer key state, firewall, or service hypothesis
SHALL NOT be rendered as a confirmed universal root cause.

#### Scenario: Peer state explains failed reachability
- **WHEN** safe local probe and target evidence support a peer authorization or node-key issue more directly than policy evidence
- **THEN** the agent SHALL prioritize that candidate and explain why an ACL change is not the first recommended action

#### Scenario: Matching policy allow with failed service probe
- **WHEN** policy evidence permits the requested flow but the requested TCP service does not respond
- **THEN** the agent SHALL retain host firewall or service availability as candidates and SHALL not recommend an ACL change

#### Scenario: Missing target device
- **WHEN** API evidence does not resolve the requested target in the active tailnet
- **THEN** the agent SHALL prioritize device identity or tailnet membership checks and SHALL not recommend a policy fragment

### Requirement: Evidence-linked diagnostic conclusion
The final diagnosis SHALL identify the safe evidence categories that support each
ranked candidate and cite retrieved official guidance where used. It SHALL
preserve local connectivity verdict authority and report an inconclusive outcome
when the evidence does not support a ranked cause.

#### Scenario: Evidence is insufficient
- **WHEN** no candidate has sufficient matching local, API, or cited evidence
- **THEN** the conclusion SHALL remain inconclusive and list the next safe checks without inventing a cause
