## Purpose

Define opt-in, sanitized observability and bounded result reuse for Tavily and
Nebius provider work.

## Requirements

### Requirement: Explicit provider debug activation
The CLI SHALL enable provider debug tracing only when the user supplies `--debug`
or `TAILSCALE_TROUBLESHOOTER_DEBUG` is truthy. Debug activation SHALL NOT load a
provider credential, construct a provider client, make a provider request, or
change the local connectivity verdict or exit status.

#### Scenario: Debug is disabled
- **WHEN** a user omits `--debug` and `TAILSCALE_TROUBLESHOOTER_DEBUG` is unset or false
- **THEN** the system SHALL not collect or render provider trace events

#### Scenario: Debug is enabled by environment
- **WHEN** `TAILSCALE_TROUBLESHOOTER_DEBUG` is truthy without `--debug`
- **THEN** the system SHALL collect the same provider trace events as explicit debug mode

### Requirement: Sanitized provider lifecycle trace
When debug tracing is enabled, the system SHALL record ordered Tavily and Nebius
lifecycle events for eligibility, skip reason, cache state, invocation, elapsed
time, outcome, and sanitized response or tool metadata. It SHALL record each
provider failure category and SHALL not include credentials, headers, raw policy,
device selectors, unredacted command output, raw prompts, or raw provider
payloads.

#### Scenario: Tavily is eligible
- **WHEN** a request qualifies for Tavily documentation retrieval
- **THEN** the trace SHALL record eligibility, cache hit or miss, invocation or reuse, elapsed time, and validated source metadata or failure category

#### Scenario: Nebius is invoked
- **WHEN** ready local preflight, API evidence, and a configured Nebius key permit agent evaluation
- **THEN** the trace SHALL record model invocation, each bounded tool name and sanitized result category, elapsed time, and bounded sanitized model response text

#### Scenario: Provider is skipped
- **WHEN** Tavily or Nebius is ineligible, unconfigured, or lacks API evidence
- **THEN** the trace SHALL record the skip reason without constructing that provider

### Requirement: Debug rendering
The system SHALL render debug traces to stderr for human output and as a
`debug_trace` field for `--json` output. It SHALL preserve normal output shape
when debug is disabled and SHALL not change exit status in either mode.

#### Scenario: Human debug output
- **WHEN** a user supplies `--debug` without `--json`
- **THEN** the system SHALL render a compact ordered trace to stderr and retain the connectivity result on stdout

#### Scenario: JSON debug output
- **WHEN** a user supplies both `--debug` and `--json`
- **THEN** the system SHALL include the structured trace in `debug_trace` and SHALL not write trace events to stderr

### Requirement: Bounded private provider cache
The system SHALL cache only validated Tavily sources and sanitized Nebius response
metadata in a private, TTL-bound local cache. It SHALL use versioned opaque keys,
record cache hit, miss, expiry, write, and unavailable states in debug traces,
and treat cache failures as non-fatal.

#### Scenario: Cache hit
- **WHEN** a valid unexpired cache entry exists for an eligible provider request
- **THEN** the system SHALL reuse the validated cached result without a provider request and record a cache hit

#### Scenario: Cache entry is invalid or expired
- **WHEN** a cache entry is invalid or expired
- **THEN** the system SHALL discard it, record the reason, and continue with a bounded provider request when otherwise eligible
