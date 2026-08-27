# Future Diagnostic Fixtures

This directory is reserved for sanitized, local test fixtures used by future
diagnostic specifications. It intentionally contains no real Tailscale output,
tailnet identifiers, device names, IP addresses, API keys, auth keys, node
keys, cookies, or user logs.

Future fixtures will cover these cases:

- ACL access denial
- MagicDNS or DNS resolution failure
- Subnet-route failure
- Exit-node failure
- Indeterminate connectivity failure
- Version- or platform-specific regression

Fixtures must be synthetic or thoroughly redacted before they are committed.
Live tailnet, Tavily, and Nebius tests remain opt-in and credential-gated in a
future change.
