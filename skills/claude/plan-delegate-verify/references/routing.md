# Routing and Escalation Reference (Claude Code, v5)

Read this reference when a routing decision is non-obvious, when a lot fails,
or when telemetry suggests systematic under- or over-routing.

## Goal

Minimize expected total cost per completed lot:

`execution_cost + verification_cost + P(failure)*rework_cost + P(undetected_failure)*consequence_cost`

Do not optimize for a predetermined model distribution. A cheaper turn that
needs more reworks is not cheaper.

## Two axes

A route is `model@effort`: the Agent tool's `model` alias and its per-call
`effort`. Use only values the session accepts (see SKILL.md, Discover runtime
capabilities).

| Tier | Model | Default effort | Price, input/output per MTok (Nov 2026) | Profile |
|---|---|---|---|---|
| efficient | `haiku` (Haiku 5.5) | `medium` | $0.10 / $0.50 | mechanical, well-specified, high-volume work |
| balanced | `sonnet` (Sonnet 5.5) | `high` | $2 / $10 | bounded code, analysis, structured writing |
| strong | `opus` (Opus 5.5) | `medium` | $4 / $20 | ambiguous, multi-file, nuanced, costly to redo |
| frontier | `fable` (Fable 5.2) | `high` | $8 / $40 | hardest reasoning, long-horizon or critical work |

Prices change: re-check them in the official pricing page before relying on
the ratios. As of this version, `haiku` is about twenty times cheaper than
`sonnet`, while each step above `sonnet` doubles the price. Effort changes how
many tokens a turn spends, often more than a tier step does.

Effort levels:

- `low`: well-specified, mechanical, high-volume lots;
- `medium`: most bounded execution;
- `high`: hard coding, research, critical lots, long unattended runs;
- `xhigh`: only where a gain on that kind of lot has been observed;
- `max`: not for routine orchestration.

Always pass `effort` explicitly so the route is the one recorded. When the
session forces a model or an effort (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE`,
`CLAUDE_CODE_EFFORT_LEVEL`), route within what remains and record the
effective values shown by `/tasks`.

The `subagent_type` is a third, orthogonal choice: prefer a specialized profile
(`Explore` for read-only search, `Plan` for planning) when its tools and purpose
fit better than `general-purpose`.

## Initial route

| Lot profile | Starting route |
|---|---|
| Mechanical, deterministic, repetitive, easy to test | `haiku@medium`, or `haiku@low` when fully specified |
| Bounded code, structured analysis, normal documentation | `sonnet@medium` |
| Non-trivial multi-file implementation or debugging | `sonnet@high` or `opus@medium` |
| Ambiguous, nuanced, costly to redo | `opus@medium` |
| Critical security, irreversible effect, dependency bottleneck | `opus@high` or `fable@high` |
| Exceptionally difficult after evidence-backed failures | `fable@high` |

Before going up a tier, compare with the stronger model at a lower effort
(`opus@low` against `sonnet@high`, for example). Prompt caches are per model,
so mixing many models in one cycle also forfeits cache reuse.

Input size alone is not a reason to upgrade. A stronger first pass is justified
when downstream rework is expensive enough that an underpowered attempt has a
higher expected total cost. Irreversible lots (publication, install on a host,
real collections against external services) start on a top-tier route.

## Top-tier turns

A top-tier turn is a `fable` turn at any effort, or an `opus` turn at `high`,
`xhigh`, or `max`. `opus` at `low` or `medium` is not top-tier: at twice the
price of `sonnet`, it is an ordinary route for demanding lots. Top-tier turns
are capped per critical cycle at `max(2, C + 1)`, `C` being the number of
critical lots: each critical lot owns one top-tier first pass, and one extra
turn is the shared reserve for rework or verification. Telemetry counts an
`opus` turn recorded without effort as top-tier.

## Escalation diagnosis

### Permission block (not an escalation)
A command, a tool, or the spawn itself was refused by the permission system or
the auto-mode classifier.

Action: record `--result BLOCKED --block-kind permission` (lot status
`BLOCKED-PERMISSION`) and keep the route. If a command inside a running agent
was refused, request the rule from the user, then resume that agent with
`SendMessage`. If the spawn itself was refused, no agent exists: spawn again
with a reworded prompt (`--rework-mode reword`). See
`references/executor-contract.md`.

### Contract breach (not an escalation)
The executor returned without a deliverable ("waiting for CI", "will check
after the merge"). The model is capable; it ignored the contract.

Action: `SendMessage` to the same agent with the contract lines and the
expected end state. Second occurrence: fresh spawn, same route, contract at
the top of the prompt.

### Specification/input failure
Wrong requirement, stale file, missing dependency, invalid assumption.

Action: correct the source of truth, then reroute on the same route.

### Narrow instruction miss
The model appears capable but missed a bounded instruction.

Action: `SendMessage` to the same agent (its context is intact), with the
failed criterion and concrete evidence. This is the cheapest rework. For a lot
that ran inside a `Workflow`, there is no agent to resume: fresh spawn, same
route, with the lot's brief, the failed criterion, and the returned output.

### Context failure
The agent is confused by accumulated or irrelevant context, or the
`SendMessage` retry repeated the same mistake.

Action: fresh spawn, same route, tightened self-contained prompt.

### Reasoning-depth failure
The approach is right but shallow: missed edge cases, an incomplete analysis,
a plausible but unchecked conclusion.

Action: fresh spawn, same model, one effort level up
(`--rework-mode effort_up`, `--escalation-reason depth_failure`). `effort`
is set at spawn and kept by `SendMessage`, so only a fresh spawn changes it;
give the new agent the failed criterion and the previous output.

### Capability failure
The current tier is unreliable for this lot: the fresh spawn failed the same
way at a reasonable effort, or the failure is a reasoning error rather than an
oversight.

Action: fresh spawn, one tier up, at the effort the lot profile calls for.

## Escalation discipline

Prefer one-dimensional steps, in this order:

`fix spec → SendMessage same agent → fresh spawn same route → effort up → tier up`

Do not jump from `haiku` straight to `fable` unless consequence cost or direct
evidence clearly warrants it. Do not spawn a replacement when a `SendMessage`
follow-up would address the diagnosed cause.

Record every escalation with `--rework-mode` and `--escalation-reason`. Write
`--escalation-from` and `--escalation-to` as routes (`sonnet@medium`,
`sonnet@high`).

## Session-local adaptation

Use repeated evidence from similar lots to adjust later routing:

- if similar lots repeatedly escalate from a route, start later equivalents one
  effort level or one tier up;
- if a route consistently passes cheaply with deterministic checks, start later
  equivalents one effort level or one tier down.

Require several genuinely similar observations before adapting.

## Orchestrator route

The orchestrator stays capable enough to plan, route, integrate, and diagnose
failures. It does not take over executor work above the delegation floor
because its own model is stronger or because the cycle budget ran out. Its
legitimate executions are the authorized reasons (`small`, `single-browser`,
`user-gate`, `non-delegable-tool`, `trivial-glue`); see
`references/planning.md`. Keep orchestrator context scarce too: read
references only when needed and keep the ledger compact.
