# Changelog — plan-delegate-verify (Claude Code)

## v5 — 2026-11-28

Source: review of v4 against Claude Code 2.1.330 and the Claude 5 models
(Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5), checked in the official
documentation (sub-agents, workflows, tools reference, model configuration,
pricing) and in Anthropic's guidance on delegation. Applied in priority order.

### P1 — instructions that had become wrong

- **Effort is a routing axis.** The Agent tool takes a per-call `effort`
  (`low` to `max`, not for forks); v4 said it did not exist. Routes are now
  `model@effort`, with model defaults (`medium` for `opus` and `haiku`,
  `high` for `sonnet` and `fable`). The rework ladder gains
  `effort up` (reasoning-depth failure) before `tier up`. Telemetry adds
  `--effort`, routes in the report, `effort_up`, and `depth_failure`.
  Files: `SKILL.md`, `references/routing.md`, `references/telemetry.md`,
  `references/verification.md`, `scripts/telemetry.py`.
- **Task tracking.** `TaskCreate`/`TaskUpdate` are off by default on Claude 5
  models, and the desktop app tracks with `update_plan`; the skill now names
  the session's task-list tool. File: `SKILL.md`.
- **Top-tier turns recalibrated.** Opus 5.5 costs twice Sonnet 5.5, Fable 5.2
  twice Opus, Haiku 5.5 a twentieth of Sonnet. A top-tier turn is now `fable`
  at any effort or `opus` at `high`+; the cap formula is unchanged. An `opus`
  turn recorded without effort (v3/v4 files) still counts as top-tier, so old
  reports do not change. Routing tables carry prices and Anthropic's advice to
  try the stronger model at lower effort before moving up a tier.
  Files: `SKILL.md`, `references/routing.md`, `references/planning.md`,
  `scripts/telemetry.py`.
- **CI waits.** In the desktop app, polling CI with `gh` after a pull request
  is open conflicts with the session's rules and with Auto-fix. Contract line 2
  now has two variants: with PR monitoring, the executor delivers the pushed
  pull request and the orchestrator follows CI as verification evidence;
  without it, the bounded in-turn wait of v4 stays.
  Files: `references/executor-contract.md`, `SKILL.md`.

### P2 — alignment with native mechanisms

- **Delegation floor.** Work of a few tool calls, or shorter than its brief,
  is done by the orchestrator as authorized `small` and is not counted as
  collapse. This follows the Agent tool's own guidance and Anthropic's advice
  to review skill lines that push delegation. Files: `SKILL.md`,
  `references/planning.md`, `references/telemetry.md`, `scripts/telemetry.py`.
- **Workflow as a wave engine.** v4 excluded it. It is now allowed for a wave
  of at least three independent lots from one template (per-agent `model`,
  `schema` equal to the contract's output). A request to delegate is not an
  opt-in for `Workflow`: the user must ask for a workflow, have `ultracode`
  on, or accept it in the plan. A failed lot from the script is reworked with
  a fresh `Agent` spawn; verification and re-planning stay outside the script.
  Files: `SKILL.md`, `references/routing.md`.
- **Worktrees.** Parallel code lots in one repository run with
  `isolation: "worktree"` and merge at `INTEGRATE`; exclusivity windows keep
  covering resources that worktrees do not isolate. File: `SKILL.md`.
- **Runtime discovery.** Forced model or effort
  (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, `CLAUDE_CODE_EFFORT_LEVEL`), capacity
  (20 subagents by default, nesting depth 3), `/tasks` for effective values,
  PR monitoring. Files: `SKILL.md`, `references/planning.md`.

### P3 — lighter

- Removed from `SKILL.md` what repeats the Agent tool's own description
  (parallel spawning mechanics, no polling); 302 → 297 lines despite the
  additions above.
- Token usage: the orchestrator still never estimates it, and the report now
  points the user to `/usage`, which breaks usage down by subagent.
- Absolute rules rewritten with their scope and reason (executor contract,
  delegation floor, verifier triggers), since current models follow such
  rules to the letter.

### Codex review of v5 (same day)

Report `docs/reviews/2026-11-28-203833-plan-delegate-verify-v5-codex.md`
(not versioned). All eight findings and the suggestion were retained:

- Workflow opt-in separated from the request to delegate (see above).
- Telemetry caps top-tier turns by cycle class (standard 0, demanding 1,
  critical `max(2, C + 1)`); v4 applied the critical formula to every cycle.
  Cycles without a recorded risk keep the v4 cap.
- Telemetry takes a lot's status from its last execution turn; v4 reported
  `DONE` as soon as any turn had passed, even after a failed rework.
- Orchestrator-executed lots (`small` and the other authorized reasons) are
  counted in `material_lots` and `lot_status`.
- Effort up is a fresh spawn (`SendMessage` keeps the effort); a refused spawn
  is re-spawned with a reworded prompt, not resumed.
- The discovery wave is cycle 0, outside the execution budgets.
- The CLI wait examples are wrapped in `timeout`.
- Rework of a lot that ran inside a `Workflow` is defined.
- The closing quote of SKILL.md, a repeat of the loop, was removed.

### Full Codex review of v5 (same day)

Report `docs/reviews/2026-11-28-204550-plan-delegate-verify-v5-full-codex.md`
(not versioned), on the whole skill rather than the diff. Thirteen of the
fourteen findings were retained; the one on `ultracode` was not, since it is
Claude Code's own session-wide opt-in for workflows (the text now says so).

- A refused act is handed to the user; it becomes an authorized `user-gate`
  execution only on their explicit go-ahead in the conversation.
- Exclusivity: a hold and a write each span their turn, so a write declared at
  close is no longer dated back to its open, and a write before a hold no
  longer counts as a breach.
- A lot's status comes from its last material turn, delegated or executed by
  the orchestrator.
- A close event no longer resets `--material yes` to `unknown`.
- Discovery turns get their own role (`discovery`) and never count as lots.
- The report checks each cycle's child turns against its turn budget, lists
  cycles executed only by the orchestrator, and flags cycles that record
  effort without `--risk`; `N` and `C` count delegated lots.
- A permission block later resolved is no longer reported as final.
- A turn still open is not counted as a first-pass failure.
- The two-rework limit applies per failure mode; a replacement without a
  `SendMessage` attempt is accepted after a refused spawn or a `Workflow` lot
  (`--engine workflow`).
- The merge wait checks `state = MERGED` instead of a non-empty `mergedAt`.
- `Workflow` waves run at each model's default effort, which the plan must use.
- The README no longer claims an over-routing detection the script does not do.
- Also fixed: the recording warning fired whenever phases were used; it now
  fires only for turns merged by the legacy heuristic.

### Compatibility and tests

- `scripts/telemetry.py` reads v3 and v4 JSONL files unchanged; `effort` is
  optional, and a missing effort is reported.
- `scripts/test_telemetry.py`: 42 unit tests (18 from v4, 24 new).
- Reports on v4 files can differ, always as corrections: a lot's status
  follows its last material turn; a cycle recorded as `standard` or
  `demanding` gets its stricter top-tier cap and its turn budget; a resolved
  permission block is no longer final; an open first turn is not a failure;
  the two-rework limit is counted per failure mode.
- Out of scope: the Codex variant of the skill (`skills/codex/plan-delegate-verify`).

## v4 — 2026-09-13

Source: post-mortem of the orchestration session of 2026-09-13 (audit resumed
on three repositories, publication and production promotion, eleven lots,
twelve real child turns recorded as fifteen). Each finding below has an
explicit answer or a motivated refusal.

### Finding 1 — delegation continuity 67 % with four legitimate orchestrator executions

Answer: the orchestrator's material executions are now split into two classes.
`authorized` covers work that cannot be delegated by construction, with a
declared reason (`single-browser`, `user-gate`, `non-delegable-tool`,
`trivial-glue`); it is declared in the plan as a lot and recorded with
`--exec-class authorized --exec-reason <reason>`. `fallback` covers any other
orchestrator execution. Delegation continuity now counts only cycles that
require delegation (a cycle whose only material work is authorized execution
leaves the denominator), and the `orchestration collapse` diagnostic counts
only fallback events. Legacy events without the field are reported as
`unclassified`, treated conservatively as fallback, with a dedicated
diagnostic asking to classify them. Replayed on the session file with the four
events annotated, continuity reads 100 % (4/4) instead of 67 % (4/6).
Files: `SKILL.md` (Non-negotiable loop), `references/planning.md`,
`references/telemetry.md`, `scripts/telemetry.py`.

### Finding 2 — cycle budget unfit for three independent critical lots

Answer: budget per critical lot, not one critical lot per cycle. The critical
cycle keeps `N + min(2, N) + 2` turns; the top-tier cap becomes
`max(2, C + 1)` where `C` is the number of critical lots executed in the
cycle. Each critical lot gets its own top-tier first pass plus one shared
reserve. The "one critical lot per cycle" alternative was refused: it would
serialize independent work that ran correctly in parallel. The report computes
`C` from the `risk` field already present in v3 files and prints
`top-tier k/cap` per cycle. Replayed on the session: cycle 2 shows 3/4 instead
of a breach of 2. Note that the five turns counted by v3 were three real turns
plus two double-recorded events (see the recording note below).
Files: `SKILL.md` (Cycle-local budgets), `references/planning.md`,
`scripts/telemetry.py`.

### Finding 3 — permission classifier blocks (SSH, `gh variable set`, refused spawn)

Answer: every plan now carries an `Authorizations and tools` step before its
first wave (rules to request in one message, tools per lot, wordings to
avoid, lots that need the user at the moment of the act). Executor prompts
name secrets by variable name and location, never by value or "token"
wording, and instruct the executor to report rather than work around. A lot
status `BLOCKED-PERMISSION` is introduced, recorded with
`--result BLOCKED --block-kind permission`; a reworded spawn is recorded with
`--rework-mode reword`; `permission_block` joins the escalation reasons. The
report lists permission-blocked lots and asks to add the rule to the plan
step. Global statuses stay `DONE / BLOCKED / CANCELLED`.
Files: `SKILL.md` (Rolling-horizon planning, Lot statuses), `references/planning.md`,
`references/executor-contract.md`, `references/routing.md`, `scripts/telemetry.py`.

### Finding 4 — executors returning "waiting for a notification" without delivering

Answer: an executor contract, quoted verbatim in every prompt, requires a
deliverable or an explicit `BLOCKED` report, forbids returning on a pending
wait, and specifies how to wait for an external event: one blocking,
time-bounded command inside the turn (`gh pr checks --watch`,
`gh run watch --exit-status`, a `timeout`-bounded loop), never a background
monitor or scheduled wake-up. A returned wait is diagnosed as a narrow
instruction miss and resumed by `SendMessage`, never by a tier change.
Files: `SKILL.md` (Delegation), `references/executor-contract.md`.

### Finding 5 — sequencing error: documentation merge while an approval PR was open

Answer: exclusivity windows. A lot may claim a shared resource (repository,
`main` branch, environment, host, release channel) in its plan entry and in
telemetry (`--exclusive <resource>`); it holds it from spawn until the
orchestrator records its close. While held, no other lot and no orchestrator
action writes to the resource. The ledger keeps a `Held resources` line; the
orchestrator checks it before any merge, push, deploy, or variable change.
Other lots declare `--writes <resource>` and the report flags overlaps.
Replayed on the annotated session file, the report prints
`Exclusivity breach: 'L9-docs-app' wrote 'demarches-app:main' while
'L13-promotion-et-search-console' held it`, which is the failure that cost the
#159 → #161 recreation.
Files: `SKILL.md` (Exclusivity windows, Persistent ledger), `references/planning.md`,
`references/verification.md`, `scripts/telemetry.py`.

### Finding 6 — practices to preserve

Answer: made explicit rather than left implicit. The `ASSESS` step now names
the initial parallel `Explore` discovery wave before any plan; routing keeps
"strongest available" for irreversible lots; `VERIFY` states that the
orchestrator replays the decisive deterministic check itself;
`SendMessage` to the same agent stays the first rework step before any model
change; the ledger is re-read after any compaction or resumption.
Files: `SKILL.md`, `references/routing.md`, `references/verification.md`.

### Additional finding — turns recorded twice

The session file records three turns (L1 rework, L4, L5) as an `UNKNOWN`
spawn event followed by a result event, so v3 counted fifteen child turns and
five top-tier turns in cycle 2 instead of twelve and three, and reported a
spurious "under-routing for opus" diagnostic. v4 adds `--phase open|close`:
a close merges into its open and the turn is counted once. Legacy files get a
heuristic (an `UNKNOWN` event followed by a same-key event is one turn) and a
recording warning in the report.
Files: `references/planning.md`, `references/telemetry.md`, `scripts/telemetry.py`.

### Compatibility and tests

- `scripts/telemetry.py` reads every v3 JSONL file unchanged; all new fields
  (`phase`, `exec_class`, `exec_reason`, `block_kind`, `exclusive`, `writes`)
  are optional. New validation only applies to new `record` calls: an
  orchestrator material event requires `--exec-class`; `--block-kind`
  requires `--result BLOCKED`.
- `scripts/test_telemetry.py`: 18 unit tests, run from the skill directory
  with `python -m unittest discover -s scripts -p "test_*.py"`.
- `Workflow` tool still excluded. Loop and global statuses unchanged.

## v3

Persistent loop (Assess → Plan → Route → Delegate → Verify → Integrate →
Measure → Re-plan), cycle-local budgets, single routing axis, `SendMessage`
rework ladder, ledger in the session scratchpad, JSONL telemetry.
