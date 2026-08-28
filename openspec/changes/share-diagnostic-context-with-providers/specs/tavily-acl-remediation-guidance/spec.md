## MODIFIED Requirements

### Requirement: Automatic bounded official ACL documentation retrieval
After ready local preflight, the system SHALL retrieve official Tailscale
documentation only when bounded configuration assessment identifies a relevant
redacted documentation topic and `TAVILY_API_KEY` is configured. Topics SHALL be
limited to ACL/grants, peer identity or node authorization, routing, and host
firewall or service guidance. It SHALL load the key only at that point, use a
bounded timeout and result limit, perform no retries, and make no request when the
key is absent.

#### Scenario: Agent selects relevant official guidance
- **WHEN** bounded agent evidence identifies an eligible documentation topic and `TAVILY_API_KEY` is configured
- **THEN** the system SHALL issue one bounded Tavily request for the corresponding fixed official Tailscale documentation query

#### Scenario: Target device is not resolved
- **WHEN** a ready request is not established and the target address does not resolve to a device in the active tailnet
- **THEN** the system SHALL preserve the device-inventory diagnosis and SHALL not retrieve ACL documentation

#### Scenario: Tavily key is absent
- **WHEN** a request qualifies for official documentation retrieval but `TAVILY_API_KEY` is absent
- **THEN** the system SHALL preserve local and API output without making a Tavily request and render an actionable retrieval configuration warning

#### Scenario: Connectivity is established
- **WHEN** requested connectivity is established
- **THEN** the system SHALL not load `TAVILY_API_KEY` or make a Tavily request

### Requirement: Contextual official-domain retrieval query
The system SHALL build Tavily requests from a fixed documentation topic and the
canonical redacted provider diagnostic context. The context portion SHALL include
bounded collected target IPs, device names, raw policy, and relevant command
output, while excluding API keys, auth keys, node keys, cookies, authorization
headers, credential values, arbitrary user query text, and uncollected data. The
system SHALL restrict results to an allowlist of official Tailscale documentation
domains.

#### Scenario: Retrieval query includes diagnostic context
- **WHEN** official documentation retrieval runs with collected diagnostic context
- **THEN** the request SHALL contain the fixed topic and bounded redacted diagnostic context without forbidden credential or node-key material

#### Scenario: Retrieval result is outside the allowlist
- **WHEN** Tavily returns a result whose canonical URL is not an allowed official Tailscale documentation URL
- **THEN** the system SHALL discard that result and SHALL not render or pass it to Nebius
