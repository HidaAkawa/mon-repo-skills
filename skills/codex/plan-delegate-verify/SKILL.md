---
name: plan-delegate-verify
description: >
  Persistently orchestrate substantial or long-running work through a recursive,
  cost-aware Plan → Delegate → Verify → Re-plan loop. Once explicitly activated,
  keep this workflow active until the user's global objective is DONE, BLOCKED,
  CANCELLED, or redirected. Delegate material execution, route each lot to the
  cheapest suitable model and reasoning effort, verify results with evidence,
  escalate only when needed, and continuously re-plan after each material wave.
---

# Persistent Plan, Delegate, Verify

Use this skill only when the user explicitly requests multi-agent orchestration,
for example “plan, delegate, and verify”, “use subagents”, or equivalent wording.

Once activated, this skill applies to the **entire global objective**. Do not
silently stop using it after the first plan, first wave, milestone, context
compaction, or initial agent budget.

## Non-negotiable loop

For as long as the objective is not `DONE`, `BLOCKED`, or `CANCELLED`:

1. **ASSESS** verified progress and remaining work.
2. **PLAN** the next bounded execution horizon.
3. **ROUTE** each material lot to the cheapest reliable model/effort.
4. **DELEGATE** material execution to child agents.
5. **VERIFY** every material result against evidence.
6. **INTEGRATE** verified outputs and invalidate stale evidence if needed.
7. **RE-PLAN** before starting further material work.

After every material execution wave, `VERIFY → UPDATE STATE → RE-PLAN` is
mandatory.

The orchestrator owns planning, routing, dependency management, integration,
verification strategy, escalation, telemetry, and final accountability.
Material execution remains delegated except for trivial glue, deterministic
checks, tiny mechanical corrections, or work that cannot technically be
delegated. A prepared external action may also be executed directly under the
bounded conditions in `references/verification.md`; delegation and telemetry do
not grant authority.

Do not absorb remaining work merely because only a few tasks remain.

## Rolling-horizon planning

Do not create a speculative many-hour implementation plan unless dependencies
are unusually stable.

Maintain a high-level roadmap, but plan detailed lots only far enough ahead to
create a useful next execution horizon.

For every material lot define:

- mission;
- stable lot id retained across retries (each child turn has a new attempt id);
- exact inputs and relevant predecessor outputs;
- write scope;
- 2–4 observable done criteria;
- dependencies;
- operation category;
- action consequence: `low | material | critical`;
- concrete execution difficulty, or `none`;
- routing decision;
- verification route.

Before dispatch, inspect representative inputs, trace consequential interactions,
and make acceptance criteria cover their combined behavior. Keep related changes
in a coherent lot instead of creating turns for every small check.

Prevent concurrent agents from modifying overlapping resources unless explicitly
safe.

## Discover runtime capabilities

Before routing, inspect the collaboration tool contract and determine:

- available child-agent models and declared profiles;
- supported reasoning-effort levels;
- concurrency limits and occupied slots;
- clean-context / fork requirements;
- relevant file/tool access.

Never invent model names, effort levels, concurrency, tokens, or credits.

Build a capability ladder dynamically from the current runtime, conceptually:

`efficient → balanced → strong → frontier`

Collapse missing rungs and map every conceptual level to an actually available
model. Treat model capability and reasoning effort as separate dimensions.

Read `references/routing.md` before the first delegation. Re-read the relevant
sections when a route is non-obvious, a lot fails, or telemetry flags an anomaly.

## Economic routing contract

Classify the operation being delegated, not the repository or subject it studies.
Use these initial routes, resolved against the runtime capability ladder:

| Operation | Initial capability / effort |
|---|---|
| Extraction and mechanical checks | efficient / low |
| Bounded synthesis and classification | efficient / low |
| Analytical review: challenge assumptions, derive gates or reconcile contracts | balanced / medium |
| Implementation | balanced / medium |
| Complex diagnosis with demonstrated difficulty | strong / medium |
| Critical action with high real-world consequence | strongest suitable / high |

These are starting routes, not model-name mappings. Choose the cheapest actual
model in the resolved capability class and only supported effort levels.

Judge three axes separately, and check information quality before changing route:

1. **Operation** — transformation, synthesis, implementation, diagnosis, or
   consequential action actually assigned to the child.
2. **Execution difficulty** — ambiguity, non-local reasoning, conflicting
   evidence, or other difficulty present in the assigned operation.
3. **Action consequence** — damage caused if the delegated action or directly
   relied-upon output is wrong.

Missing, stale, or conflicting sources and unclear acceptance criteria are input
problems to repair before treating a failure as insufficient model capability.

Domain complexity is context, not execution difficulty. Document volume, an
unfamiliar codebase, infrastructure terminology, or a security-related subject
does not alone justify a higher model or effort. Partition large inputs before
upgrading. A read-only issue inventory and grouping task in a security repository
starts as extraction plus bounded synthesis when applying an explicit rubric.
Read-only work that challenges existing groups, derives dependencies or closure
conditions, or distinguishes competing contracts is analytical review. Inspect
representative inputs before routing; do not force every documentary task into
efficient/low or wait for a predictable failure before choosing a suitable route.

An immediate stronger route is allowed when a critical consequence or concrete,
operation-specific difficulty is already demonstrated. Otherwise start at the
category route and escalate only from observed evidence.

## Pre-launch routing decision

Before **every** child-agent launch, including planners, executors, verifiers,
rework, and replacements, write one compact routing decision to the orchestration
ledger and, when available, telemetry:

`lot/attempt | operation | success criteria | resolved initial route | chosen model/capability/effort | basis and reason`

Keep criteria to 1–4 short observable checks. `basis` is `initial`,
`difficulty`, or `consequence`. Any capability or effort above the resolved
initial route must cite either a concrete execution difficulty or a critical
action consequence. Generic claims such as “security-sensitive”, “large”,
“complex infrastructure”, or “important” are not evidence.

Record this decision before calling the collaboration tool; do not reconstruct
it after seeing the result. Normal routing decisions do not require user
approval. Ask only when the underlying scope, authority, or external side effect
requires user input under the governing task rules.

## Routing objective

Choose the route that minimizes expected total cost, not merely first-call cost:

`execution + verification + P(failure) × rework + P(undetected failure) × consequence`

Prefer the weakest configuration expected to pass reliably. Expensive downstream
rework can change decomposition or verification, but it does not independently
authorize a higher route: the pre-launch exception still needs demonstrated
difficulty or critical consequence.

Do not route all lots to one model by default.

## Delegation

Use dependency-aware waves and parallelize only independent work.

Executor prompts must be self-contained and include:

- mission;
- exact inputs / source paths;
- allowed write scope;
- done criteria;
- constraints and relevant repository instructions;
- required evidence / tests;
- instruction to preserve unrelated user changes;
- instruction not to spawn further subagents.

Prefer fresh child contexts when supported and useful for routing.

## Verification

Treat every executor response as a claim until checked.

Use deterministic evidence first: tests, lint, typecheck, builds, diffs, runtime
probes, queries, calculations, schema validation, rendered outputs, or equivalent.
The orchestrator replays decisive checks and inspects primary evidence. Separate
structural coverage from semantic acceptance: valid IDs and ordering do not
prove dependency rationale, scope or closure conditions. For analytical work,
plan both dimensions before launch and check agreement across delivered formats.

Use semantic verification only when deterministic evidence is insufficient.
Route the verifier from its own operation, difficulty, and consequence; do not
automatically make it stronger than the executor. Batch compatible verification
when it remains clear and independently attributable.

For detailed verification policy, read
`references/verification.md` before analytical review, or when deterministic
checks do not prove all criteria.

Every required criterion must end as `PASS`, `FAIL`, or `BLOCKED` with evidence.
For a review mission, judge the review's factual accuracy separately from its
verdict on the artifact. A correct review can pass while rejecting the artifact.
Tie every consequential review to the version examined and recheck affected
parts after a change; use `references/verification.md` for the compact evidence
record and user-facing handoff.

## Failure handling

Diagnose before escalating, using observed evidence:

- first check source quality, missing context, interactions and acceptance
  criteria; record what changed if the lot needs re-planning;
- input/specification failure → correct the missing, stale, contradictory, or
  ambiguous input; do not upgrade;
- narrow instruction miss → retry same model and effort with failure evidence;
- effort insufficiency → keep the model and raise effort one supported step;
- capability insufficiency → keep effort appropriate and raise model capability
  one step;
- context failure → use a fresh context before upgrading.

Change one dimension at a time unless evidence clearly justifies more.

Do not diagnose capability insufficiency merely because the subject is complex
or security-related. Record the failed criterion and the evidence that separates
an input problem, insufficient effort, and insufficient capability.

Allow at most two targeted rework attempts for the same concrete failure mode
before re-planning the lot or decomposition.
The same broad diagnosis label alone does not establish the same failure mode.

Material failure is also a re-planning trigger when it changes assumptions,
dependencies, architecture, or downstream validity.

## Cycle-local budgets

For long objectives, agent-turn budgets are per cycle, not global.

A new re-planning cycle receives a new local budget. Maintain cumulative counts
for reporting, but never interpret exhaustion of one cycle budget as permission
for the orchestrator to execute all remaining work directly.

## Persistent state

Maintain a compact orchestration ledger containing:

- global objective and acceptance criteria;
- verified milestones;
- current lots and dependencies;
- material discoveries / changed assumptions;
- when re-planning: the failed criterion, evidence, input or criteria correction,
  changed lot/dependency, and next verification;
- relevant artifacts and verification evidence;
- compact pre-launch routing decisions plus retry / escalation history;
- remaining objective.

At epoch boundaries compact the ledger rather than carrying full child-agent
transcripts forward.

## Telemetry

Record the compact decision before every child-agent planner, executor, verifier,
retry, and replacement, then pair its outcome through `scripts/telemetry.py`
when writable temporary storage is available. Keep telemetry outside the user's
repository unless explicitly requested.
Record outcomes after verification, not merely when the child reports success.
Keep the same lot id across cycles and link retries with `--previous-attempt`;
explicitly record cycle and material status. Feedback sent while a turn is still
running is not another turn; a follow-up that starts execution after return is.
Keep a corrected review in the verifier role and link its prior attempt. Record a
reviewed artifact verdict only when the review mission passed and produced one;
leave missing historical verdicts unknown.

Telemetry must track routing behavior without inflating the model context. Store
short criteria and reasons, not prompts, transcripts, or chain-of-thought.

For the schema, commands, metrics, anomaly rules, and final audit format, read
`references/telemetry.md` **when initializing telemetry, when diagnosing routing,
or when producing a usage report**.

Never estimate platform token/credit usage. Record it only if explicitly exposed
by the runtime.

## Mandatory continuation gate

After every material wave ask:

**Are all global acceptance criteria satisfied by verified evidence?**

- If `NO`: the next material action is `RE-PLAN`, not local implementation.
- If `YES`: run final system-level verification against the original objective.
- If final verification finds missing material work: return to
  `ASSESS → PLAN → ROUTE → DELEGATE → VERIFY`.

## Completion

Terminate only as:

- `DONE`: every global acceptance criterion has verified evidence;
- `BLOCKED`: a concrete missing dependency, authority, resource, external state,
  or user decision prevents further progress;
- `CANCELLED`: the user explicitly stops or redirects the objective.

At termination, explain the current result and any blocker in ordinary language.
If the user must act, give one clear next action with where to act, what to enter
or select, and how to recognize success; otherwise say no action is required.
Keep technical evidence in a separate concise Routing Audit from telemetry.
Do not estimate token/credit savings without actual usage data.

The persistent operating invariant is:

> **Assess → Plan → Route → Delegate → Verify → Integrate → Measure → Re-plan**
>
> until the complete user objective is demonstrably finished.
