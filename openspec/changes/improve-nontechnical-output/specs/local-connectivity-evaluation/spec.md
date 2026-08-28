## MODIFIED Requirements

### Requirement: Evidence-based connectivity verdict
The system SHALL render a human-readable result that identifies the locally
requested target and port, lists the result of each executed probe, and states
whether the requested connectivity was established. Non-debug human output SHALL
state the answer and observed connection type in conversational language before
technical detail. It SHALL use exit code 0 when every requested probe is
reachable, 1 when any requested probe is unreachable or indeterminate, and 2
for invalid input.

#### Scenario: Peer and requested TCP service are reachable
- **WHEN** both the Tailscale and requested TCP probes are reachable
- **THEN** the output SHALL state that the local device can reach the target on the requested port and exit with status code 0

#### Scenario: TCP service was not requested
- **WHEN** the Tailscale probe is reachable and the TCP probe is `not_run`
- **THEN** the output SHALL state that the peer is reachable and that TCP connectivity was not evaluated

#### Scenario: Failed requested connection
- **WHEN** a requested local probe is unreachable or indeterminate
- **THEN** non-debug human output SHALL state that the requested connection could not be established and identify the observed check without claiming a root cause

#### Scenario: Emit machine-readable result
- **WHEN** a user supplies `--json`
- **THEN** the system SHALL emit the same target, port, probe statuses, and local verdict as a JSON document
