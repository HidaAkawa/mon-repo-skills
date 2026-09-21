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
2. `record` immediately after the child returns or is cancelled.

This ordering makes the route a real decision rather than an after-the-fact
explanation. `decide` prints the generated attempt id:

```bash
python scripts/telemetry.py decide --file <path> \
  --cycle 1 --lot L1 --role executor \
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
  --attempt-id <attempt-id> --result PASS --verification deterministic
```

Keep each decision compact: 1–4 short observable criteria and one short routing
reason. Do not store child prompts, detailed rationales, transcripts, or hidden
reasoning.

Normal model selection does not require user approval. The task's authority and
side effects still govern whether the delegated action itself requires approval.

## Decision fields and enforcement

Each pre-launch decision records:

- operation: `extraction_mechanical | synthesis_classification |
  implementation | complex_diagnosis | critical_action`;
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

Use `--initial-model`, `--initial-effort`, `--escalation-from`,
`--escalation-to`, and `--escalation-reason` on the new `decide` record. Do not
encode a missing or contradictory input as an effort or capability failure.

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
- retry and escalation rates plus escalation matrix;
- material delegation continuity by cycle;
- orchestrator direct-execution events when explicitly recorded;
- exact platform token/credit totals when available.

## Routing diagnostics

Interpret telemetry; do not merely print numbers.

Flag possible under-routing when a recurring initial route repeatedly fails or
requires the same evidence-backed escalation.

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
