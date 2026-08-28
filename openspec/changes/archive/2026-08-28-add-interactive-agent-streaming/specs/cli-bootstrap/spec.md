## MODIFIED Requirements

### Requirement: Safe initial readiness command
The console command SHALL accept a natural-language connectivity question and
optional connectivity-check options. When invoked with a valid question, it
SHALL run the bounded local connectivity workflow. It SHALL not collect
diagnostics beyond the specified target probes or make an external request
unless an eligible provider is configured. For interactive human output, it
SHALL render concise sanitized configuration-progress milestones and permitted
final assistant text while preserving the final local result. It SHALL suppress
live progress for `--json` and non-interactive output.

#### Scenario: Run a connectivity question
- **WHEN** a user invokes the console command with a connectivity question containing one target
- **THEN** the CLI SHALL execute the local connectivity workflow for that target

#### Scenario: Invoke without a question
- **WHEN** a user invokes the console command without a question
- **THEN** the CLI SHALL display usage guidance and exit without running a probe

#### Scenario: Interactive configuration assessment
- **WHEN** an interactive terminal runs a request that reaches configuration assessment
- **THEN** the CLI SHALL display concise sanitized milestones before the final result

#### Scenario: Machine-readable output
- **WHEN** a user supplies `--json`
- **THEN** the CLI SHALL emit one valid JSON document without live progress output
