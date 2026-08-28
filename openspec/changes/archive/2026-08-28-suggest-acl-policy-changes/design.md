## Context

The CLI can resolve both devices, retrieve the tailnet policy, and cite ACL
documentation, but today it reduces policy evidence to counts. It cannot tell
whether a requested TCP flow matches an existing accept rule or produce a
reviewable policy change. This change adds a deterministic local policy evaluator
for a deliberately narrow, auditable ACL subset; raw policy and device metadata
remain in-process.

## Goals / Non-Goals

**Goals:**

- Evaluate a resolved source device, target device, and requested TCP port
  against supported ACL accept rules or direct grants before treating policy as a
  candidate cause.
- Render an exact, minimal ACL rule fragment only when the evaluator finds no
  matching allow and derives one unambiguous safe source selector and target
  destination selector.
- Explain matching allow rules, missing allow candidates, and unsupported or
  ambiguous policy conditions with confidence and next steps.
- Link the existing official Tailscale ACL documentation without sending raw
  policy, device identities, or suggested policy text externally.

**Non-Goals:**

- Applying, validating, or simulating a policy change against a tailnet.
- Full Tailscale policy-language interpretation, complex grants, SSH rules,
  posture semantics, groups, ipsets, autogroups, tests, or policy ordering
  beyond the supported ACL subset.
- Generating a change when the source or target selector is ambiguous.
- Sending raw ACLs, user identities, tags, device names, IPs beyond the
  user-supplied target, or suggested fragments to Tavily or Nebius.

## Decisions

### Evaluate a conservative ACL subset locally

The evaluator will parse the already fetched policy locally and recognize only
ACL `accept` rules with array-valued `src` and `dst` selectors, plus direct
grants with array-valued `src`, `dst`, and `ip` selectors. It will determine
whether a rule matches the resolved device selectors and requested TCP port. Any
unsupported field, selector form, complex grant, posture requirement, or
ambiguous device identity produces an indeterminate result rather than a denial
claim.

Full policy simulation was rejected because it would require tracking the entire
Tailscale policy language and could turn incomplete interpretation into unsafe
advice. Nebius interpretation was rejected because raw policy cannot leave the
process and a model cannot provide a reliable authorization decision.

### Emit a patch only from unambiguous local selectors

For a supported no-match result, the evaluator selects a source tag or local
user selector and a target tag or the user-supplied target IP, only when exactly
one safe selector exists for each side. It renders either a JSON ACL `accept`
rule or direct grant fragment matching the active policy style, limited to the
requested port, and labels it a proposed addition requiring policy-admin review.
If there are zero or multiple selectors, it provides the precise missing identity
condition instead of emitting placeholders or an over-broad rule.

The patch remains local output. Tavily citations document syntax and review;
Nebius receives only the outcome category and whether a cited recommendation is
available, never selectors or the fragment.

### Give policy analysis priority over generic guidance

For resolved source/target devices and failed connectivity, local policy analysis
runs before Tavily guidance. A matching supported allow reports that the current
ACL subset permits the flow and directs investigation to unresolved layers. A
supported no-match with a proposed fragment is the primary diagnosis. Generic
ACL documentation remains a fallback for indeterminate policy evaluation.

### Preserve existing CLI semantics

No new consent, interactive prompt, or exit code is introduced. Local probe
status remains authoritative. Human and JSON output add a distinct policy
analysis section containing outcome, evidence, confidence, proposed fragment
when available, citations, and unresolved checks.

## Risks / Trade-offs

- [Policy language is richer than the supported subset] -> Return indeterminate
  with the unsupported construct and no patch.
- [A minimal fragment could still be operationally over-broad] -> Require one
  unambiguous selector per side, requested-port-only destination, explicit
  review wording, and no automatic application.
- [Policy selector data may be sensitive] -> Keep it local, render only the
  minimum selector needed for the patch, and exclude it from Tavily/Nebius.
- [A matching allow does not prove end-to-end connectivity] -> State that ACLs
  in the supported subset permit the flow and retain non-policy unresolved checks.

## Migration Plan

1. Retain raw policy and minimal local device selector metadata only inside the
   configuration investigator and add a pure policy evaluator with fixtures.
2. Add typed analysis results and human/JSON rendering, then prioritize them
   over generic ACL documentation guidance.
3. Constrain Tavily/Nebius contexts to outcome metadata and existing citations.
4. Verify matching, missing, ambiguous, malformed, unsupported, and no-patch
   cases with mocked policy/device fixtures; preserve live tests as opt-in.

Rollback removes the policy evaluator and returns to cited generic ACL guidance.
No tailnet configuration or persisted data changes.

## Open Questions

- Confirm the Tailscale device API fields that reliably expose local user and
  tag selectors for the configured key scope.
- Confirm the minimal supported selector set against the current ACL syntax
  documentation before implementation.
