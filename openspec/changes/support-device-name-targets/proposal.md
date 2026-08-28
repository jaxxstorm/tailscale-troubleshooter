## Why

The CLI accepts only Tailscale IP literals, forcing users to look up an address
before diagnosing a familiar device such as `kratos`. Device-name targets should
run the same bounded local and configuration workflow without resolving names
through arbitrary public DNS.

## What Changes

- Accept one valid Tailscale device name, including a MagicDNS short name or
  fully qualified device name, wherever an IP target is currently accepted.
- Resolve a device-name target from local Tailscale status before probing and use
  its resolved Tailscale IP for TCP and configuration evaluation.
- Preserve the requested name alongside the resolved address in human and JSON
  results so users can identify what was checked.
- Report unknown or ambiguous device names as a local, actionable resolution
  result without probing a guessed address, calling system/public DNS, or making
  a provider request.
- Keep IP-literal behavior, one-target/one-port limits, read-only commands,
  timeout bounds, external-provider eligibility, and local-only fallback intact.

## Capabilities

### New Capabilities
- `device-name-target-resolution`: Safe local resolution of one Tailscale device
  name to its current Tailscale address for a connectivity request.

### Modified Capabilities
- `local-connectivity-evaluation`: Permit device-name targets and render both
  requested name and resolved address while retaining bounded probe behavior.
- `tailscale-api-configuration-evaluation`: Resolve API configuration evidence
  for a device name's locally verified address rather than requiring an IP-literal
  question target.

## Impact

- Affects request parsing, local status/preflight resolution, Tailscale ping and
  TCP probe inputs, configuration target lookup, renderers, CLI help, and mocked
  unit fixtures.
- No provider request is enabled by a name-resolution failure; providers retain
  their existing redaction and eligibility boundaries.
