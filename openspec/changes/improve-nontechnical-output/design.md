## Context

The CLI has a reliable local verdict, conservative policy analysis, cited
guidance, and optional provider synthesis. Its default Rich result currently
leads with raw evidence categories and technical caveats, which makes a failed
request difficult to act on for an operator who does not know Tailscale policy.

## Goals / Non-Goals

**Goals:**
- Make non-debug human output answer the user's connection question first.
- Explain only evidence-backed supported causes in plain language.
- Present an eligible ACL/grant fragment as a review-required fix, with clear
  next checks when it is uncertain or does not apply.
- Preserve technical debug output, JSON, local verdict authority, and exit
  status exactly as they are today.

**Non-Goals:**
- Inferring a root cause from failed probes alone or changing the local policy
  evaluator's supported subset.
- Applying, testing, or validating any proposed policy change.
- Sending more data to Tavily or Nebius, or asking an LLM to produce the default
  narrative.

## Decisions

### Use deterministic narrative rendering

A dedicated renderer will combine `ConnectivityEvaluation` and public
configuration outcomes into a short fixed-order narrative: what was requested,
what was observed, the supported explanation when present, a safe next action,
and unresolved checks. This avoids model variability and lets every sentence be
mapped to local evidence.

Using the Nebius conclusion as the primary explanation was rejected because the
provider is optional and may not convert a candidate into a confirmed cause.

### Elevate only supported high-confidence policy findings

`missing_allow` with high confidence may be described as a restrictive policy
candidate: the supported local policy subset has no matching allow. The renderer
will not say the ACL is definitively the cause. It will show the existing scoped
fragment as a review-required recommendation and state that it is not applied.
Matching allow and indeterminate outcomes direct users to the next unresolved
layer instead of presenting a policy fix.

### Preserve technical modes

The CLI will select the conversational renderer only for normal human output.
`--debug` retains the existing technical evidence and debug trace, while
`--json` keeps its unchanged public schema. This makes the new experience safe
for scripts and lets advanced operators retain full evidence context.

## Risks / Trade-offs

- [Friendly phrasing overstates evidence] -> Bind each cause phrase to an
  explicit policy outcome and confidence; use candidate language otherwise.
- [A compact narrative hides useful detail] -> Keep citations, unresolved
  checks, and debug mode available after the answer and recommended action.
- [Rendering changes affect automation] -> Leave JSON and exit status untouched
  and test debug/non-debug mode selection.

## Migration Plan

1. Add deterministic narrative helpers and table-driven unit tests.
2. Select them in the non-debug human CLI path and preserve existing renderers
   for debug and JSON.
3. Document the evidence and review boundaries. Rollback restores the existing
   human renderer without changing collection or policy behavior.

## Open Questions

- None. Device names remain excluded from the narrative unless already public
  in the existing request; the requested target is sufficient for this change.
