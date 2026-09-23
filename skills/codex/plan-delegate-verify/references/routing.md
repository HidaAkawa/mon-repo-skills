# Routing and Escalation Reference

Read this reference before the first delegation. Revisit the relevant section
when a route is non-obvious, a lot fails, or telemetry suggests systematic
under- or over-routing.

## Goal

Minimize expected total cost:

`execution_cost + verification_cost + P(failure)*rework_cost + P(undetected_failure)*consequence_cost`

`consequence_cost` comes from what the delegated action or directly relied-upon
output can cause. It does not come from the prestige, vocabulary, or general
complexity of the domain being studied.

Do not optimize for a predetermined model distribution.

## Separate the routing axes

Assess these independently:

1. **Operation category** — the work the child will actually execute.
2. **Execution difficulty** — concrete reasoning or tool difficulty inside that
   work.
3. **Action consequence** — the impact of a wrong action or a wrong output that
   will be used without a later safety gate.

A complicated repository can still present a simple extraction task. Conversely,
a short input can require difficult diagnosis. A security-related subject is not
automatically a critical action, and a large corpus is not automatically a hard
reasoning problem.

Evidence of execution difficulty can include mutually inconsistent authoritative
sources that must be reconciled, non-local causal reasoning demonstrated by
traces, a proof obligation, or a prior comparable attempt that failed for a
diagnosed effort or capability reason.

The following are not sufficient on their own:

- many files, issues, or pages;
- security, infrastructure, cryptography, legal, or financial vocabulary;
- an unfamiliar repository or technology;
- generic labels such as “complex”, “important”, or “sensitive”;
- a preference to be extra safe.

For volume, partition, paginate, or parallelize first. For missing or ambiguous
inputs, repair the inputs first.

## Runtime-relative capability profiles

Build the capability ladder only from models exposed by the active collaboration
tool, conceptually:

`efficient → balanced → strong → frontier`

Use only actual model identifiers and supported reasoning-effort levels. Collapse
missing rungs; never invent a model. If a conceptual starting rung is absent,
resolve it to the cheapest available model expected to meet it and record that
resolved route as the baseline for the attempt. If the resolved baseline differs
from the category table, cite the relevant runtime availability in baseline
evidence; a domain label is not valid baseline evidence.

Capability and effort are separate. Choose the lowest supported effort expected
to work at the selected capability. Do not increase both dimensions merely for
convenience.

## Initial routes by operation

| Operation category | Includes | Initial route |
|---|---|---|
| `extraction_mechanical` | Listing, filtering, counting, field extraction, deterministic comparison, test/lint/build execution, schema checks | Efficient / low |
| `synthesis_classification` | Bounded summarization, deduplication, grouping, labeling, or ranking against an explicit rubric | Efficient / low |
| `analytical_review` | Challenge a proposed plan against sources, derive justified dependencies/gates, distinguish contracts, reconcile requirements across artifacts | Balanced / medium |
| `implementation` | Ordinary code or artifact changes with testable acceptance criteria | Balanced / medium |
| `complex_diagnosis` | Non-local causality, conflicting evidence, subtle architecture or security reasoning whose difficulty is demonstrated | Strong / medium |
| `critical_action` | Production, destructive, irreversible, privileged, secret-bearing, or similarly high-consequence action | Strongest suitable / high |

The initial route is resolved against the actual runtime. Down-route when the
lot is unusually bounded and still reliable. An upward exception must use one of
these bases:

- `difficulty` — cite the concrete difficulty in the assigned operation;
- `consequence` — cite the critical consequence of a wrong action or directly
  relied-upon output.

`complex_diagnosis` requires difficulty evidence. `critical_action` requires a
critical consequence and consequence evidence. A read-only output is critical
only when it will directly drive an imminent high-consequence action without an
adequate later safety gate; state that dependency explicitly.

## Mandatory decision before launch

Before choosing a category, inspect representative inputs and the judgment the
done criteria demand. Applying supplied labels is bounded classification;
deciding whether the labels, dependencies or closure conditions are valid is
analytical review even if the deliverable is only Markdown or JSON. State the
concrete judgment in the routing reason. Use complex diagnosis only for the
additional demonstrated difficulty in that category, not as a synonym for review.

For mixed work, separate cheap extraction from judgment when their outputs can
be verified independently; otherwise route the whole lot for its hardest
required judgment. Do not fragment every issue into an agent turn or PR.
Before dispatching implementation, trace the difficult interactions among its
inputs, components and downstream uses; include representative combined cases
in the acceptance criteria. If sources or criteria are missing or contradictory,
repair them rather than treating that uncertainty as a reason to upgrade.
When suitability is uncertain, calibrate on a representative bounded lot before
launching a large wave of equivalent analyses. Include a semantic check in that
calibration; coverage alone cannot establish route suitability.

Before every child-agent call, including planner, verifier, rework, and
replacement calls, record one compact decision:

```text
L3/a1 | synthesis_classification | success: all issue IDs accounted for; groups
have explicit rationale | baseline: efficient/low | route: <model>
efficient/low | basis: initial — bounded read-only classification
```

Keep this to one compact record with 1–4 observable success criteria. Record:

- operation category;
- success criteria;
- resolved baseline capability and effort;
- exact model, capability class, and effort selected;
- basis and short level justification;
- concrete difficulty or consequence evidence for an upward exception.

Write the record before launch. Do not ask the user to approve normal routing;
approval is governed by the delegated action, not by model selection.

## Scenario checks

Use these as routing tests, not as model-name prescriptions:

| Scenario | Expected initial route | Why |
|---|---|---|
| Inventory issue fields in a security repository | `extraction_mechanical`, efficient/low | Read-only structured extraction; “security” describes the repository, not the operation |
| Group those issues using an explicit taxonomy | `synthesis_classification`, efficient/low | Bounded documentary judgment; escalate only if concrete conflicting semantics appear |
| Challenge existing issue groups and derive execution gates from issue bodies | `analytical_review`, balanced/medium | Requires judging dependency necessity and preserving contract alternatives, not applying a supplied taxonomy |
| Inventory a very large issue set | Partitioned `extraction_mechanical`, efficient/low | Volume changes decomposition, not reasoning capability |
| Implement an ordinary multi-file feature with tests | `implementation`, balanced/medium | Material construction and integration with deterministic checks |
| Diagnose an intermittent distributed race from conflicting traces | `complex_diagnosis`, strong/medium | Non-local causality is concrete difficulty |
| Rotate production credentials | `critical_action`, strongest suitable/high | A wrong action has immediate privileged and potentially irreversible consequences |

The first two scenarios remain at their initial economic routes even when the
repository contains sophisticated security or infrastructure code. A higher
route needs evidence about the delegated analysis itself.

## Escalation diagnosis

### Input/specification failure

Examples: wrong requirement, stale source, missing field, contradictory rubric,
or unavailable dependency.

Action: correct the input or source of truth, then reroute. Do not upgrade.
After any failed attempt, check sources and acceptance criteria before assigning
effort or capability failure. Record the observed failed criterion and the
specific cause; a shared diagnosis label such as `instruction_miss` does not by
itself mean two attempts had the same failure mode.

### Narrow instruction miss

The model appears capable but missed a bounded instruction.

Action: same model, same effort, targeted retry with concrete failure evidence.

### Effort insufficiency

The inputs are adequate and the model capability remains suitable, but the
observed reasoning is incomplete or shallow.

Action: keep the model and raise effort one supported step.

### Capability insufficiency

Evidence shows that the model cannot reliably perform the operation despite
adequate inputs, a clean context, appropriate effort, and targeted feedback.

Action: move one capability step up and retain the lowest adequate effort.

### Context failure

The agent appears confused by accumulated or irrelevant context.

Action: use a fresh context at the same capability and effort first.

## Escalation discipline

Change one dimension at a time. Do not jump from the resolved initial route to
the strongest model and highest effort unless critical consequence evidence or a
demonstrated difficulty independently warrants that initial route.

Record the failed criterion, diagnosis, old route, new route, and reason in
telemetry. A model upgrade must use `capability_failure`; an effort-only upgrade
must use `effort_failure`; an input failure must not be encoded as either.

## Session-local adaptation

Use repeated evidence from genuinely similar operations to adjust later routing:

- if equivalent low-cost lots repeatedly need the same escalation, start later
  equivalents one step higher and cite those attempts;
- if a higher route consistently passes with ample deterministic margin, consider
  a lower start for later equivalents.

One failure is not enough to redefine a category route.
Repeated semantic failures are a re-planning signal, not proof that the model is
too weak. Compare failed criteria, prompt clarity, primary inputs and actual
judgment demanded; correct a misclassified operation before treating a change
as an effort or capability failure. Record any such reclassification explicitly
with `other` and its concrete explanation. Never infer economic savings from
turn counts alone: parent verification and rework also consume resources.

## Orchestrator route

The orchestrator should remain capable enough to plan, route, integrate, and
diagnose failures. It should not perform substantial executor work merely because
its own model is stronger.

Treat orchestrator compute as scarce too.
