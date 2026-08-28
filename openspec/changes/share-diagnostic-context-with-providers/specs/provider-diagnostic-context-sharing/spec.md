## ADDED Requirements

### Requirement: Canonical bounded diagnostic context
The system SHALL construct one deterministic, JSON-safe provider diagnostic
context from collected local connectivity and configuration evidence before
eligible Nebius or Tavily requests. The context SHALL retain collected target IP
addresses, resolved device names, raw tailnet policy, and relevant command output
alongside evidence and warning categories. It SHALL include only collected
diagnostic fields, enforce documented per-field and total bounds, and omit absent
sources rather than inventing values.

#### Scenario: Complete diagnostic evidence is collected
- **WHEN** local probes, resolved devices, policy, and command output are available for an eligible provider request
- **THEN** the provider context SHALL include their bounded collected values and diagnostic categories

#### Scenario: A diagnostic source is unavailable
- **WHEN** a requested diagnostic source was not collected or is unavailable
- **THEN** the provider context SHALL omit that source and retain the applicable warning or evidence category

### Requirement: Mandatory external-boundary redaction
Before constructing a provider request, the system SHALL recursively remove or
redact API keys, auth keys, node keys, cookies, authorization headers, credential
values, and credential-bearing URLs from every provider-context field. It SHALL
perform this redaction before context serialization, cache-key derivation, trace
recording, and delivery to Nebius or Tavily. It SHALL preserve target IPs, device
names, policy, and command output when those values do not contain forbidden
material.

#### Scenario: Policy or command output contains a secret
- **WHEN** collected policy or command output contains an API key, auth key, node key, cookie, authorization header, or credential-bearing value
- **THEN** the external context SHALL contain a redaction marker or omit that value and SHALL not contain the forbidden value

#### Scenario: Diagnostic values contain no forbidden material
- **WHEN** collected target IPs, device names, policy, and command output contain no forbidden material
- **THEN** the external context SHALL retain those values within its configured bounds

### Requirement: Bounded context failure fallback
The system SHALL treat provider-context construction failure or irreducible size
overflow as a non-fatal provider skip. It SHALL retain local diagnostic output,
existing exit status, and existing provider timeout, no-retry, cancellation, and
credential behavior.

#### Scenario: Context cannot be constructed
- **WHEN** provider-context construction raises an error or exceeds a hard total bound after deterministic truncation
- **THEN** the affected provider SHALL not be invoked and the system SHALL render local results with a sanitized provider warning
