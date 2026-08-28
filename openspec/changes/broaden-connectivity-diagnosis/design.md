## Context

The current local probe retains only broad success/failure categories, while the
configuration agent receives API and policy evidence but not those probe facts.
Tavily retrieval is fixed to ACL/grant documentation before the model evaluates
the full diagnosis. This makes ACLs disproportionately prominent and loses
locally observable peer-state signals such as an expired node key.

## Goals / Non-Goals

**Goals:**
- Preserve sanitized, actionable Tailscale ping classifications as first-class
  agent context.
- Let the bounded model select the next useful evidence and official
  documentation topic among competing configuration hypotheses.
- Support node authorization/key state, target identity, ACLs/grants, service or
  host firewall, and routing hypotheses with clearly labelled confidence.
- Keep Tavily requests fixed-category, official-domain, bounded, and free of
  private diagnostic data.

**Non-Goals:**
- A deterministic if/then root-cause state machine or unrestricted web-search
  agent.
- Claiming a host firewall, node-key expiry, or policy issue without matching
  observed or cited evidence.
- Sending target IPs, ping output, device names, selectors, raw policy, or
  credentials to Nebius or Tavily.
- Policy changes, host inspection commands, firewall modifications, or retries.

## Decisions

### Classify local ping output before it leaves the local process

The probe adapter will map recognized Tailscale ping output patterns into a
small safe reason vocabulary, including peer node-key/authorization state where
available. It will retain no raw command output. The configuration agent receives
only probe name, status, and the safe reason category alongside existing API
evidence.

This preserves the direct fact that distinguishes a peer authorization failure
from an undifferentiated unreachable result. Passing raw ping text to the model
was rejected for privacy and prompt-injection reasons.

### Make the bounded agent choose evidence and documentation topics

The agent keeps its fixed maximum turns and allowlisted evidence tools, but gains
a validated official-guidance tool whose topic is an enum: peer identity/node
authorization, ACL/grants, host firewall/service, or routing. Each topic maps to
a fixed official Tailscale documentation query and the existing domain allowlist.
The model can select it only when the current sanitized evidence makes the topic
relevant; it receives validated citations, not raw Tavily responses.

This is not a generic search tool and does not create an if/then diagnosis tree:
the model weighs the available evidence, chooses the next bounded observation,
and must explain why its candidates fit or remain unresolved.

### Keep deterministic policy evaluation as one input, not a verdict

The conservative policy outcome remains valuable evidence. `missing_allow` can
support an ACL candidate, but node authorization/key evidence, a missing target,
or a matching allow take priority in the final conclusion when they explain the
failure more directly. Plain-language rendering follows the final
evidence-linked conclusion and does not automatically elevate an ACL fragment.

### Preserve provider isolation and output compatibility

JSON retains public evidence and conclusion structures. Human output distinguishes
observed local facts from agent candidates and citations. Tavily and Nebius
continue to receive only sanitized context; failures retain local evidence and
do not alter exit status.

## Risks / Trade-offs

- [Ping output wording changes by Tailscale version] -> Classify only stable,
  recognized patterns and fall back to a generic local failure category.
- [Model chooses an irrelevant documentation topic] -> Enforce enum topics,
  bounded calls, official domains, and cite all resulting guidance.
- [Expanded hypotheses reduce conclusion quality] -> Require evidence links,
  ranked candidates, and explicit unresolved checks rather than a forced cause.
- [More retrieval adds latency] -> Reuse existing timeouts/result limits and
  allow at most one bounded documentation tool call per agent investigation.

## Migration Plan

1. Add safe ping reason classification and include it in sanitized agent context.
2. Add validated topic-based official guidance retrieval and its bounded agent
   tool contract.
3. Update prompts and rendering to prioritize direct evidence over policy
   candidates; add fixtures for node key, missing device, ACL, and firewall/
   service hypotheses.
4. Roll back by removing the new reason categories and guidance tool, leaving
   existing local/API results intact.

## Open Questions

- None. Unsupported or ambiguous ping output remains a generic local failure
  rather than an inferred peer-state diagnosis.
