## MODIFIED Requirements

### Requirement: Safe initial readiness command
The console command SHALL accept a natural-language connectivity question and
optional connectivity-check options. When invoked with a valid question, it
SHALL run the bounded local connectivity workflow. It SHALL not collect
diagnostics beyond the specified target probes or make an external request
unless an eligible provider is configured. Its non-debug human result SHALL use
evidence-backed plain language, while debug and JSON output SHALL retain their
technical representations.

#### Scenario: Run a connectivity question
- **WHEN** a user invokes the console command with a connectivity question containing one target
- **THEN** the CLI SHALL execute the local connectivity workflow for that target

#### Scenario: Invoke without a question
- **WHEN** a user invokes the console command without a question
- **THEN** the CLI SHALL display usage guidance and exit without running a probe

#### Scenario: Debug preserves technical output
- **WHEN** a user enables debug mode
- **THEN** the CLI SHALL render technical connectivity and configuration evidence rather than the conversational-only result
