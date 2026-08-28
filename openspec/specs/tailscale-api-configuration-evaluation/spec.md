## Purpose

Collect scoped, read-only Tailscale API evidence for one local connectivity
investigation without exposing credentials or raw tailnet configuration.

## Requirements

### Requirement: Automatic read-only Tailscale API access
The CLI SHALL perform Tailscale API collection after local preflight is ready.
It SHALL load `TAILSCALE_API_KEY` only at that point, use a configured bounded
API timeout, make only read-only requests, and never render or log the API key
or authorization header.

#### Scenario: Local preflight is not ready
- **WHEN** local Tailscale preflight is non-ready
- **THEN** the system SHALL not load `TAILSCALE_API_KEY` or make a Tailscale API request

#### Scenario: API key is missing
- **WHEN** ready local preflight completes without `TAILSCALE_API_KEY`
- **THEN** the system SHALL render the local result and an actionable API configuration warning without making an API request

#### Scenario: API request fails
- **WHEN** an API request times out, is rejected, is rate-limited, or returns an invalid response
- **THEN** the system SHALL record a sanitized API warning and preserve the local result

#### Scenario: ACL policy response format
- **WHEN** the system requests ACL policy evidence
- **THEN** it SHALL request `application/json` and sanitize the resulting JSON document without rendering the policy document

### Requirement: Scoped configuration evidence collection
The system SHALL expose only named read-only operations to resolve the source
and target devices, retrieve ACL policy, and retrieve source or target posture
evidence for the current tailnet. It SHALL validate the current tailnet and
device references before every request and SHALL not accept arbitrary API paths
or hosts from the model or user.

#### Scenario: Resolve source and target devices
- **WHEN** API collection runs for a ready local connectivity request
- **THEN** the system SHALL obtain minimal source and target device evidence scoped to the active tailnet

#### Scenario: Retrieve ACL and posture evidence
- **WHEN** the investigation requires configuration evidence
- **THEN** the system SHALL retrieve only ACL policy and source or target posture evidence needed for the current source-target pair

#### Scenario: Invalid tool request
- **WHEN** the model requests an unknown tool or a request outside the active tailnet or device pair
- **THEN** the system SHALL reject the request without making an API call and record a sanitized tool warning

### Requirement: Redacted API evidence
Before model evaluation, the system SHALL transform API responses into minimum-
necessary evidence records. It SHALL exclude API keys, headers, node keys, raw
policy documents, IP addresses, device names, user identifiers, and unrelated
tailnet data from model input and normal output.

#### Scenario: API evidence is prepared for the model
- **WHEN** an API tool response is added to the agent context
- **THEN** the context SHALL contain only the tool name, evidence categories, relevant policy/posture findings, and sanitized identifiers

### Requirement: Configuration assessment output
The system SHALL render API-backed assessment output separately from local probe
results. It SHALL identify observed evidence, candidate configuration causes,
confidence, unresolved checks, and safe non-mutating next steps; it SHALL not
claim a configuration cause without supporting evidence.

#### Scenario: Evidence supports a configuration candidate
- **WHEN** ACL, posture, device inventory, or supported policy evidence materially supports a candidate cause
- **THEN** the output SHALL identify it as a confidence-labelled candidate and include its evidence source

#### Scenario: Evidence is insufficient
- **WHEN** configuration evidence cannot support a conclusion
- **THEN** the output SHALL state that the assessment is inconclusive and list the unresolved checks
