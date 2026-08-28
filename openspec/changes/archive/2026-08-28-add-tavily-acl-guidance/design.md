## Context

The CLI already produces local reachability evidence and a sanitized Tailscale
API configuration assessment, but it does not turn available ACL or grant
evidence into current, source-backed remediation guidance. The repository has a
typed Tavily boundary but no retrieval implementation. This change activates
official-documentation retrieval only; it does not perform GitHub research or
modify policy.

## Goals / Non-Goals

**Goals:**

- Automatically retrieve bounded official Tailscale ACL and grants
  documentation after ready preflight, non-established connectivity, and
  available ACL policy evidence when `TAVILY_API_KEY` is configured.
- Render cited documentation and non-mutating, evidence-labelled ACL or grant
  review guidance in human and JSON output.
- Keep local evidence, redaction, Tavily retrieval, optional Nebius synthesis,
  and rendering independently testable.
- Preserve useful local/API-only output, exit codes, and non-fatal warnings
  when a key is missing or Tavily fails.

**Non-Goals:**

- Changing ACLs, grants, devices, posture, routes, or any tailnet state.
- Claiming that an ACL blocks traffic without policy-semantic evidence.
- Transmitting IP addresses, device names, raw ACL documents, secrets, or raw
  command output to Tavily or Nebius.
- Tavily GitHub search, general bug investigation, interactive prompts, or a
  Tavily consent flag.

## Decisions

### Activate Tavily automatically after qualifying evidence

The CLI will not expose `--allow-tavily`. After ready local preflight and API
assessment, it will load `TAVILY_API_KEY` and retrieve documentation only when
the requested connectivity is not established and sanitized ACL policy evidence
is available. A missing key produces no request and an actionable warning;
Tavily failures are warnings that preserve all local and API output.

This matches automatic Tailscale API collection and avoids requiring an
unnecessary extra flag for public documentation retrieval. Loading or querying
Tavily before qualifying evidence was rejected because it adds an external call
to successful and local-only workflows without a remediation need.

### Prioritize deterministic device-inventory findings

When the active tailnet API cannot resolve the requested target address to a
device, the assessment will render a medium-confidence candidate that the target
address is stale, belongs to a different tailnet, or is not currently a managed
device. This is stronger evidence than an ACL candidate, so ACL documentation
retrieval is skipped until source and target device evidence resolve.

The CLI still labels this as a candidate because a device can be absent for
other reasons, such as API visibility or address rotation. It must list the
appropriate tailnet/device identity check rather than claim a confirmed cause.

### Use a fixed, official-domain ACL documentation query

The retrieval adapter accepts only a fixed ACL/grants documentation intent and
builds a bounded query from fixed vocabulary plus sanitized finding categories.
It restricts results to official Tailscale documentation domains, uses a short
timeout, requests a small fixed result count, and performs no retries. It
returns title, canonical URL, and a bounded excerpt suitable for deterministic
guidance or optional Nebius context.

Arbitrary user queries, URLs, domains, and Tavily search options were rejected
because they could leak diagnostic data or produce unsourced remediation.

### Render evidence, citations, and candidate policy guidance separately

A new remediation record contains retrieved sources, the observed evidence
categories that triggered it, candidate guidance, confidence, and unresolved
checks. Human output lists source titles and URLs; JSON retains the same public
fields. The CLI may suggest reviewing an ACL or grant that permits the verified
source-to-target direction and requested protocol/port, but labels that as a
candidate policy shape requiring administrator review and links the official
documentation. It never emits a ready-to-apply tailnet policy, executes a
change, or says the candidate is confirmed without supporting evidence.

The optional Nebius agent receives only source metadata, bounded public
excerpts, and sanitized evidence. It cannot make Tavily requests or introduce
new citations. Direct deterministic rendering remains available without Nebius.

### Preserve CLI and service failure boundaries

The CLI adds bounded Tavily timeout and result-limit options, but no interactive
prompt and no new exit code. Local connectivity controls the exit status.
Provider construction occurs only after ready local/API evidence; all provider
calls are injectable so timeout, authentication, malformed-result, redaction,
and citation behavior can be tested without credentials.

## Risks / Trade-offs

- [Public retrieval occurs automatically when a key is present] -> Restrict it
  to qualifying failed requests, fixed official-domain queries, and sanitized
  inputs.
- [Documentation cannot prove a tailnet-specific policy denial] -> Distinguish
  observed evidence, candidates, and unresolved checks in every result.
- [Tavily returns stale or irrelevant material] -> Bound result count, retain
  canonical URLs, and require official Tailscale documentation sources.
- [Retrieved text could influence model output] -> Bound excerpts and send only
  retrieved source metadata/excerpts after deterministic validation.
- [Provider latency or failure delays a CLI run] -> Use bounded timeout, no
  retries, and retain local/API output with a warning.

## Migration Plan

1. Add a read-only Tavily documentation adapter, remediation models, and
   redaction/source validation tests.
2. Integrate qualifying automatic retrieval and cited remediation rendering in
   human and JSON CLI output, with documented `TAVILY_API_KEY` setup and limits.
3. Optionally expose sanitized source context to the existing Nebius assessment
   without changing local verdicts or permitting provider-controlled retrieval.
4. Verify local-only, missing-key, success, malformed-result, timeout, and
   provider-failure paths with mocked tests; keep live Tavily validation opt-in.

Rollback removes the retrieval/remediation layer and restores API-only
configuration assessment. No configuration or persisted data migration is
required.

## Open Questions

- Confirm the current official Tailscale documentation host allowlist supported
  by Tavily's domain filter before implementation.
- Confirm whether the installed Tavily package can enforce a per-request timeout
  or needs a small direct client adapter.
