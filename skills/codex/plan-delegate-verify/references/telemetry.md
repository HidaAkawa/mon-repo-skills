# Routing Telemetry Reference

Telemetry makes pre-launch routing decisions auditable without keeping prompts,
transcripts, or a verbose journal in model context.

## Storage

When writable temporary storage is available, use:

`scripts/telemetry.py`

Default storage should be outside the user's repository, ideally under the
runtime temporary directory. Never add telemetry files to the repository unless
explicitly requested.

Initialize once per long-running objective:

```bash
python scripts/telemetry.py init
```

The command prints the telemetry file path. Reuse that exact path throughout the
objective.

## Two-phase child-turn record

Every planner, executor, verifier, rework, and replacement turn has two compact
records sharing an attempt id:

1. `decide` immediately before the collaboration tool call;
2. `record` after checking the returned artifact, or after cancellation.

New decisions use schema version 3. Schema 2 and older logs remain readable.
`--cycle`, `--material yes|no` and
`--verification-plan deterministic|semantic|both` must be explicit. A lot is a
stable mission identifier across cycles; an attempt identifies one child turn.
Feedback while an agent is running does not create a new turn. A follow-up that
starts another execution after return does, even when reusing the same agent.
Serialize writes through the orchestrator; this helper is not a concurrent log
writer. Record parent material execution using the standalone `orchestrator`
role with its cycle and material status; it is not a child turn.

This ordering makes the route a real decision rather than an after-the-fact
explanation. `decide` prints the generated attempt id:

```bash
python scripts/telemetry.py decide --file <path> \
  --cycle 1 --lot L1 --role executor --material yes \
  --verification-plan deterministic \
  --operation synthesis_classification \
  --criterion "every issue id is accounted for" \
  --criterion "each group cites its rule" \
  --model <exact-model> --capability efficient --effort low \
  --baseline-capability efficient --baseline-effort low \
  --route-basis initial \
  --routing-reason "bounded read-only classification with an explicit rubric"
```

After the child returns:

```bash
python scripts/telemetry.py record --file <path> \
  --attempt-id <attempt-id> --result PASS --verification deterministic \
  --structural-result PASS --evidence /scratch/L1-checks.json
```

Keep each decision compact: 1–4 short observable criteria and one short routing
reason. Do not store child prompts, detailed rationales, transcripts, or hidden
reasoning.

Normal model selection does not require user approval. The task's authority and
side effects still govern whether the delegated action itself requires approval.

## Decision fields and enforcement

Each pre-launch decision records:

- operation: `extraction_mechanical | synthesis_classification |
  analytical_review | implementation | complex_diagnosis | critical_action`;
- success criteria;
- exact model, capability class, and effort;
- resolved baseline capability and effort after mapping to available models;
- runtime-availability evidence when that baseline differs from the category
  table;
- route basis: `initial | difficulty | consequence`;
- short level justification;
- action consequence: `low | material | critical`;
- concrete difficulty or consequence evidence when applicable.

The script rejects:

- a changed category baseline without `--baseline-evidence` describing runtime
  availability;
- a route above its resolved baseline with `basis=initial`;
- a difficulty exception without `--difficulty-evidence`;
- a consequence route without both `--consequence critical` and
  `--consequence-evidence`;
- `complex_diagnosis` without difficulty evidence;
- `critical_action` without critical-consequence evidence;
- an upward route attributed to `input_failure`;
- an outcome without one unique earlier decision.
- an omitted cycle, material status or verification plan on a new decision;
- a retry without a link to the latest completed attempt of the same lot and
  role family (executor/rework/replacement share one family);
- a PASS missing planned verification dimensions, a contradictory FAIL/BLOCKED
  dimension, or a verified outcome lacking an evidence pointer.

`--structural-result` and `--semantic-result` keep coverage and acceptance
separate. Use `--verification both` and both results when both were checked.
The evidence file holds criterion-level verdicts and artifact/source references.
The helper validates declarations, not the truth of the evidence or file contents.

For a successful verifier mission that issues an artifact verdict, add
`--reviewed-result PASS|FAIL|BLOCKED` to `record`. The ordinary `--result` is the
quality of the review mission against its own criteria. A sound review can have
`--result PASS --reviewed-result FAIL`. A factually flawed review is
`--result FAIL` and supplies no accepted artifact verdict. The option is rejected
for non-verifiers, unsuccessful reviews and schema 2 records. Omit it when the
mission does not produce a binary verdict; old missing values remain unknown.

This is structural enforcement. The orchestrator and verifier must still assess
whether stated evidence is concrete rather than a domain label in disguise.

## Retries and escalation

A retry receives a new pre-launch decision and attempt id. Record the prior route
and one diagnosed reason.

Preferred reasons:

- `input_failure` — repair inputs; no model or effort upgrade;
- `instruction_miss` — targeted retry at the same route;
- `effort_failure` — same model, one supported effort step higher;
- `capability_failure` — one capability step higher;
- `context_failure` — fresh context at the same route first;
- `tool_failure` — repair or replace the tool path;
- `other` — use only with a precise explanation.

Keep `--lot L1`, use `--previous-attempt <prior-id>` and
`--escalation-reason instruction_miss` (or the actual diagnosis) on the new
`decide` record. Retry index, initial route and upward transition are derived
from the prior decision. Never rename a retry to `L1-revision`. New missions
(for example integration after audits) receive new lot IDs and are not escalations.
Do not encode missing or contradictory input as effort or capability failure.
Input, tool, instruction and context repairs retain the prior model and effort;
effort failure increases effort at the same model/capability, and capability
failure moves to a higher-capability model. Check supported runtime steps yourself.

For example, a same-route retry of the decision above uses the same route flags,
`--cycle 2 --lot L1 --role rework --material yes`, the verification plan and
criteria, plus `--previous-attempt <prior-id> --escalation-reason instruction_miss`.
Record its outcome normally; no manually supplied retry count is needed.
For a correction to a verifier's review, keep `--role verifier`, the same lot,
and `--previous-attempt` pointing to its latest completed verifier attempt.

## Prepared action executed by the orchestrator

This optional path applies only to an exact action already authorized for its
target and effects, with current preconditions checked and an external duplicate
control. It does not create general deployment or publication authority.

Before execution, record the action and evidence pointers:

```bash
python scripts/telemetry.py direct-start --file <path> --action-id A1 --cycle 2 \
  --target <exact-target> --artifact-version <hash-or-version> \
  --effect <exact-effect> --authorization-evidence <user-grant-reference> \
  --precondition-evidence <preflight-reference> \
  --duplicate-control <external-control-reference> --idempotency-key <key>
```

Use the key with the actual external action. After inspecting the external
result, record `direct-finish --file <path> --action-id A1 --status confirmed
--receipt <external-id> --result-evidence <state-check-reference>`. For a failed
or ambiguous response, use `--status failed|ambiguous` and the evidence pointer;
an ambiguous outcome calls for read-only reconciliation before any new attempt.
Record that check with `direct-reconcile --file <path> --action-id A1
--status confirmed|no_effect|uncertain --read-only-evidence <query-reference>`;
confirmed also requires `--receipt`. A new `direct-start` for the same target,
version and effect is permitted only when the latest prior action has a
`no_effect` reconciliation and the new start supplies `--reconciled-action A1`
and a fresh idempotency key. An uncertain or confirmed action remains blocked.
The script refuses duplicate action ids, keys, and target/version/effect tuples
without such reconciliation within one log. It is an audit guard, not a
cross-process lock or a substitute for external idempotency. A completed direct
action counts once as an
orchestrator material event and in the material-cycle denominator, not as a child
turn or a delegated mission. A pending direct action remains visibly pending.

## Platform usage

Record input tokens, cached input tokens, output tokens, total tokens, or credits
only when explicitly supplied by the runtime. Never estimate them.

## Reports

At an epoch boundary or on user request:

```bash
python scripts/telemetry.py report --file <path>
```

For machine-readable output:

```bash
python scripts/telemetry.py report --file <path> --json
```

Reports aggregate decisions; they do not print the per-attempt journal.

## Core metrics

The report exposes:

- child turns and raw telemetry-record count;
- child turns by model, capability, effort, role, and operation;
- pre-launch decision coverage and ordering integrity;
- upward exceptions and undocumented upgrades;
- first-pass success by initial model/capability;
- separate first-pass structural and semantic results where recorded;
- retry and escalation rates plus escalation matrix;
- material delegation continuity by cycle;
- orchestrator direct-execution events when explicitly recorded;
- exact platform token/credit totals when available.

First-pass, retry and escalation rates use all attempted material mission
families: execution (`executor/rework/replacement`) and review (`verifier`),
including failures. A shared lot id does not merge those two families. A mission
is currently complete only if its latest outcome passes and no newer attempt is
pending. The first-pass numerator counts mission `PASS` on the first attempt;
the denominator is attempted mission families. Retry and escalation numerators
count families with a later attempt or upward route, respectively, over that same
denominator. First-pass by model/capability uses the first attempt of each
family; structural and semantic rates use only first attempts with an explicit
verdict for that dimension. They are coverage of recorded dimensions, not a
claim about unchecked ones. Attempts are ordered by decisions, not asynchronous
return order. Model/effort counts and premium share describe returned child
turns, including planners and verifiers. Routing coverage divides paired child
outcomes by returned child turns; direct actions are excluded.

Delegation continuity divides material cycles containing a returned delegated
execution or verifier turn by material cycles with any returned material turn.
An orchestrator direct action contributes to the denominator only. Unknown
material status or cycle makes continuity unavailable. The report separately
counts direct-action cycles and material cycles with no recorded delegation or
bounded direct action; the latter can signal orchestration collapse.
Artifact-review counts
use returned verifier turns: known `reviewed_result` values count only on a
successful review; absent or inadmissible values are unknown. They are not
inferred from `result` or old prose, and no binary verdict is required.

Legacy logs remain readable. Missing v2/v3 lineage, an unknown first mission
result, or invalid/pending pairs makes first-pass/retry/escalation rates
unavailable (`null`); unknown material status or missing cycle makes continuity
unavailable. An unknown artifact verdict affects only its separate count.
Counts still describe the IDs actually recorded, not reconstructed missions.
Reconcile against the ledger in a separate, explicitly labelled audit when
possible; never rewrite old decisions or infer links from lot-name suffixes.
Empty or partial data is not evidence of efficient routing. Usage totals include
only exposed values and may be partial; no runtime price or savings is inferred.

## Routing diagnostics

Interpret telemetry; do not merely print numbers.

Flag possible under-routing when a recurring initial route repeatedly fails or
requires the same evidence-backed escalation.
First check input quality, missed instructions, operation classification and
semantic failure evidence. A low acceptance rate alone cannot distinguish these
causes from insufficient effort or capability. Compare genuinely similar lots.

Flag possible over-routing when:

- an upward route lacks difficulty or critical-consequence evidence;
- strong/frontier capability handles extraction or bounded synthesis without an
  evidence-backed exception;
- high effort is used where deterministic work at the baseline suffices;
- a premium semantic verifier duplicates complete deterministic evidence.

Flag possible orchestration collapse when later material cycles stop delegating
or the orchestrator increasingly executes material lots itself.

Do not enforce a target distribution of models.

## Final Routing Audit

At `DONE`, `BLOCKED`, or `CANCELLED`, include a concise audit:

1. number of cycles and material lots;
2. usage by model, effort, capability, role, and operation;
3. pre-launch decision coverage and exception count;
4. first-pass success, retries, and escalation matrix;
5. verification summary and delegation continuity;
6. routing anomalies or recommendations;
7. exact platform tokens/credits if available, otherwise an explicit statement
   that the runtime did not expose them.

The audit supports future tuning; it does not replace the actual outcome and
verification report.
