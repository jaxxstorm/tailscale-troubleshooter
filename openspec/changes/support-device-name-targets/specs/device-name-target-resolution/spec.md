## ADDED Requirements

### Requirement: Local Tailscale device-name resolution
The system SHALL resolve one syntactically valid device short name or exact
MagicDNS fully qualified name only from the ready local `tailscale status --json`
snapshot. It SHALL match names case-insensitively, resolve only a unique peer
with a valid Tailscale IP, and use that IP for target-specific local probes and
configuration evaluation. It SHALL not query system DNS, public DNS, an arbitrary
host, or an external provider to resolve a device name.

#### Scenario: Short device name resolves uniquely
- **WHEN** ready local status contains exactly one peer named `kratos` with a valid Tailscale IP and the user requests `kratos`
- **THEN** the system SHALL resolve the request to that peer's Tailscale IP before target-specific work

#### Scenario: MagicDNS name resolves uniquely
- **WHEN** ready local status contains exactly one peer whose MagicDNS name matches the requested fully qualified device name
- **THEN** the system SHALL resolve the request to that peer's Tailscale IP before target-specific work

#### Scenario: Device name is unknown or ambiguous
- **WHEN** a syntactically valid requested device name has zero or multiple local-status matches or no valid Tailscale IP
- **THEN** the system SHALL render an actionable local resolution result with exit code 1 and SHALL not run a target probe, API request, Tavily request, or Nebius request

### Requirement: Safe device-name target syntax
The system SHALL accept a device-name target only when it consists of DNS-label
characters in one or more dot-separated labels, with an optional trailing dot.
It SHALL reject a question with no target, more than one IP/name target, or an
invalid target form as input error status code 2.

#### Scenario: Multiple targets are supplied
- **WHEN** a question contains both `kratos` and `100.64.0.10` or more than one valid device-name/IP target
- **THEN** the system SHALL reject the question without running preflight or a probe
