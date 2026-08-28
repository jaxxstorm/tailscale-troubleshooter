## Context

`ConnectivityRequest.target` is currently a parsed IP literal. The CLI first
collects local `tailscale status --json` preflight, then sends that IP to one
`tailscale ping`, an optional TCP socket, and scoped API device resolution.
Accepting arbitrary hostnames would let the TCP probe use system DNS and leave the
active tailnet, which violates the CLI's one-target local diagnostic boundary.

Tailscale status already provides peer host names, MagicDNS names, and Tailscale
IPs. It can therefore resolve a name without a new command, provider request, or
DNS lookup.

## Goals / Non-Goals

**Goals:**

- Accept one device short name such as `kratos` or a fully qualified MagicDNS
  device name alongside existing IPv4/IPv6 targets.
- Resolve a valid name only from the ready local status snapshot to one current
  Tailscale IP before ping, TCP, or API collection.
- Preserve both requested name and resolved IP in human/JSON results and retain
  the IP as the internal configuration-policy target.
- Return a bounded, actionable local result for unknown or ambiguous names.

**Non-Goals:**

- General DNS, public hostname, subnet host, URL-hostname, or DNS configuration
  troubleshooting.
- Fuzzy matching, choosing an arbitrary peer, interactive disambiguation, or
  additional status/API requests.
- Changing provider activation, policy evaluation semantics, or probe limits.

## Decisions

### Parse strict target forms, defer name resolution

The parser accepts exactly one canonical IP literal or one syntactically valid
device-name token. A name supports lower/upper-case letters, digits, hyphens,
and dot-separated labels, including an optional trailing dot; it is normalized
for case-insensitive matching. A question containing more than one target of
either form or an invalid target remains an input error (exit 2).

Name resolution happens after ready preflight, not in parsing, because the local
status snapshot is the authority. The request model retains the user-facing
target text and adds an optional resolved Tailscale IP used by probes/API code.
Treating names as OS hostnames or resolving during parsing was rejected because
it could make unbounded system or public DNS traffic before local readiness.

### Resolve only from the existing status snapshot

Extend preflight status parsing to retain a minimal peer-name-to-Tailscale-IP
index from local `Self` and peer entries. Match an entered short name against a
peer hostname and an entered FQDN against its MagicDNS name, case-insensitively
and without suffix guessing. Resolution succeeds only with exactly one valid
Tailscale IP. An IP-literal target is already resolved to itself.

If the name is unknown, ambiguous, or has no valid Tailscale IP, render a
not-established local result with a stable resolution reason and exit 1. Do not
run `tailscale ping`, TCP, API, Tavily, or Nebius work. Reusing the preflight
snapshot avoids another command and keeps name evidence local.

### Probe and render resolved identity

`tailscale ping`, TCP socket creation, configuration device lookup, and policy
evaluation use the resolved IP. Human output identifies the requested device
name and, on success, the resolved address. JSON exposes `requested_target` and
`resolved_target` while preserving the existing `target` field as the effective
probe target for IP-only consumers.

The prior model of replacing the input target with the IP was rejected because
it loses the name users supplied and prevents a clear unresolved-name result.

### Existing fallback boundaries

The status command's existing timeout/error behavior remains unchanged. A
non-ready preflight wins over name resolution, so no target-specific resolution
claim is made. Name resolution failure is not provider-eligible and keeps the
normal local-only result format; no retries, cancellation changes, or source
collection are added.

## Risks / Trade-offs

- [Status data does not contain an offline or otherwise unknown peer] -> Report
  `device_name_not_found` with a safe check for spelling, MagicDNS, and tailnet
  membership rather than guessing.
- [Duplicate short names exist] -> Require exactly one match and report
  `device_name_ambiguous`; users can supply the exact FQDN or IP.
- [A peer has multiple addresses] -> Use one valid Tailscale IP deterministically
  and retain IPv6 IP-literal behavior; do not select a non-Tailscale address.
- [Existing JSON consumers expect only `target`] -> Preserve `target` as the
  effective address and add fields rather than removing/renaming it.

## Migration Plan

1. Add target-form parsing and pure status-index resolution tests.
2. Thread resolved target identity through preflight, collection, renderers, and
   configuration lookup with mocked status/API/probe dependencies.
3. Update help/README and run default tests, formatting/lint, CLI help, strict
   OpenSpec validation, and whitespace checks.
4. Roll back by accepting only IP literals and ignoring name index fields; the
   existing IP workflow remains unchanged.

## Open Questions

- None. Short hostnames and exact MagicDNS FQDNs are supported; unqualified
  domain suffix guessing is intentionally out of scope.
