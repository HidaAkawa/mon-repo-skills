# `plan-delegate-verify` (Claude Code, v5)

**Compatibility: Claude Code only.** No external prerequisite: the skill relies
on the Agent tool, `SendMessage`, the session's task-list tool, optionally the
`Workflow` tool, and optionally Python 3 for telemetry.

Native Claude counterpart of the Codex skill of the same name. The loop and its
rigor are shared; platform mechanics differ.

## What changed in v5

Review against Claude Code and the Claude 5 models as of November 2026 (see
`CHANGELOG.md`):

- **routing on two axes**, `model@effort`: the Agent tool now takes a per-call
  `effort`; the rework ladder gains an `effort up` step before `tier up`;
- **top-tier turns recalibrated**: `fable` at any effort, `opus` at `high` or
  above; `opus@low|medium` is an ordinary route (it costs twice `sonnet`,
  while `haiku` costs a twentieth of it);
- **task tracking** through the session's task-list tool (`update_plan` in the
  desktop app); `TaskCreate` is off by default on Claude 5 models;
- **CI waits**: with the desktop app's PR monitoring, executors deliver the
  pushed pull request and the orchestrator follows CI through Auto-fix;
- **delegation floor**: work of a few tool calls is done by the orchestrator,
  recorded as authorized `small`, and no longer counts as collapse;
- **Workflow** allowed as the engine of a homogeneous wave, with verification
  and rework kept outside the script;
- **worktree isolation** for parallel code lots in one repository;
- **runtime discovery** of forced models or efforts, capacity, and `/tasks`;
- SKILL.md: duplicates of the Agent tool's own guidance removed, which
  offsets the additions (302 → 297 lines, with the Codex review fixes); `/usage` named for token usage.

## Trigger

Only on an explicit request for multi-agent orchestration, for example:

```text
Plan, delegate, and verify this migration with subagents.
```

```text
Planifie, délègue et vérifie cette tâche avec des agents en parallèle.
```

A short, sequential, or tightly coupled task is executed directly, with an
explicit `Orchestration note` instead of artificial lots.

The skill stays in charge of the **whole objective** through a persistent loop

> Assess → Plan → Route → Delegate → Verify → Integrate → Measure → Re-plan

until the objective is `DONE`, `BLOCKED`, or `CANCELLED`.

## Claude Code mechanics

| Concern | Codex | Claude v5 |
|---|---|---|
| Routing axes | model capability + reasoning effort | model tier + per-call `effort` (`haiku → sonnet → opus → fable`, `low → max`) |
| Rework ladder | retry → effort up → model up → fresh context | fix spec → `SendMessage` same agent → fresh spawn same route → effort up → tier up |
| Budget | per cycle, no top-tier cap | per cycle `N+1` / `N+min(2,N)+1` / `N+min(2,N)+2`; top-tier cap `max(2, C+1)` on `fable` and `opus@high+` |
| Planner | unspecified | fresh `Plan` agent at start under conditions, or on assumption rupture |
| Verifier | one class above executor when semantic | on critical, unverifiable, or conflicting results; one step above at `high` effort |
| State | in-context ledger | `ledger.md` in the session scratchpad, re-read after compaction |
| Telemetry | JSONL in system temp | JSONL in session scratchpad; adds `effort`, routes, `exec_class`, `block_kind`, `exclusive`, `writes` |
| Orchestrator execution | forbidden | `authorized` (declared reason, including `small`) or `fallback` (counted as collapse) |
| Shared resources | n/a | exclusivity windows held by a lot until its close event; worktrees for files |
| Executor spawn | fresh context when supported | always fresh, never `fork` |
| `Workflow` tool | n/a | optional engine for a homogeneous wave |

## Layout

```text
plan-delegate-verify/
├── SKILL.md                    # the loop, always loaded
├── README.md
├── CHANGELOG.md
├── references/
│   ├── planning.md             # authorizations step, delegation floor, exclusivity windows, budgets
│   ├── executor-contract.md    # prompt contract, CI waits, classifier-safe wording
│   ├── routing.md              # model@effort routes, prices, escalation ladder
│   ├── verification.md         # read when deterministic evidence is insufficient
│   └── telemetry.md            # read at telemetry init, diagnosis, final audit
└── scripts/
    ├── telemetry.py            # stdlib-only JSONL recorder and report
    └── test_telemetry.py       # python -m unittest discover -s scripts -p "test_*.py"
```

## Telemetry quick start

```bash
python ~/.claude/skills/plan-delegate-verify/scripts/telemetry.py init --dir <scratchpad>
python ~/.claude/skills/plan-delegate-verify/scripts/telemetry.py record --file <path> --cycle 1 --lot L1 --phase open --role executor --model sonnet --effort medium --risk standard --material yes
python ~/.claude/skills/plan-delegate-verify/scripts/telemetry.py record --file <path> --cycle 1 --lot L1 --phase close --role executor --model sonnet --effort medium --result PASS
python ~/.claude/skills/plan-delegate-verify/scripts/telemetry.py record --file <path> --cycle 1 --lot L2 --role orchestrator --risk standard --material yes --exec-class authorized --exec-reason small --result PASS
python ~/.claude/skills/plan-delegate-verify/scripts/telemetry.py report --file <path>
```

The report flags low first-pass success (possible under-routing),
orchestration collapse (fallback executions only), rework discipline
breaches, turn-budget and top-tier cap overruns by cycle class, child turns
recorded without effort or risk, lots left `BLOCKED-PERMISSION`, and
exclusivity breaches. Over-routing (a strong or high-effort route on a
mechanical lot) is left to the orchestrator's reading of the routes table.
It never estimates tokens or credits: they are not visible to the
orchestrator; the user reads them per subagent with `/usage`.

## Guarantees

- No agent replaces the orchestrator's accountability.
- Delegated prompts are self-contained and bound their write scope exactly.
- Every required criterion ends as `PASS`, `FAIL`, or `BLOCKED` with evidence.
- Reworks are diagnosed, one dimension at a time, at most two per failure mode.
- Delegable work above the floor is not completed by the orchestrator; its
  authorized executions are declared and visible in the audit.
- Executors end with a deliverable or an explicit block, never a pending wait.
- A held shared resource is written by nobody else until its lot closes.
- Nothing is declared `DONE` while a required criterion is unverified.
