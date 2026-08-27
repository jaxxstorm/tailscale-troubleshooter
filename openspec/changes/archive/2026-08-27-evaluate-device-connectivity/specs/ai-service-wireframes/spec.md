## MODIFIED Requirements

### Requirement: Future Nebius LangChain model contract
The application SHALL provide a Nebius Token Factory LangChain chat-model
factory that is constructed only when the user supplies `--allow-ai`. The
factory SHALL use `NEBIUS_API_KEY`, default to
`meta-llama/Llama-3.3-70B-Instruct-fast`, and allow selection by `--model` or
`NEBIUS_MODEL`. It SHALL apply the configurable `--ai-timeout`, with a
10-second default and no provider retries. It SHALL report a missing key,
timeout, or provider failure without preventing the local connectivity result
from being rendered.

#### Scenario: AI evaluation is enabled with credentials
- **WHEN** a user supplies `--allow-ai` and `NEBIUS_API_KEY` is configured
- **THEN** the system SHALL create the configured Nebius chat model after local probes complete

#### Scenario: AI evaluation is enabled without credentials
- **WHEN** a user supplies `--allow-ai` and `NEBIUS_API_KEY` is not configured
- **THEN** the system SHALL render the local result and an actionable AI configuration warning without making a provider request

#### Scenario: AI evaluation exceeds its timeout
- **WHEN** a Nebius request exceeds the configured AI timeout
- **THEN** the system SHALL render the local result and an AI timeout warning without retrying the provider request

### Requirement: Inert integration boundary
The connectivity command SHALL NOT load `.env`, import or construct a Nebius
chat model, import or construct a Tavily client, or make an external request
unless `--allow-ai` is supplied. Tavily retrieval SHALL remain non-operational
in this change.

#### Scenario: Run without AI consent
- **WHEN** a user runs a connectivity question without `--allow-ai`
- **THEN** the system SHALL execute only local probes and SHALL not load provider configuration or contact Nebius or Tavily

### Requirement: Sanitized Nebius evidence summary
When AI evaluation is enabled, the system SHALL send Nebius only probe names,
statuses, and sanitized reason categories. It SHALL not send target IPs, ports,
raw command output, environment values, authentication material, or device
identifiers. The rendered model text SHALL be labelled as an evidence summary
and SHALL not override the local verdict or provide root-cause diagnosis.

#### Scenario: Evaluate completed local probes
- **WHEN** local probes complete and AI evaluation is enabled
- **THEN** the system SHALL request a concise evidence summary and render it separately from the local connectivity verdict

#### Scenario: Nebius evaluation fails
- **WHEN** Nebius rejects, times out, or otherwise fails to evaluate the evidence
- **THEN** the system SHALL render the local verdict with an AI warning and retain the local-result exit status
