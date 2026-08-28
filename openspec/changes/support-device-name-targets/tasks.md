## 1. Target Parsing and Local Resolution

- [x] 1.1 Extend request parsing to accept exactly one validated short device name or exact MagicDNS FQDN alongside existing IP literals, while preserving port extraction and rejection of missing, invalid, or multiple targets.
- [x] 1.2 Extend the existing local status preflight model with a minimal peer name/MagicDNS name to Tailscale-IP index and add a pure resolver that returns one resolved IP or stable unknown/ambiguous/no-address reasons.
- [x] 1.3 Add mocked status and parser tests for case-insensitive short names, exact FQDNs, IPv4/IPv6 literals, invalid names, duplicate names, missing addresses, and mixed IP/name targets.

## 2. Bounded Workflow Integration

- [x] 2.1 Resolve valid device-name requests after ready preflight and before target-specific work; represent requested and resolved target identity without changing the IP-only request path.
- [x] 2.2 Use the resolved Tailscale IP for the one `tailscale ping`, optional TCP connection, API target-device lookup, and policy evaluation; do not use system/public DNS.
- [x] 2.3 Render requested and resolved targets in human and JSON output, and render unknown/ambiguous device names as an actionable exit-1 local result without probes or provider/API credential loading.
- [x] 2.4 Update CLI help and README examples to document IP, short-name, and MagicDNS FQDN targeting plus the local-resolution boundary.

## 3. Regression Coverage and Verification

- [x] 3.1 Add mocked CLI/configuration tests confirming a resolved name uses its local Tailscale IP and preserves normal policy/provider eligibility only after successful resolution.
- [x] 3.2 Add mocked CLI tests confirming unresolved and ambiguous names make no ping, TCP, API, Tavily, or Nebius call and preserve JSON/human safety boundaries.
- [x] 3.3 Run targeted and full default tests without a real tailnet or provider credentials, formatter, linter, both CLI help forms, `openspec validate support-device-name-targets --strict`, and `git diff --check`.
