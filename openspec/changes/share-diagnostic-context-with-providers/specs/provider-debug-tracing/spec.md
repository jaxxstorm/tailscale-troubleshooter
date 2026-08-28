## MODIFIED Requirements

### Requirement: Sanitized provider lifecycle trace
When debug tracing is enabled, the system SHALL record ordered Tavily and Nebius
lifecycle events for eligibility, skip reason, cache state, invocation, elapsed
time, outcome, and sanitized response or tool metadata. For diagnostic-context
sharing it SHALL record only availability, field-category presence, bounded
size/count metadata, and redaction count. It SHALL record each provider failure
category and SHALL not include credentials, headers, API/auth/node-key material,
raw policy, device selectors, target IPs, device names, unredacted command
output, raw prompts, context values, context digests, cache inputs, or raw
provider payloads.

#### Scenario: Tavily is eligible
- **WHEN** a request qualifies for Tavily documentation retrieval with diagnostic context
- **THEN** the trace SHALL record eligibility, safe context metadata, cache hit or miss, invocation or reuse, elapsed time, and validated source metadata or failure category without retaining context values

#### Scenario: Nebius is invoked
- **WHEN** ready local preflight, API evidence, a configured Nebius key, and diagnostic context permit agent evaluation
- **THEN** the trace SHALL record model invocation, safe context metadata, each bounded tool name and sanitized result category, elapsed time, and bounded sanitized model response text without retaining context values

#### Scenario: Provider is skipped
- **WHEN** Tavily or Nebius is ineligible, unconfigured, lacks API evidence, or has unusable diagnostic context
- **THEN** the trace SHALL record the skip reason without constructing that provider or recording context values
