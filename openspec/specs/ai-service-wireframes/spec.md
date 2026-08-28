## Purpose

Define bounded Tavily documentation retrieval and Nebius Token Factory
integration for sanitized Tailscale configuration assessments.

## Requirements

### Requirement: Tavily ACL documentation retrieval contract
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

### Requirement: Nebius LangChain model contract
The application SHALL provide a Nebius Token Factory LangChain chat-model factory
that is constructed automatically after ready local preflight and initial API
evidence when `NEBIUS_API_KEY` is configured. The factory SHALL use
`NEBIUS_API_KEY` with `https://api.tokenfactory.nebius.com/v1/`, default to
`deepseek-ai/DeepSeek-V4-Flash`, allow `--model` or `NEBIUS_MODEL`, and apply a
30-second `--ai-timeout` default with no provider retries. It SHALL report
missing credentials, authentication failures, timeouts, or provider failure
without preventing local results from being rendered.

#### Scenario: Agent evaluation is enabled with credentials
- **WHEN** ready local preflight and initial API evidence are available with required credentials
- **THEN** the system SHALL construct the configured Nebius model after initial API evidence is available

#### Scenario: Nebius key is absent
- **WHEN** `NEBIUS_API_KEY` is not configured
- **THEN** the system SHALL collect permitted local/API/Tavily evidence without constructing a Nebius model

#### Scenario: Nebius rejects the API key
- **WHEN** Nebius returns an authentication failure after AI evaluation is authorized
- **THEN** the system SHALL preserve local and API evidence and render an actionable warning that identifies `NEBIUS_API_KEY` as rejected

### Requirement: Provider activation boundary
The connectivity command SHALL NOT load `.env`, import or construct a Nebius
chat model, or make a provider request before ready local preflight. It SHALL
load and use Tavily only after qualifying local/API evidence and a configured
`TAVILY_API_KEY`; it SHALL load and use Nebius only when `NEBIUS_API_KEY` is
configured after initial API evidence is available. Tavily GitHub retrieval SHALL
remain non-operational. `--debug` and `TAILSCALE_TROUBLESHOOTER_DEBUG` SHALL
only add sanitized lifecycle observation and SHALL not independently enable a
provider.

#### Scenario: Run without qualifying ACL evidence
- **WHEN** a user runs a connectivity question without qualifying failed local/API ACL evidence
- **THEN** the system SHALL not load Tavily configuration or contact Tavily, including when debug is enabled

#### Scenario: Run without a Nebius key
- **WHEN** a user runs a connectivity question without `NEBIUS_API_KEY`
- **THEN** the system SHALL not contact Nebius, while it MAY retrieve permitted official ACL documentation and record a Nebius skip trace in debug mode

### Requirement: Stateful bounded configuration agent
When API evidence and `NEBIUS_API_KEY` are available, the system SHALL run a
bounded agent loop over allowlisted configuration tools. It SHALL retain prior
sanitized tool results in later model inputs, enforce configured maximum turns
and API calls, reject duplicate or invalid calls, and force a final structured
conclusion when the investigation completes or reaches a limit. When an
interactive renderer is available, it SHALL expose only bounded sanitized final
assistant text incrementally when the Nebius model supports streaming; tool-call
arguments, raw tool results, and intermediate provider payloads SHALL remain
internal. A model without compatible streaming SHALL use the same bounded
synchronous agent behavior.

#### Scenario: Agent requests follow-up evidence
- **WHEN** the model requests an allowed follow-up configuration tool
- **THEN** the system SHALL execute the tool, append its sanitized result to the same investigation context, and allow a later turn to use that evidence

#### Scenario: Agent reaches an investigation limit
- **WHEN** the configured turn or API-call limit is reached before a conclusion
- **THEN** the system SHALL stop additional calls and render an inconclusive conclusion with accumulated evidence and unresolved checks

#### Scenario: Streaming final agent response
- **WHEN** a streaming-capable model emits a final response without tool calls for an interactive assessment
- **THEN** the system SHALL emit only bounded sanitized assistant text chunks and parse the complete response into the existing structured conclusion

#### Scenario: Streaming model fallback
- **WHEN** a model cannot provide a compatible stream
- **THEN** the system SHALL invoke the existing bounded synchronous path without changing the evidence, tool, timeout, or warning boundaries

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

### Requirement: Deferred GitHub research
Tavily GitHub retrieval SHALL remain deferred until a later change specifies
version-aware bug investigation, Tailscale-org scoping, and source-correlation
behavior.

#### Scenario: Inspect the retrieval integration
- **WHEN** a maintainer inspects the Tavily integration boundary
- **THEN** it SHALL contain concrete bounded official-documentation retrieval and SHALL NOT include Tailscale GitHub retrieval
