## Purpose

Retrieve bounded official Tailscale ACL and grants documentation for qualified
connectivity failures and render cited, non-mutating guidance.

## Requirements

### Requirement: Automatic bounded official ACL documentation retrieval
After ready local preflight, the system SHALL retrieve official Tailscale ACL
and grants documentation when the requested connectivity is not established,
sanitized ACL policy evidence is available, source and target device evidence
resolve, and `TAVILY_API_KEY` is configured. It SHALL load the key only at that
point, use a bounded timeout and result limit, perform no retries, and make no
request when the key is absent.

#### Scenario: Qualifying failed connectivity retrieves documentation
- **WHEN** a ready request is not established and the API assessment contains resolved device and ACL policy evidence with `TAVILY_API_KEY` configured
- **THEN** the system SHALL issue one bounded Tavily request for official Tailscale ACL and grants documentation

#### Scenario: Target device is not resolved
- **WHEN** a ready request is not established and the target address does not resolve to a device in the active tailnet
- **THEN** the system SHALL not load `TAVILY_API_KEY` or make a Tavily request and SHALL preserve the device-inventory diagnosis

#### Scenario: Tavily key is absent
- **WHEN** a request qualifies for ACL documentation retrieval but `TAVILY_API_KEY` is absent
- **THEN** the system SHALL preserve local and API output without making a Tavily request and render an actionable retrieval configuration warning

#### Scenario: Connectivity is established
- **WHEN** requested connectivity is established
- **THEN** the system SHALL not load `TAVILY_API_KEY` or make a Tavily request

### Requirement: Sanitized official-domain retrieval query
The system SHALL build Tavily queries only from fixed ACL/grants documentation
intent and sanitized configuration finding categories. It SHALL restrict results
to an allowlist of official Tailscale documentation domains and SHALL not send
IP addresses, device names, user identifiers, raw ACL policy, command output,
credentials, or arbitrary user query text to Tavily.

#### Scenario: Retrieval query is constructed
- **WHEN** ACL documentation retrieval runs
- **THEN** the query and domain filter SHALL contain only fixed official-documentation terms and sanitized finding categories

#### Scenario: Retrieval result is outside the allowlist
- **WHEN** Tavily returns a result whose canonical URL is not an allowed official Tailscale documentation URL
- **THEN** the system SHALL discard that result and SHALL not render or pass it to Nebius

### Requirement: Source-backed ACL and grant remediation guidance
The system SHALL render retrieved source titles and canonical URLs with
evidence-labelled, non-mutating ACL or grant guidance. It SHALL identify
observations, candidate policy guidance, confidence, and unresolved checks, and
it SHALL not claim a policy denial or provide a ready-to-apply tailnet policy
without supporting policy-semantic evidence.

#### Scenario: Official sources are available
- **WHEN** one or more validated official documentation sources are retrieved
- **THEN** human and JSON output SHALL render their titles and URLs alongside a cited candidate ACL or grant review recommendation

#### Scenario: Evidence is insufficient to confirm an ACL denial
- **WHEN** ACL documentation is retrieved without policy-semantic evidence of a denial
- **THEN** the guidance SHALL describe ACL or grant review as a candidate and list unresolved checks rather than asserting that ACLs blocked access

#### Scenario: Tavily retrieval fails
- **WHEN** Tavily times out, rejects authentication, or returns an invalid response
- **THEN** the system SHALL retain local and API evidence, render a sanitized retrieval warning, and preserve the local-result exit status
