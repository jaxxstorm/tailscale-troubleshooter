## MODIFIED Requirements

### Requirement: Scoped configuration evidence collection
The system SHALL expose only named read-only operations to resolve the source
and target devices, retrieve ACL policy, and retrieve source or target posture
evidence for the current tailnet. It SHALL validate the current tailnet and
device references before every request and SHALL not accept arbitrary API paths
or hosts from the model or user. For a device-name request, it SHALL use only the
locally resolved Tailscale IP as the target device reference and SHALL not make an
API request when local name resolution is unknown or ambiguous.

#### Scenario: Resolve source and target devices
- **WHEN** API collection runs for a ready local connectivity request
- **THEN** the system SHALL obtain minimal source and target device evidence scoped to the active tailnet

#### Scenario: Resolve device-name target configuration
- **WHEN** a ready device-name request resolves uniquely to a local Tailscale IP
- **THEN** the system SHALL resolve configuration evidence using that IP as the target reference

#### Scenario: Unresolved device-name target
- **WHEN** a syntactically valid device name is unknown or ambiguous in local status
- **THEN** the system SHALL not load `TAILSCALE_API_KEY` or make a Tailscale API request

#### Scenario: Retrieve ACL and posture evidence
- **WHEN** the investigation requires configuration evidence
- **THEN** the system SHALL retrieve only ACL policy and source or target posture evidence needed for the current source-target pair

#### Scenario: Invalid tool request
- **WHEN** the model requests an unknown tool or a request outside the active tailnet or device pair
- **THEN** the system SHALL reject the request without making an API call and record a sanitized tool warning
