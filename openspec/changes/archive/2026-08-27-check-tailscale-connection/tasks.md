## 1. Local State Collection

- [x] 1.1 Add typed local Tailscale preflight result models for ready, inactive, unavailable, indeterminate, and tailnet-mismatch states.
- [x] 1.2 Implement one timeout-bound, shell-free `tailscale status --json` collector that classifies missing executables, command failures, timeouts, malformed JSON, backend state, and tailnet name.
- [x] 1.3 Add synthetic, sanitized status JSON fixtures for ready, logged-out, inactive, malformed, and tailnet-mismatch cases.

## 2. Preflight-Gated Workflow

- [x] 2.1 Run preflight after question validation and before Tailscale ping, TCP, dotenv, or Nebius work.
- [x] 2.2 Add `--tailnet` expected-tailnet validation and skip target probes when the local state is non-ready.
- [x] 2.3 Render human and JSON local-state results with tailnet identity when available, safe next-step guidance, and exit status 1 without claiming the target is unreachable.
- [x] 2.4 Update CLI help and README to document local preflight, `--tailnet`, and the fact that no configuration is changed.

## 3. Tests and Verification

- [x] 3.1 Add mocked unit tests for status collector success, inactive/logged-out state, unavailable daemon, timeout, malformed JSON, and tailnet identity handling.
- [x] 3.2 Add CLI tests proving non-ready preflight prevents ping, TCP, dotenv, and Nebius evaluation; test ready and tailnet-match paths continue the existing workflow.
- [x] 3.3 Keep provider and live-tailnet tests opt-in, then run formatting, linting, default tests, both CLI help paths, and strict OpenSpec validation.
