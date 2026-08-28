## Purpose

Establish local Tailscale daemon and tailnet readiness before target-specific
connectivity probes run.

## Requirements

### Requirement: Bounded local Tailscale preflight
Before any target-specific connectivity probe, the system SHALL invoke one
read-only `tailscale status --json` command through an argument list without a
shell and with a bounded timeout. It SHALL classify daemon availability,
command failures, JSON validity, and backend connection state without rendering
raw command output.

#### Scenario: Local daemon is ready
- **WHEN** `tailscale status --json` succeeds with a `Running` backend state
- **THEN** the preflight SHALL be `ready` and the system SHALL continue to target-specific probes

#### Scenario: Tailscale executable or daemon is unavailable
- **WHEN** the status command cannot start, fails because the daemon is unavailable, or times out
- **THEN** the preflight SHALL be non-ready, the output SHALL identify the local Tailscale state, and no target-specific probe SHALL run

#### Scenario: Client is logged out or inactive
- **WHEN** the status JSON reports a backend state other than `Running`
- **THEN** the preflight SHALL be non-ready, the output SHALL report that the local client is not connected, and no target-specific probe SHALL run

#### Scenario: Status JSON is malformed
- **WHEN** the status command succeeds but does not return valid JSON with a backend state
- **THEN** the preflight SHALL be indeterminate and no target-specific probe SHALL run

### Requirement: Local tailnet identity
The system SHALL retain and render the current tailnet name from the local status
JSON when available. It SHALL accept an optional `--tailnet` expected name and
classify a differing name, or an unavailable name when one was requested, as
non-ready.

#### Scenario: Connected tailnet is displayed
- **WHEN** the local preflight is ready and status JSON includes a tailnet name
- **THEN** the human and JSON output SHALL include that tailnet name locally

#### Scenario: Expected tailnet matches
- **WHEN** a user supplies `--tailnet` and it matches the local tailnet name
- **THEN** the preflight SHALL remain ready and target-specific probes SHALL run

#### Scenario: Expected tailnet does not match
- **WHEN** a user supplies `--tailnet` and it differs from the local tailnet name
- **THEN** the preflight SHALL be non-ready, the output SHALL report the mismatch, and no target-specific probe SHALL run

### Requirement: Preflight-gated connectivity workflow
The CLI SHALL run local preflight after validating the question and before
`tailscale ping`, TCP probing, dotenv loading, or Nebius evaluation. A
non-ready preflight SHALL render a local-state verdict and exit with status 1;
invalid input SHALL exit with status 2 before preflight runs.

#### Scenario: Inactive local client
- **WHEN** a user requests connectivity while the local Tailscale client is inactive
- **THEN** the output SHALL state that local Tailscale is not connected and SHALL not claim that the target is unreachable

#### Scenario: Ready local client
- **WHEN** local preflight is ready
- **THEN** the system SHALL run the existing requested Tailscale and optional TCP probes

#### Scenario: Preflight blocks AI evaluation
- **WHEN** `NEBIUS_API_KEY` is configured but preflight is non-ready
- **THEN** the system SHALL not load provider configuration or contact Nebius

### Requirement: Safe local-state guidance
For a non-ready preflight, the system SHALL provide a concise, non-mutating next
step appropriate to the observed local state and SHALL state that it did not
change Tailscale configuration.

#### Scenario: Daemon is not running
- **WHEN** the preflight indicates that the local daemon is unavailable
- **THEN** the output SHALL direct the user to start or inspect their local Tailscale client without executing a command on their behalf
