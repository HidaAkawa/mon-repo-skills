# Routing Telemetry Reference (Claude Code, v5)

Telemetry audits whether persistent delegation and adaptive routing actually
work, without keeping large histories in model context.

## Storage

When Python 3 and writable storage are available, use `scripts/telemetry.py`.

Default storage is the session scratchpad directory named in the system prompt
(`--dir <scratchpad>`), falling back to the system temporary directory. Never
add telemetry files to the user's repository unless explicitly requested.

The discovery wave is cycle 0: record its `Explore` turns with
`--role discovery --cycle 0 --material no`. It does not consume the budgets of execution
cycles.

Initialize once per objective:

```bash
python <skill>/scripts/telemetry.py init --dir <scratchpad>
```

The command prints the JSONL path. Reuse that exact path for the whole
objective and note it in `ledger.md`. Record events like:

```bash
python <skill>/scripts/telemetry.py record --file <path> \
  --cycle 1 --lot L1 --role executor \
  --model sonnet --effort medium --subagent-type general-purpose \
  --result PASS --category bounded-code --risk standard \
  --material yes --verification deterministic
```

Record each turn twice with the same key (cycle, lot, role, model, rework
mode; pass the same effort on both): `--phase open` at spawn and `--phase close` with the result. The report
merges the pair into one turn. A single event without phase is one atomic
turn.

```bash
python <skill>/scripts/telemetry.py record --file <path> --cycle 2 --lot L5 --phase open \
  --role executor --model opus --effort high --risk critical --material yes --exclusive host:srv1116117
python <skill>/scripts/telemetry.py record --file <path> --cycle 2 --lot L5 --phase close \
  --role executor --model opus --effort high --risk critical --material yes --result PASS --verification deterministic
```

Use `--help` for the complete command schema.

## Required events

Record every:
- planner child turn;
- executor child turn;
- independent verifier turn;
- `SendMessage` rework;
- fresh replacement spawn;
- orchestrator direct execution of material work.

Roles:
`discovery | planner | executor | verifier | rework | replacement | orchestrator`

`discovery` is a read-only turn of the cycle 0 discovery wave; it counts as a
child turn but never as a lot. A turn run by `agent()` inside a `Workflow`
wave adds `--engine workflow`.

The close event inherits what the open recorded: fields omitted at close
(`--material` included) keep their open values.

Results:
`PASS | FAIL | BLOCKED | CANCELLED | UNKNOWN`

With `--result BLOCKED`, add `--block-kind` among
`permission | dependency | user-decision | external | other`; `permission`
gives the lot status `BLOCKED-PERMISSION` in the report.

Orchestrator material executions require `--exec-class`:
- `authorized` with `--exec-reason small | single-browser | user-gate | non-delegable-tool | trivial-glue`,
  for a lot declared in the plan as orchestrator-executed (`small`: below the
  delegation floor);
- `fallback` for any other orchestrator execution of delegable work.

Exclusive resources: `--exclusive <resource>` on the open event of the lot that
holds it (repeatable); `--writes <resource>` on any turn that writes to a
shared resource. Name resources stably, for example `demarches-app:main`,
`host:srv1116117`, `release:content`.

Models: exactly the `model` value passed to the Agent tool (`haiku`, `sonnet`,
`opus`, `fable`). The script derives the capability tier automatically; pass
`--capability` only for a model it does not know.

Effort: `--effort low | medium | high | xhigh | max` on every child turn, the
value passed to the Agent tool or, when none was passed, the model's default
(`medium` for `opus` and `haiku`, `high` for `sonnet` and `fable`). When the
session forces a model or effort, record the effective values shown by
`/tasks`. A child turn without effort is reported, and an `opus` turn without
effort counts as top-tier.

Rework modes (`--rework-mode`), one per rework or replacement event:
`sendmessage | fresh_same_tier | effort_up | tier_up | spec_fix | reword`
(`reword` = the spawn was refused by the classifier and re-issued with a
reworded prompt).

For escalations, record:
- `--initial-model`;
- `--escalation-from` and `--escalation-to` as routes (`sonnet@medium`,
  `opus@medium`);
- `--escalation-reason` among
  `instruction_miss | context_failure | depth_failure | capability_failure | specification_failure | permission_block | other`.

Token and credit usage is not visible to the orchestrator; never estimate or
record it. The user can read usage per subagent with `/usage`.

## Reports

At a cycle boundary or on user request:

```bash
python <skill>/scripts/telemetry.py report --file <path>
```

For machine-readable output add `--json`.

## Core metrics

The report exposes:

- child turns by model, effort, route (`model@effort`), tier, role, and
  `subagent_type`;
- first-pass success rate, overall, by initial model, and by initial route;
- retry rate and rework-mode distribution;
- escalation rate and escalation matrix;
- delegation continuity, computed over cycles that require delegation (a
  cycle whose only material work is authorized orchestrator execution is
  excluded from the denominator and listed separately);
- orchestrator material-execution events by class (`authorized`, `fallback`,
  `unclassified` for legacy files) and by reason;
- per-cycle top-tier turns (`fable`, or `opus` at `high`+) against the cap
  of the cycle's class, taken from the highest `--risk` recorded in it:
  standard 0, demanding 1, critical `max(2, C + 1)`; a cycle with no recorded
  risk (legacy files) keeps `max(2, C + 1)`;
- per-cycle child turns against the turn budget of the cycle's class
  (`N + 1`, `N + min(2, N) + 1`, `N + min(2, N) + 2`, `N` = delegated
  execution lots of the cycle); a cycle that records effort but no `--risk`
  is reported, since its budgets cannot be checked;
- lot statuses from each lot's last material turn, delegated or executed by
  the orchestrator, so a lot reopened after invalidated evidence is not
  reported `DONE`; material lots counted as delegated plus
  orchestrator-executed;
- first-pass success over lots whose first turn has a result (a turn still
  open is not a failure);
- lots whose final status is `BLOCKED-PERMISSION`, and separately every lot
  that was ever permission-blocked;
- lot statuses, `BLOCKED` by kind, `BLOCKED-PERMISSION` lots;
- exclusive resources held and any write on a held resource;
- merged open/close pairs;
- top-tier share of child turns.

## Routing diagnostics

Interpret telemetry; do not merely print numbers.

### Possible under-routing
- low first-pass success for a recurring route;
- repeated escalation from the same starting route;
- repeated multi-tier jumps after failure.

### Possible over-routing
- top-tier routes, or any route at `xhigh`/`max`, on clearly mechanical
  deterministic lots;
- independent verifiers where deterministic evidence already proved the
  criterion.

### Possible orchestration collapse
- later material cycles without executor delegation, excluding cycles made
  only of authorized orchestrator executions;
- any `fallback` orchestrator material-execution event;
- `unclassified` orchestrator events (legacy files): treated as fallback until
  classified;
- authorized `small` executions are not collapse; many of them in one cycle
  suggest lots were cut too fine, and the opposite (small lots delegated) shows
  as child turns that cost more than the work;
- first wave delegated but subsequent waves executed locally.

### Permissions and sequencing
- any `BLOCKED-PERMISSION` lot: the rule should have been requested in the
  plan's `Authorizations and tools` step;
- any `Exclusivity breach`: a write on a resource while another lot held it.

### Rework discipline
- replacements spawned where a `sendmessage` rework was never tried, unless no
  agent could be resumed (a refused spawn re-issued with `reword`, or a lot run
  with `--engine workflow`);
- more than two reworks for one diagnosed failure mode of a lot (grouped by
  `--escalation-reason`).

Do not enforce arbitrary target percentages.

## Final Routing Audit

At `DONE`, `BLOCKED`, or `CANCELLED`, include a concise audit after the actual
outcome:

1. number of cycles and material lots (delegated and orchestrator-executed);
2. child turns by route (`model@effort`), tier, role, and `subagent_type`;
3. planned versus consumed budget per cycle, including top-tier turns;
4. first-pass success;
5. retries, rework modes, and escalation matrix;
6. verification summary;
7. delegation continuity, authorized orchestrator executions by reason, and
   fallback events;
8. permission blocks, exclusive resources held, and any breach;
9. routing anomalies and recommendations;
10. the statement that token/credit usage is not visible to the orchestrator,
    with a pointer to `/usage` for the per-subagent breakdown.

The audit supports tuning future routing; it never replaces the outcome and
verification report.
