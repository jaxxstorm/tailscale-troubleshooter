## MODIFIED Requirements

### Requirement: Provider activation boundary
The connectivity command SHALL NOT load `.env`, import or construct a Nebius
chat model, or make a provider request before ready local preflight. It SHALL
load and use Tavily only after qualifying local/API evidence and a configured
`TAVILY_API_KEY`; it SHALL load and use Nebius only when `NEBIUS_API_KEY` is
configured after initial API evidence is available. Tavily GitHub retrieval SHALL
remain non-operational. `--debug` and
`TAILSCALE_TROUBLESHOOTER_DEBUG` SHALL only add sanitized lifecycle observation
and SHALL not enable either provider.

#### Scenario: Run without qualifying ACL evidence
- **WHEN** a user runs a connectivity question without qualifying failed local/API ACL evidence
- **THEN** the system SHALL not load Tavily configuration or contact Tavily, including when debug is enabled

#### Scenario: Run without a Nebius key
- **WHEN** a user runs a connectivity question without `NEBIUS_API_KEY`
- **THEN** the system SHALL not contact Nebius, while it MAY retrieve permitted official ACL documentation and record a Nebius skip trace in debug mode

### Requirement: Sanitized configuration conclusion
The agent prompt and final output SHALL use only sanitized local/API evidence,
validated official documentation metadata and excerpts, and policy outcome
metadata. It SHALL exclude raw policy, device selectors, proposed policy
fragments, target IPs, ports, secrets, and uncited sources. The final conclusion
SHALL distinguish observations, candidate configuration causes, confidence,
unresolved checks, and safe next steps; it SHALL not override the local verdict.
When debug tracing is enabled, bounded sanitized model response content and tool
metadata MAY be rendered, but raw prompts, tool arguments, and provider payloads
SHALL remain excluded.

#### Scenario: Agent returns a conclusion
- **WHEN** the model returns its final configuration assessment
- **THEN** the system SHALL render it separately from the local connectivity verdict with the supporting evidence sources

#### Scenario: Policy fragment is available
- **WHEN** local policy analysis produces a review-required fragment
- **THEN** the system SHALL provide Nebius only the sanitized policy outcome and whether a fragment exists, including in debug mode
