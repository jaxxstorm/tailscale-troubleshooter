## Purpose

Run bounded local Tailscale and TCP checks for a requested device and report
evidence-based reachability without root-cause diagnosis.

## Requirements

### Requirement: Connectivity question target extraction
The CLI SHALL accept a natural-language connectivity question, extract exactly
one IP-literal target, and reject questions with no target or multiple targets.
It SHALL accept an optional TCP port from `--port`, an explicit `port N` phrase,
or an HTTP(S) URL. It SHALL reject conflicting or out-of-range ports.

#### Scenario: Extract an IP and explicit port
- **WHEN** a user asks to access `100.64.0.10` on port `8080`
- **THEN** the system SHALL select `100.64.0.10` as the target and `8080` as the TCP port

#### Scenario: Derive an HTTPS port
- **WHEN** a user asks to access `https://100.64.0.10`
- **THEN** the system SHALL select `100.64.0.10` as the target and `443` as the TCP port

#### Scenario: Missing target
- **WHEN** a user submits a question without an IP-literal target
- **THEN** the system SHALL render an actionable input error and exit with status code 2

### Requirement: Bounded Tailscale peer probe
The system SHALL run one read-only `tailscale ping` for the extracted target
without a shell and with a configurable bounded timeout. It SHALL capture a
structured result that distinguishes reachable, unreachable, and indeterminate
outcomes without exposing raw command output in the normal renderer.

#### Scenario: Tailscale ping succeeds
- **WHEN** the local `tailscale ping` command returns success before its timeout
- **THEN** the Tailscale probe result SHALL be `reachable`

#### Scenario: Tailscale ping fails
- **WHEN** the local `tailscale ping` command returns a nonzero status
- **THEN** the Tailscale probe result SHALL be `unreachable` and the renderer SHALL not claim a root cause

#### Scenario: Tailscale executable is unavailable
- **WHEN** the `tailscale` executable cannot be started or the probe times out
- **THEN** the Tailscale probe result SHALL be `indeterminate` with an actionable local warning

### Requirement: Optional bounded TCP probe
The system SHALL perform one TCP connection attempt with a bounded timeout only
when a TCP port was extracted or supplied. It SHALL not run netcat, scan ports,
or probe additional targets.

#### Scenario: TCP connection succeeds
- **WHEN** a TCP port is available and the socket connection succeeds before the timeout
- **THEN** the TCP probe result SHALL be `reachable`

#### Scenario: TCP connection fails
- **WHEN** a TCP port is available and the socket connection is refused, times out, or otherwise fails
- **THEN** the TCP probe result SHALL be `unreachable` and the renderer SHALL not attribute the failure to Tailscale

#### Scenario: No TCP port is available
- **WHEN** a question contains a target but no port, port phrase, or HTTP(S) URL
- **THEN** the system SHALL not attempt a TCP connection and SHALL report the TCP probe as `not_run`

### Requirement: Evidence-based connectivity verdict
The system SHALL render a human-readable result that identifies the locally
requested target and port, lists the result of each executed probe, and states
whether the requested connectivity was established. It SHALL use exit code 0
when every requested probe is reachable, 1 when any requested probe is
unreachable or indeterminate, and 2 for invalid input.

#### Scenario: Peer and requested TCP service are reachable
- **WHEN** both the Tailscale and requested TCP probes are reachable
- **THEN** the output SHALL state that the local device can reach the target on the requested port and exit with status code 0

#### Scenario: TCP service was not requested
- **WHEN** the Tailscale probe is reachable and the TCP probe is `not_run`
- **THEN** the output SHALL state that the peer is reachable and that TCP connectivity was not evaluated

#### Scenario: Emit machine-readable result
- **WHEN** a user supplies `--json`
- **THEN** the system SHALL emit the same target, port, probe statuses, and local verdict as a JSON document

### Requirement: Evidence-backed configuration diagnosis
The system SHALL limit local probes to recording probe evidence and SHALL NOT
diagnose or recommend remediation for ACLs, DNS, routes, NAT, firewalls, DERP,
exit nodes, or suspected product defects from local probes alone. After ready
local/API evidence, it SHALL render non-mutating, confidence-labelled
configuration evidence separately from the local verdict. When source and target
devices resolve and supported local policy evaluation is available, it SHALL
render policy analysis; when official ACL or grants documentation is retrieved,
it SHALL render cited guidance as a candidate rather than a confirmed cause.

#### Scenario: A probe fails without configuration evidence
- **WHEN** either local probe is not reachable and qualifying API evidence is unavailable
- **THEN** the output SHALL describe the failed check and state that local probes alone do not identify the cause

#### Scenario: Target device is absent from the active tailnet
- **WHEN** a ready request is not established and API evidence cannot resolve the target address to a device in the active tailnet
- **THEN** the output SHALL retain the local verdict and render a confidence-labelled target or tailnet candidate with unresolved checks, without suggesting an ACL change

#### Scenario: A probe fails with a missing policy allow candidate
- **WHEN** either local probe is not reachable and supported policy evaluation finds no matching ACL allow or direct grant
- **THEN** the output SHALL retain the local verdict and render the review-required policy candidate rather than claiming a confirmed root cause

#### Scenario: A probe fails with a matching policy allow
- **WHEN** either local probe is not reachable and supported policy evaluation finds a matching ACL allow or direct grant
- **THEN** the output SHALL retain the local verdict and direct further investigation to non-policy connectivity layers

#### Scenario: A probe fails with cited ACL guidance
- **WHEN** either local probe is not reachable and qualifying API/Tavily evidence provides official ACL or grants sources
- **THEN** the output SHALL retain the local verdict and render the cited guidance as a candidate rather than a confirmed root cause
