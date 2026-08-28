## MODIFIED Requirements

### Requirement: Future Tavily retrieval contract
The application SHALL provide a typed Tavily adapter for bounded official
Tailscale ACL and grants documentation retrieval. The adapter SHALL be
constructed only after ready local/API evidence qualifies a non-established
request and `TAVILY_API_KEY` is configured. It SHALL return typed source title,
canonical URL, and bounded excerpt records without reading the key, constructing
a client, or making a request before qualification.

#### Scenario: Reference the retrieval contract without credentials
- **WHEN** application code or a test imports and references the Tavily retrieval contract
- **THEN** no API key SHALL be read, no Tavily client SHALL be constructed, and no network request SHALL occur

#### Scenario: Qualifying evidence constructs the retrieval adapter
- **WHEN** ready local/API evidence qualifies a non-established request and `TAVILY_API_KEY` is configured
- **THEN** the system SHALL construct the Tavily adapter and retrieve only bounded official ACL or grants documentation

### Requirement: Inert integration boundary
The connectivity command SHALL NOT load `.env`, import or construct a Nebius
chat model, or make a provider request before ready local preflight. It SHALL
load and use Tavily only after qualifying local/API evidence and a configured
`TAVILY_API_KEY`; it SHALL load and use Nebius only when `--allow-ai` is
supplied. Tavily GitHub retrieval SHALL remain non-operational.

#### Scenario: Run without qualifying ACL evidence
- **WHEN** a user runs a connectivity question without qualifying failed local/API ACL evidence
- **THEN** the system SHALL not load Tavily configuration or contact Tavily

#### Scenario: Run without AI consent
- **WHEN** a user runs a connectivity question without `--allow-ai`
- **THEN** the system SHALL not load provider configuration or contact Nebius, while it MAY retrieve permitted official ACL documentation

### Requirement: Deferred external-data behavior
Official Tailscale ACL and grants documentation retrieval SHALL follow the
requirements in this specification and the Tavily ACL remediation specification.
Tavily GitHub retrieval SHALL remain deferred until a later change specifies
version-aware bug investigation, Tailscale-org scoping, and source-correlation
behavior. Nebius evaluation SHALL follow the requirements in this specification.

#### Scenario: Inspect the Tavily integration boundary
- **WHEN** a maintainer inspects the Tavily integration boundary
- **THEN** it SHALL contain concrete bounded official-documentation retrieval and SHALL NOT include Tailscale GitHub retrieval
