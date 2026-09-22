# Verification Reference

Read this reference when deterministic evidence is insufficient, when work is
critical, or when deciding whether an independent verifier is worth its cost.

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
