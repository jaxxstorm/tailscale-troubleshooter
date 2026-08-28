## MODIFIED Requirements

### Requirement: Connectivity question target extraction
The CLI SHALL accept a natural-language connectivity question, extract exactly
one IP-literal or syntactically valid Tailscale device-name target, and reject
questions with no target or multiple targets. It SHALL accept an optional TCP
port from `--port`, an explicit `port N` phrase, or an HTTP(S) URL with an
IP-literal target. It SHALL reject conflicting or out-of-range ports. A
device-name target SHALL be resolved only from ready local Tailscale status
before target-specific work; the system SHALL not use system or public DNS.

#### Scenario: Extract an IP and explicit port
- **WHEN** a user asks to access `100.64.0.10` on port `8080`
- **THEN** the system SHALL select `100.64.0.10` as the target and `8080` as the TCP port

#### Scenario: Extract a device name and explicit port
- **WHEN** a user asks to access `kratos` on port `8080`
- **THEN** the system SHALL select `kratos` as the requested target and `8080` as the TCP port

#### Scenario: Derive an HTTPS port
- **WHEN** a user asks to access `https://100.64.0.10`
- **THEN** the system SHALL select `100.64.0.10` as the target and `443` as the TCP port

#### Scenario: Missing target
- **WHEN** a user submits a question without an IP-literal or device-name target
- **THEN** the system SHALL render an actionable input error and exit with status code 2

### Requirement: Bounded Tailscale peer probe
The system SHALL run one read-only `tailscale ping` for the resolved IP-literal
or locally resolved device target without a shell and with a configurable bounded
timeout. It SHALL capture a structured result that distinguishes reachable,
unreachable, and indeterminate outcomes without exposing raw command output in
the normal renderer.

#### Scenario: Tailscale ping succeeds
- **WHEN** the local `tailscale ping` command returns success before its timeout
- **THEN** the Tailscale probe result SHALL be `reachable`

#### Scenario: Tailscale ping fails
- **WHEN** the local `tailscale ping` command returns a nonzero status
- **THEN** the Tailscale probe result SHALL be `unreachable` and the renderer SHALL not claim a root cause

#### Scenario: Tailscale executable is unavailable
- **WHEN** the `tailscale` executable cannot be started or the probe times out
- **THEN** the Tailscale probe result SHALL be `indeterminate` with an actionable local warning

#### Scenario: Device name is unresolved
- **WHEN** a valid device-name target cannot be uniquely resolved from ready local status
- **THEN** the system SHALL not invoke `tailscale ping`

### Requirement: Evidence-based connectivity verdict
The system SHALL render a human-readable result that identifies the requested
target and port, the resolved Tailscale IP when a device name was resolved, the
result of each executed probe, and whether the requested connectivity was
established. It SHALL use exit code 0 when every requested probe is reachable, 1
when any requested probe is unreachable, indeterminate, or device-name resolution
fails, and 2 for invalid input.

#### Scenario: Peer and requested TCP service are reachable
- **WHEN** both the Tailscale and requested TCP probes are reachable
- **THEN** the output SHALL state that the local device can reach the target on the requested port and exit with status code 0

#### Scenario: TCP service was not requested
- **WHEN** the Tailscale probe is reachable and the TCP probe is `not_run`
- **THEN** the output SHALL state that the peer is reachable and that TCP connectivity was not evaluated

#### Scenario: Unresolved device name
- **WHEN** a device-name target is unresolved after ready local preflight
- **THEN** human and JSON output SHALL identify the requested name, resolution reason, and safe next check without rendering a guessed address

#### Scenario: Emit machine-readable result
- **WHEN** a user supplies `--json`
- **THEN** the system SHALL emit the same requested target, resolved target when available, port, probe statuses, and local verdict as a JSON document
