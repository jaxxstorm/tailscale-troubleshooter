## MODIFIED Requirements

### Requirement: Future Nebius LangChain model contract
The application SHALL provide a Nebius Token Factory LangChain chat-model
factory that is constructed only when the user supplies `--allow-ai`. The
factory SHALL use `NEBIUS_API_KEY` with the Token Factory API endpoint
`https://api.tokenfactory.nebius.com/v1/`, default to
`deepseek-ai/DeepSeek-V4-Flash`, allow `--model` or `NEBIUS_MODEL`, and
apply `--ai-timeout` with a 30-second default and no provider retries. It SHALL report missing
credentials, timeout, or provider failure without preventing local results from
being rendered.

#### Scenario: Agent evaluation is enabled with credentials
- **WHEN** a user supplies `--allow-ai` and required credentials
- **THEN** the system SHALL construct the configured Nebius model after initial API evidence is available

#### Scenario: AI consent is absent
- **WHEN** a user does not supply `--allow-ai`
- **THEN** the system SHALL collect permitted local API evidence without constructing a Nebius model

#### Scenario: Nebius rejects the API key
- **WHEN** Nebius returns an authentication failure after AI evaluation is authorized
- **THEN** the system SHALL preserve local and API evidence and render an actionable warning that identifies `NEBIUS_API_KEY` as rejected

### Requirement: Inert integration boundary
The connectivity command SHALL NOT load `.env`, import or construct a Nebius
chat model, import or construct a Tavily client, or make an external request
unless its corresponding explicit consent flag is supplied. Tailscale API
collection SHALL begin after ready local preflight; Tavily retrieval SHALL remain
non-operational.

#### Scenario: Run without AI consent
- **WHEN** a user runs a connectivity question without `--allow-ai`
- **THEN** the system SHALL collect permitted local API evidence without loading provider configuration or contacting Nebius or Tavily

### Requirement: Stateful bounded configuration agent
When API evidence is available and AI evaluation is authorized, the system SHALL
run a bounded agent loop over allowlisted configuration tools. It SHALL retain
prior sanitized tool results in later model inputs, enforce configured maximum
turns and API calls, reject duplicate or invalid calls, and force a final
structured conclusion when the investigation completes or reaches a limit.

#### Scenario: Agent requests follow-up evidence
- **WHEN** the model requests an allowed follow-up configuration tool
- **THEN** the system SHALL execute the tool, append its sanitized result to the same investigation context, and allow a later turn to use that evidence

#### Scenario: Agent reaches an investigation limit
- **WHEN** the configured turn or API-call limit is reached before a conclusion
- **THEN** the system SHALL stop additional calls and render an inconclusive conclusion with accumulated evidence and unresolved checks

### Requirement: Sanitized configuration conclusion
The agent prompt and final output SHALL use only sanitized local and API evidence.
The final conclusion SHALL distinguish observations, candidate configuration
causes, confidence, unresolved checks, and safe next steps; it SHALL not expose
secrets or assert a cause without supporting evidence.

#### Scenario: Agent returns a conclusion
- **WHEN** the model returns its final configuration assessment
- **THEN** the system SHALL render it separately from the local connectivity verdict with the supporting evidence sources
