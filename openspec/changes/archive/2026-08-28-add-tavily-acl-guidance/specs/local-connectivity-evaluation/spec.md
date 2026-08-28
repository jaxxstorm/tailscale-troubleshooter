## MODIFIED Requirements

### Requirement: Diagnosis is deferred
The system SHALL limit local probes to recording probe evidence and SHALL NOT
diagnose or recommend remediation for ACLs, DNS, routes, NAT, firewalls, DERP,
exit nodes, or suspected product defects from local probes alone. After ready
local/API evidence qualifies a non-established request and official Tailscale
ACL or grants documentation is retrieved, it SHALL render source-backed,
non-mutating ACL or grant review guidance separately from the local verdict.

#### Scenario: A probe fails without source-backed configuration evidence
- **WHEN** either local probe is not reachable and qualifying API/Tavily evidence is unavailable
- **THEN** the output SHALL describe the failed check and state that root-cause diagnosis is not included

#### Scenario: A probe fails with cited ACL guidance
- **WHEN** either local probe is not reachable and qualifying API/Tavily evidence provides official ACL or grants sources
- **THEN** the output SHALL retain the local verdict and render the cited guidance as a candidate rather than a confirmed root cause

#### Scenario: Target device is absent from the active tailnet
- **WHEN** a ready request is not established and API evidence cannot resolve the target address to a device in the active tailnet
- **THEN** the output SHALL retain the local verdict and render a confidence-labelled target or tailnet candidate with unresolved checks, without suggesting an ACL change
