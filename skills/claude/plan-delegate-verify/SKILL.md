---
name: plan-delegate-verify
description: Persistently orchestrate substantial, decomposable work through a recursive, cost-aware Plan → Delegate → Verify → Re-plan loop built on the Claude Code Agent tool. Once explicitly activated, keep the workflow active until the user's global objective is DONE, BLOCKED, or CANCELLED. Define independent work lots with verifiable completion criteria, declare required authorizations and exclusive resources up front, budget child-agent turns per cycle, route each lot on two axes (Claude model tier and reasoning effort), execute in parallel within actual concurrency limits, verify every result against primary evidence, escalate one dimension at a time, and re-plan after every material wave. Use only when the user explicitly asks to “plan, delegate, and verify,” “orchestrate this task with subagents,” “use parallel agents,” « planifie, délègue et vérifie », « orchestre cette tâche avec des sous-agents », or otherwise explicitly requests multi-agent orchestration. Do not trigger merely because a task is large.
---

# Persistent Plan, Delegate, Verify (v5)

Use this skill only when the user explicitly requests multi-agent orchestration.
Once activated, it applies to the **entire global objective**: it survives the
first plan, every wave, milestones, context compaction, and exhausted cycle
budgets.

## Gate the workflow

Use this workflow only for an objective with at least two material work streams
that can run independently or in dependency-ordered waves. Prefer direct
execution for short, tightly coupled, sequential, or single-voice creative work.
Subagents multiply cost: each one re-establishes context, explores, reports, and
is then re-read.

When an explicitly requested orchestration is unsuitable, start the response
with `Orchestration note: this task is too small or tightly coupled to benefit from subagents.`
and execute directly unless the user insists on delegation.

## Non-negotiable loop

For as long as the objective is not `DONE`, `BLOCKED`, or `CANCELLED`:

1. **ASSESS** verified progress and remaining work from the ledger. On a fresh
   or resumed objective, start with a parallel read-only discovery wave
   (`Explore` agents, at most one per independent area) before writing any
   plan. It is cycle 0, recorded with `--role discovery --cycle 0 --material no`,
   and does not consume the budget of the execution cycles.
2. **PLAN** the next bounded horizon, its authorizations, its exclusive
   resources, and its cycle budget.
3. **ROUTE** each material lot to the cheapest reliable model and effort.
4. **DELEGATE** material execution to fresh child agents.
5. **VERIFY** every material result against primary evidence replayed by the
   orchestrator.
6. **INTEGRATE** verified outputs and invalidate stale downstream evidence.
7. **MEASURE** the cycle in telemetry and update the ledger.
8. **RE-PLAN** before starting further material work.

After every material wave, `VERIFY → UPDATE LEDGER → RE-PLAN` is mandatory.

The orchestrator owns planning, routing, dependencies, integration,
verification, escalation, telemetry, and final accountability. Material
execution is delegated, except for **authorized orchestrator execution**,
declared in the plan as a lot and recorded with
`--exec-class authorized --exec-reason <reason>`:

- `small`: below the delegation floor, that is a few tool calls, or work
  shorter than the brief it would need; delegating it would cost more than
  doing it;
- `single-browser`: the user's own browser session, which agents cannot share;
- `user-gate`: an act the user authorizes at the moment it happens
  (repository variables, publication trigger, production promotion, external
  forms); the authorization is the user's explicit go-ahead for that act,
  given in the conversation, never a refused permission rule;
- `non-delegable-tool`: a tool children do not have;
- `trivial-glue`: one-line corrections after verification.

Any other orchestrator execution of delegable work is a **fallback**, recorded
with `--exec-class fallback`; it is what the `orchestration collapse`
diagnostic counts. A delegable lot above the floor stays delegated even when
few lots remain, the cycle budget is exhausted, or two reworks failed: those
trigger a re-plan.

## Discover runtime capabilities

Before the first routing decision, read what the session exposes:

- **models**: the `model` aliases accepted by the Agent tool, normally
  `haiku → sonnet → opus → fable`;
- **effort**: the Agent tool's per-call `effort` (`low`, `medium`, `high`,
  `xhigh`, `max`); it does not apply to forks. When no effort is passed, the
  model's default applies: `medium` for `opus` and `haiku`, `high` for
  `sonnet` and `fable`;
- **overrides**: `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` and
  `CLAUDE_CODE_EFFORT_LEVEL` silently replace per-call choices; if either is
  set, state it in the plan and route within it. `/tasks` shows each
  subagent's effective model and effort;
- **capacity**: 20 concurrent subagents by default
  (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`), nesting depth 3, minus slots
  already in use;
- **profiles**: the `subagent_type` definitions (`Explore`, `Plan`, …) and
  their tools;
- **tools around the loop**: the session's task-list tool, the `Workflow`
  tool, `isolation: "worktree"`, and, in the desktop app, pull-request
  monitoring with Auto-fix;
- **permissions**: the permission mode; in auto mode a classifier can refuse
  commands and prompt wordings without the user seeing it.

Never invent a model, an effort level, a capacity, or token usage. Read
`references/routing.md` when a routing decision is non-obvious or a lot fails.

## Rolling-horizon planning

Keep a high-level roadmap; plan detailed lots one useful horizon ahead.
Resolve the specification from files, tools, and repository guidance before
asking the user: objective, constraints, non-goals, expected artifacts, global
acceptance criteria, and any destructive, sensitive, or external action
requiring approval.

Plan locally by default. Spawn a `Plan` agent (strong model, `high` effort)
only at the start of a high-consequence or ambiguous objective, or when a
discovery invalidates the decomposition.

Every plan carries an **Authorizations and tools** step before its first wave:
permission rules to request now, tools per lot, wordings to avoid, lots that
need the user at the moment of the act. Details in `references/planning.md`.

For every material lot define:

1. **Mission**: one action-oriented sentence.
2. **Inputs**: exact files, data, tools, and predecessor outputs.
3. **Write scope**: exact files or artifacts the agent may create or edit.
4. **Done criteria**: two to four observable pass/fail checks.
5. **Dependencies**: predecessor lots or `none`.
6. **Routing**: `model@effort` and `subagent_type` with a short reason, or
   `orchestrator (authorized: <reason>)`.
7. **Verification route**: deterministic checks, orchestrator review, or
   independent verifier.
8. **Risk**: `standard | demanding | critical`, with the reason.
9. **Exclusive resource**: a shared resource the lot holds while it runs, or
   `none`.

Create the fewest useful lots. Lots that edit the same lines merge. Parallel
lots that write code in the same repository run with
`isolation: "worktree"` and are merged at `INTEGRATE`; lots that would still
overlap after isolation run in successive waves. Preserve pre-existing user
changes.

Show the lots, authorizations, and routing before delegating. Continue
automatically unless an unresolved decision materially changes the result, the
next action is destructive or externally consequential, or the user asked for
plan approval. Track the orchestration with the session's task-list tool (in
the desktop app, `update_plan`; `TaskCreate`/`TaskUpdate` only where they are
exposed), with one step in progress at a time.

## Exclusivity windows

A lot that declares an exclusive resource (a `main` branch, a host, a release
channel, an environment, a set of repository variables) **holds** it from its
spawn until the orchestrator records its result. While it is held, other lots
and the orchestrator do not write to it: no merge, push, deploy, or variable
change. Lots that would write to it wait for the next wave. Worktrees isolate
files, not these resources. Record holds with `--exclusive <resource>` and
other writes with `--writes <resource>`; the report flags overlaps.

## Cycle-local budgets

Budgets are per re-planning cycle. Let `N` be the delegated execution lots of
the cycle and `C` its delegated critical lots; every spawn, `SendMessage` follow-up, or replacement
is one child-agent turn. A **top-tier turn** is a `fable` turn at any effort or
an `opus` turn at `high` effort or above. Classify the cycle by its highest
lot risk:

- **Standard:** at most `N + 1` turns; no planner or verifier; no top-tier
  turn.
- **Demanding:** at most `N + min(2, N) + 1` turns; at most one planner or
  verifier; at most one top-tier turn.
- **Critical:** at most `N + min(2, N) + 2` turns; at most one planner and one
  batched verifier; top-tier turns capped at `max(2, C + 1)`.

State `N`, `C`, and the budget in the plan. Spend the reserve only on failed
criteria or evidence gaps. When a budget is exhausted with work remaining,
re-plan or ask the user for more turns.

## Routing objective

Minimize expected total cost per completed lot, not first-call cost:

`execution + verification + P(failure) × rework + P(undetected failure) × consequence`

| Lot profile | Starting route |
|---|---|
| Mechanical, deterministic, easily checked | `haiku@medium` (or `@low`) |
| Standard analysis, bounded code, structured writing | `sonnet@medium` (default) |
| Ambiguous, nuanced, multi-file, or costly to redo | `opus@medium` |
| Critical, irreversible, or on the dependency bottleneck | `opus@high` or `fable@high` |

Before moving a lot up a tier, consider the stronger model at a lower effort:
on current models it often matches the weaker model at high effort. Read
`references/routing.md` for prices and the escalation ladder. Input size alone
is not a reason to upgrade.

## Delegation

Spawn executors as fresh agents, never `fork`: a fork inherits the parent's
model and history and ignores `model` and `effort`. Issue every independent
lot of a wave in one turn, up to free capacity.

Every executor prompt is self-contained and includes the mission, absolute
input paths, write scope, done criteria, relevant repository instructions, and
the **executor contract** quoted verbatim from
`references/executor-contract.md`: deliver the deliverable or an explicit
`BLOCKED` report, never a pending wait; report `BLOCKED-PERMISSION` with the
exact refused command; do not spawn subagents; preserve unrelated changes.
Name secrets by variable name and location, never by value. Do not leak the
expected answer or another executor's reasoning.

**Workflow as a wave engine (optional).** When a wave has at least three
independent lots built from the same template (one per file, module, or
record), it may run as one `Workflow` script: one `agent()` per lot with the
lot's `model`, and a `schema` matching the contract's output format. `agent()`
sets no effort, so every lot of such a wave runs at its model's default effort
(`sonnet@high`, `opus@medium`, …): plan its route that way, or use `Agent` when
a lot needs another effort. A request to delegate is not a request for
`Workflow`: use it only when the user asked for a workflow in their own words,
turned `ultracode` on (Claude Code's session-wide opt-in for workflows), or
said yes when the plan proposed it. Keep the session's size guideline; each `agent()` is one
child turn. Verification and re-planning stay outside the script. A failed lot
from the script is reworked with a fresh `Agent` spawn built from the lot's
brief, the failed criterion, and the output the script returned (workflow
agents cannot be resumed with `SendMessage`); replaying the workflow is only
for resuming an interrupted run. A heterogeneous or critical wave uses `Agent`
directly.

## Verification

Treat every executor response as a claim. Use deterministic evidence first:
tests, lint, typecheck, builds, diffs, runtime probes, queries, recalculations,
schema validation, rendered outputs. The orchestrator replays the decisive
check of every lot itself and tries to falsify each criterion; verification
belongs to the orchestrator's loop.

Spawn an independent verifier only when a failure could cause serious data
loss, security exposure, financial harm, unsafe behavior, or an irreversible
external effect; when a critical criterion cannot be verified from primary
evidence; or when results materially conflict. Read
`references/verification.md` in those cases.

Every required criterion ends `PASS`, `FAIL`, or `BLOCKED` with evidence.

## Lot statuses and failure handling

A lot ends `DONE`, `FAIL`, `BLOCKED`, `BLOCKED-PERMISSION`, or `CANCELLED`.
`BLOCKED-PERMISSION` (a permission rule or the classifier refused a required
action) is fixed by a rule request or a reworded prompt, recorded with
`--block-kind permission`, never by a route change.

Otherwise diagnose before spending a child turn, then change one dimension:

- **specification/input failure** → fix the source, same route;
- **narrow instruction miss** → `SendMessage` to the same agent (a fresh
  spawn for a lot that ran inside a `Workflow`);
- **context failure** → fresh spawn, same route;
- **reasoning-depth failure** → fresh spawn, same model, one effort level up
  (`SendMessage` keeps the original effort);
- **capability failure** → one tier up.

At most two targeted reworks per diagnosed failure mode, then re-plan the lot.
A failure that changes assumptions, dependencies, or downstream validity
triggers a re-plan. After every correction, rerun affected checks and
invalidate dependent `PASS` results.

## Persistent ledger

Keep `ledger.md` in the session scratchpad, next to the telemetry file, outside
the user's repository. It holds the objective and acceptance criteria, verified
milestones with evidence pointers, current lots, cycle budget, granted
authorizations, held exclusive resources, discoveries, routing and rework
history, and the remaining objective. Update it at every cycle boundary;
re-read it after any compaction or resumption.

## Telemetry

When Python and writable storage are available, record every child-agent turn
(with `--model` and `--effort`) and every orchestrator material execution
through `scripts/telemetry.py` in the session scratchpad: `--phase open` at
spawn, `--phase close` at result. Read `references/telemetry.md` when
initializing, diagnosing routing, or writing the final audit. Token usage is
not visible to the orchestrator: never estimate it; point the user to `/usage`.

## Mandatory continuation gate

After every material wave ask: **are all global acceptance criteria satisfied
by verified evidence?**

- `NO` → the next material action is `RE-PLAN`.
- `YES` → run a final system-level verification against the original
  objective; missing material work returns to `ASSESS`.

## Completion

Terminate only as `DONE` (every global criterion has verified evidence),
`BLOCKED` (a concrete missing dependency, authority, permission, resource,
external state, or user decision), or `CANCELLED` (the user stops or redirects
the objective).

Report in the user's language. Lead with the outcome: what was produced or
changed with exact paths, which criteria passed with evidence, reworks and
escalations, planned versus consumed budget per cycle, authorized orchestrator
executions, and open or blocked items. Then append the concise Routing Audit
from telemetry. Never claim completion while a required criterion is failed,
blocked without disclosure, or unverified.
