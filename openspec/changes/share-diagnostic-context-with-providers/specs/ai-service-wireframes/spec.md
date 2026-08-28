## MODIFIED Requirements

### Requirement: Stateful bounded configuration agent
When API evidence and `NEBIUS_API_KEY` are available, the system SHALL run a
bounded agent loop over allowlisted configuration tools. It SHALL retain prior
redacted tool results in later model inputs, enforce configured maximum turns and
API calls, reject duplicate or invalid calls, and force a final structured
conclusion when the investigation completes or reaches a limit. It SHALL receive
the canonical redacted provider diagnostic context, including collected target
IPs, device names, raw policy, relevant command output, safe local probe status,
and reason categories with existing API evidence; it SHALL weigh device identity,
peer authorization/key state, ACL/grants, routes, and host service/firewall
candidates, and distinguish observed facts from candidates and unresolved checks.
When an interactive renderer is available, it SHALL expose only bounded sanitized
final assistant text incrementally when the Nebius model supports streaming;
tool-call arguments, raw tool results, and intermediate provider payloads SHALL
remain internal. A model without compatible streaming SHALL use the same bounded
synchronous agent behavior.

#### Scenario: Agent requests follow-up evidence
- **WHEN** the model requests an allowed follow-up configuration tool
- **THEN** the system SHALL execute the tool, append its redacted result to the same investigation context, and allow a later turn to use that evidence

#### Scenario: Agent reaches an investigation limit
- **WHEN** the configured turn or API-call limit is reached before a conclusion
- **THEN** the system SHALL stop additional calls and render an inconclusive conclusion with accumulated evidence and unresolved checks

#### Scenario: Full redacted diagnostic context is available
- **WHEN** the Nebius agent is eligible and the collected diagnostic context contains target IPs, device names, policy, or command output
- **THEN** the agent request SHALL include those bounded redacted values and SHALL exclude API keys, auth keys, node keys, cookies, authorization headers, and credential values

#### Scenario: Peer authorization evidence is available
- **WHEN** redacted local probes contain a recognized peer authorization or node-key category
- **THEN** the agent SHALL weigh it with API evidence before recommending an ACL or host-firewall change

#### Scenario: Streaming final agent response
- **WHEN** a streaming-capable model emits a final response without tool calls for an interactive assessment
- **THEN** the system SHALL emit only bounded sanitized assistant text chunks and parse the complete response into the existing structured conclusion

#### Scenario: Streaming model fallback
- **WHEN** a model cannot provide a compatible stream
- **THEN** the system SHALL invoke the existing bounded synchronous path without changing the evidence, tool, timeout, or warning boundaries
