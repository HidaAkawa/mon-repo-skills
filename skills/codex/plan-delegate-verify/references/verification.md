# Verification Reference

Read this reference when deterministic evidence is insufficient, when work is
critical, or when deciding whether an independent verifier is worth its cost.
For dry-run behavior checks, use [evaluation.md](evaluation.md).

## Evidence hierarchy

Prefer primary and reproducible evidence:

1. automated tests / assertions;
2. typecheck / lint / build / static analysis;
3. runtime probes, queries, logs, schema checks;
4. direct artifact / diff / rendered-output inspection;
5. independent semantic review.

Never accept an executor summary as proof.

## Deterministic-first rule

If objective checks fully prove every done criterion, do not spend premium model
capacity on a redundant semantic verifier.

Examples:
- deterministic transformation with golden-file test;
- compilation + complete unit/integration tests;
- schema migration checked by authoritative query;
- exact calculation that can be independently recomputed.

## Semantic verification

For analytical review, define structural and semantic criteria separately before
launch. Replay decisive structural checks yourself and inspect the source
passages that support the consequential judgments. Verification is orchestrator
work; it does not require a dedicated child for every lot.

For plans, grouped issues and dependency graphs:

- exact inventory, uniqueness, valid references and acyclic ordering prove
  structure only;
- each asserted hard dependency must cite the source ID/passage and explain
  what cannot proceed without the predecessor; distinguish a prerequisite from
  a related topic, coordination preference or partial gate;
- closure conditions must preserve source alternatives, scope and the distinction
  between deciding a policy and implementing it; do not invent stronger closure
  requirements;
- compare prose, structured data, ordering and any executable/copied prompt for
  the same decisions. Regenerate and recheck after the final correction.

Check every decision that controls execution or acceptance. If other semantic
checks are sampled, state their coverage and limits; never label unchecked
criteria PASS. A structural PASS plus a semantic FAIL is an overall FAIL.
Record criterion verdicts, source pointers and the artifact version checked in
an evidence file; telemetry stores a short pointer rather than the full review.
Review following corrective guidance is useful verification but is not an
independent blind review. Do not claim it validates inaccessible live systems.

Keep a compact fact record in that evidence file or the existing ledger: reviewer
identity proven by tool metadata or another direct record, artifact version or
hash, scope, results, limits, proof references, and applicable authorization.
Separate verified facts, interpretation, and unknowns. Check consequential
claims against primary evidence before delivery. Never infer reviewer identity
from writing style or a report template. If an independent report is frozen,
leave it intact and put corrections in a separate resolution note.

A review applies only to the artifact version and scope it checked. After an
edit, recheck affected parts and any evidence made stale; update the version
reference in the existing ledger. Record the later review's scope rather than
assuming that an earlier review covered the delivered version.

Use semantic review when correctness involves architecture, nuanced requirements,
subtle cross-component attack reasoning, regressions, complex analysis, or other
properties that deterministic checks do not fully establish.

Route verification from the verification operation itself. Do not automatically
select a higher capability than the executor. A bounded comparison against an
explicit rubric can use the economic synthesis route even when it verifies work
about security or infrastructure. Use a stronger verifier only when the
unverified criterion contains demonstrated semantic difficulty or the result has
critical consequences; record that evidence in the verifier's own pre-launch
routing decision.

Executor capability is a weak signal, not a routing rule. Prefer an independent
fresh context at the cheapest reliable route. Raise verifier capability when
the attempt must falsify subtle non-local reasoning, reconcile conflicting
primary evidence, or guard a documented critical action.

If the executor already used the strongest available model:
- use a fresh verification context;
- hide executor reasoning and tentative verdict;
- increase effort only when justified.

## Verifier isolation

Provide:
- specification;
- artifacts / relevant files;
- authoritative sources;
- done criteria;
- deterministic evidence.

Do not provide:
- executor rationale;
- executor confidence;
- orchestrator tentative verdict;
- expected answer.

Ask the verifier to try to falsify the result.

## Batch verification

Batch compatible lots when:
- contexts overlap;
- criteria remain independently identifiable;
- combined context remains manageable.

Require separate criterion-by-criterion verdicts.

Do not batch if it makes failures difficult to attribute.

## Verdict format

Every required criterion is:

- `PASS` — evidence proves it;
- `FAIL` — evidence contradicts it;
- `BLOCKED` — verification lacks a required input, authority, or external state.

A material lot is not complete while a required criterion is unverified.
For a verifier mission, first check whether the review itself accurately applied
its criteria. `result=PASS` means the review succeeded; `reviewed_result=FAIL`
may then correctly reject the artifact. A factually wrong review gets
`result=FAIL`; its artifact verdict is unknown until a sound review supplies it.
Some verifier missions produce no binary artifact verdict; leave that field
unset. Keep a correction in the verifier role with the same lot and a link to
the previous attempt.

## Downstream invalidation

After rework, rerun affected checks and invalidate downstream PASS results whose
evidence depended on the failed implementation.

A verification failure that changes architecture, assumptions, dependencies, or
scope triggers re-planning before further downstream material work.

## Critical consequences

For work whose failure can directly cause data loss, financial or safety harm,
privilege exposure, irreversible external action, or major architectural lock-in:

- do not deliberately under-route merely to save quota;
- require deterministic evidence where possible;
- require independent semantic review when semantics matter;
- use fresh verifier context;
- resolve conflicting evidence from primary sources before proceeding.

Classify criticality from the action and use of the result, not from topic words.
A read-only inventory of issues in a security repository is ordinary documentary
work unless its output will directly authorize a critical action without a later
safety gate. Large input volume changes batching, not verifier capability.

## Exact prepared external action

An orchestrator may execute an already specified action directly when delegation
adds no judgment or independent verification. This is a bounded design option,
not an authorization shortcut. Before acting, confirm user authorization for the
exact target and effects, current preconditions, artifact version, and a real
external duplicate control such as an accepted idempotency key. Record pointers
to these checks with `direct-start` in the existing telemetry file. The log is
neither permission nor an execution lock. If authority is missing, finish safe
preparation and ask only for that missing agreement.

After execution, retain the external receipt and check the actual resulting
state, then use `direct-finish`. A timeout or ambiguous response must be marked
`ambiguous`; inspect the external state in read-only mode before considering any
new action. Record the reconciliation. Only a proven `no_effect` permits a new
start for the same target, version and effect, with a fresh idempotency key and
fresh preflight. Do not infer non-execution from a timeout or automatically retry.
The duplicate guard rejects the same action id, idempotency key, or target,
version and effect tuple without that reconciliation in one log. It does not
protect concurrent processes or an external system, so the external duplicate
control remains necessary.

## User handoff

Give a proportionate plain-language summary: current result, blocker if any,
then the next user action only when needed. For that action, name the place to
act, exact entry or selection, and visible success signal. Say clearly when no
action is needed. Put test commands, hashes, routing metrics and review evidence
in a separate short technical section. Do not make the user decode a telemetry
field, fill a routine form, or reconfirm authority already granted.
