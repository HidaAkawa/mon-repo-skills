#!/usr/bin/env python3
"""Lightweight append-only routing telemetry for plan-delegate-verify.

Stores JSONL outside the repository by default and produces compact aggregate
reports. Standard-library only.
"""

from __future__ import annotations

import argparse
import json
import tempfile
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROLES = ("planner", "executor", "verifier", "rework", "replacement")
EXECUTION_ROLES = {"executor", "rework", "replacement"}
MATERIAL_MISSION_ROLES = EXECUTION_ROLES | {"verifier"}
RESULTS = ("PASS", "FAIL", "BLOCKED", "CANCELLED", "UNKNOWN")
REVIEWED_RESULTS = ("PASS", "FAIL", "BLOCKED")
CAPABILITIES = ("efficient", "balanced", "strong", "frontier", "unknown")
MATERIAL = ("yes", "no", "unknown")
OPERATIONS = (
    "extraction_mechanical",
    "synthesis_classification",
    "analytical_review",
    "implementation",
    "complex_diagnosis",
    "critical_action",
)
CONSEQUENCES = ("low", "material", "critical")
ROUTE_BASES = ("initial", "difficulty", "consequence")
ESCALATION_REASONS = (
    "input_failure",
    "instruction_miss",
    "effort_failure",
    "capability_failure",
    "context_failure",
    "tool_failure",
    "other",
)
CAPABILITY_RANK = {name: rank for rank, name in enumerate(CAPABILITIES[:-1])}
EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
EFFORT_RANK = {name: rank for rank, name in enumerate(EFFORTS)}
INITIAL_ROUTES = {
    "extraction_mechanical": ("efficient", "low"),
    "synthesis_classification": ("efficient", "low"),
    "analytical_review": ("balanced", "medium"),
    "implementation": ("balanced", "medium"),
    "complex_diagnosis": ("strong", "medium"),
    "critical_action": ("frontier", "high"),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_path() -> Path:
    base = Path(tempfile.gettempdir()) / "plan-delegate-verify"
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{uuid.uuid4().hex}.jsonl"


def append_event(path: Path, event: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise SystemExit(f"Telemetry file not found: {path}")
    events = []
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"Invalid JSONL at line {lineno}: {e}") from e
    return events


def is_higher(value: str | None, baseline: str | None,
              ranks: dict[str, int]) -> bool:
    """Return whether a known route value is above its resolved baseline."""
    if value not in ranks or baseline not in ranks:
        return False
    return ranks[value] > ranks[baseline]


def materialize_turns(
    records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Pair pre-launch decisions with outcomes while accepting legacy events."""
    decisions: dict[str, tuple[int, dict[str, Any]]] = {}
    outcome_ids: set[str] = set()
    turns: list[tuple[int, dict[str, Any]]] = []
    duplicate_decisions = 0
    duplicate_outcomes = 0
    orphan_outcomes = 0
    outcomes_before_decisions = 0

    for index, event in enumerate(records):
        if event.get("phase") != "decision":
            continue
        attempt_id = event.get("attempt_id")
        if not attempt_id or attempt_id in decisions:
            duplicate_decisions += 1
            continue
        decisions[str(attempt_id)] = (index, event)

    for index, event in enumerate(records):
        phase = event.get("phase")
        if phase == "decision":
            continue
        if phase == "reconciliation":
            continue
        if phase != "outcome":
            turns.append((index, event))
            continue

        attempt_id = str(event.get("attempt_id") or "")
        if not attempt_id or attempt_id not in decisions:
            orphan_outcomes += 1
            turns.append((index, event))
            continue
        if attempt_id in outcome_ids:
            duplicate_outcomes += 1
            continue

        decision_index, decision = decisions[attempt_id]
        if decision_index >= index:
            outcomes_before_decisions += 1
        merged = {**decision, **event}
        merged["decision_timestamp"] = decision.get("timestamp")
        merged["outcome_timestamp"] = event.get("timestamp")
        turns.append((decision_index, merged))
        outcome_ids.add(attempt_id)

    pending_decisions = sorted(set(decisions) - outcome_ids)
    turns.sort(key=lambda item: item[0])
    integrity = {
        "records": len(records),
        "decisions": len(decisions),
        "matched_outcomes": len(outcome_ids),
        "legacy_or_unpaired_turns": len(turns) - len(outcome_ids),
        "orphan_outcomes": orphan_outcomes,
        "pending_decisions": len(pending_decisions),
        "pending_attempt_ids": pending_decisions[:5],
        "duplicate_decisions": duplicate_decisions,
        "duplicate_outcomes": duplicate_outcomes,
        "outcomes_before_decisions": outcomes_before_decisions,
    }
    return [event for _, event in turns], integrity


def pct(n: int | float, d: int | float) -> float | None:
    return None if not d else round(100.0 * n / d, 1)


def aggregate(events: list[dict[str, Any]]) -> dict[str, Any]:
    turns, integrity = materialize_turns(events)
    by_model = Counter()
    by_capability = Counter()
    by_effort = Counter()
    by_role = Counter()
    by_result = Counter()
    by_operation = Counter()
    by_route_basis = Counter()
    by_consequence = Counter()
    escalation_matrix = Counter()

    upward_exceptions = 0
    undocumented_upgrades = 0
    low_cost_premium_without_evidence = 0
    baseline_adjustments = 0
    undocumented_baseline_adjustments = 0

    token_totals = Counter()
    credit_total = 0.0
    credits_seen = False

    lot_events: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    cycles_with_material = set()
    cycles_with_delegated_material = set()
    cycles_with_direct_material = set()
    orchestrator_material = 0
    direct_action_status = Counter()
    review_verdicts = Counter()
    reconciliations = {e.get("action_id"): e for e in events
                       if e.get("phase") == "reconciliation"}

    for e in turns:
        if e.get("role") != "orchestrator":
            by_model[e.get("model") or "unknown"] += 1
            by_capability[e.get("capability") or "unknown"] += 1
            by_effort[e.get("effort") or "unknown"] += 1
            by_role[e.get("role") or "unknown"] += 1
            by_result[e.get("result") or "UNKNOWN"] += 1
            by_operation[e.get("operation") or e.get("category") or "unknown"] += 1
            by_route_basis[e.get("route_basis") or "unknown"] += 1
            by_consequence[e.get("consequence") or "unknown"] += 1

        operation = e.get("operation")
        if operation in INITIAL_ROUTES:
            canonical_capability, canonical_effort = INITIAL_ROUTES[operation]
            if (
                e.get("baseline_capability") != canonical_capability
                or e.get("baseline_effort") != canonical_effort
            ):
                baseline_adjustments += 1
                if not e.get("baseline_evidence"):
                    undocumented_baseline_adjustments += 1

        upward = is_higher(
            e.get("capability"), e.get("baseline_capability"), CAPABILITY_RANK
        ) or is_higher(e.get("effort"), e.get("baseline_effort"), EFFORT_RANK)
        if upward:
            upward_exceptions += 1
            basis = e.get("route_basis")
            documented = (
                basis == "difficulty" and bool(e.get("difficulty_evidence"))
            ) or (
                basis == "consequence"
                and e.get("consequence") == "critical"
                and bool(e.get("consequence_evidence"))
            )
            if not documented:
                undocumented_upgrades += 1

        if (
            e.get("operation")
            in {"extraction_mechanical", "synthesis_classification"}
            and e.get("capability") in {"strong", "frontier"}
            and e.get("route_basis") not in {"difficulty", "consequence"}
        ):
            low_cost_premium_without_evidence += 1

        role = e.get("role")
        if e.get("lot") and role in MATERIAL_MISSION_ROLES:
            family = "review" if role == "verifier" else "execution"
            lot_events[(str(e["lot"]), family)].append(e)
        if role == "verifier":
            verdict = e.get("reviewed_result")
            # Old logs have no artifact verdict; a failed review cannot supply one.
            admissible = (e.get("schema_version") == 3 and e.get("result") == "PASS"
                          and verdict in REVIEWED_RESULTS)
            review_verdicts[verdict if admissible else "UNKNOWN"] += 1
        if role == "orchestrator" and e.get("action_id"):
            reconciled = reconciliations.get(e["action_id"])
            status = ("reconciled_" + reconciled["status"]) if reconciled else e.get("action_status")
            direct_action_status[status or "pending"] += 1

        src, dst = e.get("escalation_from"), e.get("escalation_to")
        if src and dst:
            escalation_matrix[f"{src} -> {dst}"] += 1

        for key in ("input_tokens", "cached_input_tokens", "output_tokens", "total_tokens"):
            val = e.get(key)
            if isinstance(val, (int, float)):
                token_totals[key] += val

        val = e.get("credits")
        if isinstance(val, (int, float)):
            credits_seen = True
            credit_total += float(val)

        material = e.get("material", "unknown")
        cycle = e.get("cycle")
        if material == "yes" and cycle is not None:
            cycles_with_material.add(str(cycle))
            if e.get("role") in MATERIAL_MISSION_ROLES:
                cycles_with_delegated_material.add(str(cycle))
            if e.get("role") == "orchestrator" and e.get("action_id"):
                cycles_with_direct_material.add(str(cycle))

        if e.get("role") == "orchestrator" and material == "yes":
            orchestrator_material += 1

    returned_ids = {e.get("attempt_id") for e in turns}
    direct_action_status["pending"] += sum(
        e.get("phase") == "decision" and bool(e.get("action_id"))
        and e.get("attempt_id") not in returned_ids for e in events
    )

    completed_lots = 0
    first_pass_pass = 0
    retried_lots = 0
    escalated_lots = 0
    first_pass_by_model = defaultdict(lambda: [0, 0])
    first_pass_by_cap = defaultdict(lambda: [0, 0])
    attempted_lots = 0
    first_pass_dimensions = {key: [0, 0] for key in ("structural", "semantic")}
    pending_lots = {(e.get("lot"), "review" if e.get("role") == "verifier" else "execution") for e in events
                    if e.get("phase") == "decision"
                    and e.get("role") in MATERIAL_MISSION_ROLES
                    and e.get("attempt_id") not in returned_ids}

    for lot_key, execs in lot_events.items():
        attempted_lots += 1
        final_results = [e.get("result") for e in execs]
        if final_results[-1] == "PASS" and lot_key not in pending_lots:
            completed_lots += 1

        first = execs[0]
        for dimension, counts in first_pass_dimensions.items():
            verdict = first.get(f"{dimension}_result")
            if verdict in {"PASS", "FAIL", "BLOCKED"}:
                counts[1] += 1
                counts[0] += verdict == "PASS"
        passed_first = first.get("result") == "PASS"
        if passed_first:
            first_pass_pass += 1

        fm = first.get("model") or "unknown"
        fc = first.get("capability") or "unknown"
        first_pass_by_model[fm][1] += 1
        first_pass_by_cap[fc][1] += 1
        if passed_first:
            first_pass_by_model[fm][0] += 1
            first_pass_by_cap[fc][0] += 1

        if len(execs) > 1:
            retried_lots += 1
        if any(e.get("escalation_from") and e.get("escalation_to") for e in execs[1:]):
            escalated_lots += 1

    def success_map(d):
        return {
            k: {"passed": v[0], "total": v[1], "rate_pct": pct(v[0], v[1])}
            for k, v in sorted(d.items())
        }

    premium = by_capability["strong"] + by_capability["frontier"]

    child_turns = [e for e in turns if e.get("role") != "orchestrator"]
    lineage_known = all(e.get("schema_version") in {2, 3} for e in child_turns)
    unknown_first_results = sum(
        es[0].get("result") not in RESULTS[:-1] for es in lot_events.values()
    )
    material_unknown = sum(e.get("material") not in {"yes", "no"}
                           or e.get("cycle") is None for e in turns)
    integrity_ok = not any(integrity[k] for k in (
        "orphan_outcomes", "duplicate_decisions", "duplicate_outcomes",
        "outcomes_before_decisions", "pending_decisions"))
    rates_reliable = lineage_known and integrity_ok and not unknown_first_results
    paired_child_turns = sum(e.get("phase") == "outcome" for e in child_turns)
    report = {
        "events": len(child_turns),
        "telemetry_records": len(events),
        "completed_lots": completed_lots,
        "attempted_lots": attempted_lots,
        "data_quality": {
            "lineage_known": lineage_known,
            "material_unknown_turns": material_unknown,
            "unknown_first_results": unknown_first_results,
            "rates_reliable": rates_reliable,
        },
        "by_model": dict(by_model),
        "by_capability": dict(by_capability),
        "by_effort": dict(by_effort),
        "by_role": dict(by_role),
        "by_result": dict(by_result),
        "by_operation": dict(by_operation),
        "by_route_basis": dict(by_route_basis),
        "by_consequence": dict(by_consequence),
        "routing_decisions": {
            "coverage_pct": pct(paired_child_turns, len(child_turns)),
            "baseline_adjustments": baseline_adjustments,
            "undocumented_baseline_adjustments": undocumented_baseline_adjustments,
            "upward_exceptions": upward_exceptions,
            "undocumented_upgrades": undocumented_upgrades,
            "low_cost_premium_without_evidence": low_cost_premium_without_evidence,
            "integrity": integrity,
        },
        "first_pass": {
            "passed": first_pass_pass,
            "total": attempted_lots,
            "rate_pct": pct(first_pass_pass, attempted_lots) if rates_reliable else None,
            "by_model": success_map(first_pass_by_model) if rates_reliable else {},
            "by_capability": success_map(first_pass_by_cap) if rates_reliable else {},
            "by_dimension": success_map(first_pass_dimensions) if rates_reliable else {},
        },
        "retry": {
            "lots": retried_lots,
            "rate_pct": pct(retried_lots, attempted_lots) if rates_reliable else None,
            "turns": sum((e.get("retry") or 0) > 0 for e in child_turns),
        },
        "escalation": {
            "lots": escalated_lots,
            "rate_pct": pct(escalated_lots, attempted_lots) if rates_reliable else None,
            "matrix": dict(escalation_matrix),
        },
        "delegation": {
            "cycles_with_material": len(cycles_with_material),
            "cycles_with_delegated_material": len(cycles_with_delegated_material),
            "cycles_with_direct_material": len(cycles_with_direct_material),
            "unexplained_nondelegated_cycles": len(cycles_with_material - cycles_with_delegated_material - cycles_with_direct_material),
            "continuity_pct": pct(
                len(cycles_with_delegated_material), len(cycles_with_material)
            ) if not material_unknown and integrity_ok else None,
            "orchestrator_material_events": orchestrator_material,
        },
        "artifact_reviews": {
            "verifier_turns": sum(review_verdicts.values()),
            "known_verdicts": sum(review_verdicts[k] for k in REVIEWED_RESULTS),
            "unknown_verdicts": review_verdicts["UNKNOWN"],
            "by_verdict": {k: review_verdicts[k] for k in REVIEWED_RESULTS},
        },
        "direct_actions": dict(direct_action_status),
        "premium_capability_share_pct": pct(premium, len(child_turns)),
        "platform_usage": {
            **dict(token_totals),
            "credits": round(credit_total, 4) if credits_seen else None,
            "available": bool(token_totals or credits_seen),
        },
    }
    report["diagnostics"] = diagnostics(report)
    return report


def diagnostics(r: dict[str, Any]) -> list[str]:
    out = []
    fp = r["first_pass"]["rate_pct"]
    er = r["escalation"]["rate_pct"]
    dc = r["delegation"]["continuity_pct"]
    routing = r["routing_decisions"]
    integrity = routing["integrity"]
    quality = r["data_quality"]
    if not r["events"]:
        out.append("No returned child turns; routing effectiveness cannot yet be assessed.")
    if not quality["rates_reliable"]:
        out.append("First-pass/retry/escalation rates unavailable: legacy lineage or incomplete/invalid records; counts describe recorded IDs only. Reconcile against the ledger without rewriting raw events.")
    if quality["material_unknown_turns"]:
        out.append("Delegation continuity unavailable: material classification or cycle is missing.")

    coverage = routing["coverage_pct"]
    if r["events"] and coverage is not None and coverage < 100:
        out.append(
            "Routing decision coverage is incomplete; every child launch needs "
            "a pre-launch decision."
        )
    if routing["undocumented_upgrades"]:
        out.append(
            "Possible over-routing: upward route exceptions lack concrete "
            "difficulty or critical-consequence evidence."
        )
    if routing["undocumented_baseline_adjustments"]:
        out.append(
            "Possible over-routing: category baselines were changed without "
            "runtime-availability evidence."
        )
    if routing["low_cost_premium_without_evidence"]:
        out.append(
            "Possible over-routing: strong/frontier capacity was used for "
            "extraction or bounded synthesis without an evidence-backed exception."
        )
    if integrity["orphan_outcomes"] or integrity["outcomes_before_decisions"]:
        out.append("Telemetry ordering error: an outcome lacks a prior decision.")
    if integrity["duplicate_decisions"] or integrity["duplicate_outcomes"]:
        out.append("Telemetry integrity error: duplicate attempt records exist.")
    if integrity["pending_decisions"]:
        out.append(
            f"{integrity['pending_decisions']} routing decision(s) have no recorded outcome."
        )

    if fp is not None and fp < 65:
        out.append("Low first-pass acceptance: inspect failed criteria, input quality and comparable operations before diagnosing under-routing.")
    if er is not None and er > 25:
        out.append("Possible under-routing: more than 25% of attempted lots escalated; inspect diagnoses before adjusting routes.")
    if dc is not None and dc < 90 and r["delegation"]["unexplained_nondelegated_cycles"]:
        out.append("Possible orchestration collapse: delegation continuity is below 90%.")
    if r["delegation"]["orchestrator_material_events"] > 0:
        out.append("Check the authorization, duplicate control and receipt for direct material actions.")
    if r["direct_actions"].get("ambiguous") or r["direct_actions"].get("reconciled_uncertain"):
        out.append("Ambiguous direct action: reconcile the external state read-only before any new attempt.")

    for cap, stats in r["first_pass"]["by_capability"].items():
        if stats["total"] >= 3 and stats["rate_pct"] is not None and stats["rate_pct"] < 60:
            out.append(
                f"Review inputs, instructions and route for capability '{cap}': "
                f"first-pass success {stats['rate_pct']}% across {stats['total']} lots."
            )

    if not out:
        out.append("No obvious routing anomaly detected from the recorded telemetry.")
    return out


def print_report(r: dict[str, Any]) -> None:
    def rate(value):
        return "unavailable" if value is None else f"{value}%"

    print("ROUTING AUDIT")
    print("=" * 60)
    print(
        f"Child turns: {r['events']}  | Telemetry records: "
        f"{r['telemetry_records']}  | Completed lots: {r['completed_lots']}"
    )
    print()

    def section(title: str, data: dict[str, Any]):
        print(title)
        print("-" * len(title))
        for k, v in sorted(data.items(), key=lambda kv: (-kv[1], kv[0]) if isinstance(kv[1], int) else kv[0]):
            print(f"{k:24} {v}")
        print()

    section("By model", r["by_model"])
    section("By capability", r["by_capability"])
    section("By effort", r["by_effort"])
    section("By role", r["by_role"])
    section("By operation", r["by_operation"])

    routing = r["routing_decisions"]
    integrity = routing["integrity"]
    print("Pre-launch routing decisions")
    print("-" * 28)
    print(f"Coverage: {routing['coverage_pct']}%")
    print(f"Runtime baseline adjustments: {routing['baseline_adjustments']}")
    print(
        "Undocumented baseline adjustments: "
        f"{routing['undocumented_baseline_adjustments']}"
    )
    print(f"Upward exceptions: {routing['upward_exceptions']}")
    print(f"Undocumented upgrades: {routing['undocumented_upgrades']}")
    print(
        "Low-cost operations on premium capacity without evidence: "
        f"{routing['low_cost_premium_without_evidence']}"
    )
    print(f"Pending decisions: {integrity['pending_decisions']}")
    print()

    fp = r["first_pass"]
    print("Routing quality")
    print("-" * 15)
    if not r["data_quality"]["rates_reliable"]:
        print("Counts below describe recorded lot IDs only; mission lineage/rates are not verified.")
    print(f"First-pass success: {fp['passed']}/{fp['total']} ({rate(fp['rate_pct'])})")
    for dimension, stats in fp["by_dimension"].items():
        print(f"First-pass {dimension}: {stats['passed']}/{stats['total']} ({rate(stats['rate_pct'])})")
    print(f"Retry rate: {rate(r['retry']['rate_pct'])}")
    print(f"Escalation rate: {rate(r['escalation']['rate_pct'])}")
    print(f"Premium capability share: {r['premium_capability_share_pct']}%")
    print()

    if r["escalation"]["matrix"]:
        section("Escalation matrix", r["escalation"]["matrix"])

    d = r["delegation"]
    print("Delegation")
    print("-" * 10)
    print(
        f"Continuity: {d['cycles_with_delegated_material']}/"
        f"{d['cycles_with_material']} cycles ({rate(d['continuity_pct'])})"
    )
    print(f"Orchestrator material events: {d['orchestrator_material_events']}")
    print()

    reviews = r["artifact_reviews"]
    print("Reviewed artifacts")
    print("-" * 18)
    print(f"Known verdicts: {reviews['known_verdicts']}/{reviews['verifier_turns']}; unknown: {reviews['unknown_verdicts']}")
    for verdict, count in reviews["by_verdict"].items():
        print(f"{verdict}: {count}")
    print()
    if sum(r["direct_actions"].values()):
        section("Direct actions", r["direct_actions"])

    pu = r["platform_usage"]
    print("Platform usage")
    print("-" * 14)
    if pu["available"]:
        for k, v in pu.items():
            if k != "available" and v is not None:
                print(f"{k:24} {v}")
    else:
        print("Exact token/credit consumption was not exposed in recorded events.")
    print()

    print("Diagnostics")
    print("-" * 11)
    for item in r["diagnostics"]:
        print(f"- {item}")


def cmd_init(args):
    path = Path(args.file).expanduser() if args.file else default_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    print(path)


def cmd_decide(args):
    path = Path(args.file).expanduser()
    records = load_events(path)
    attempt_id = args.attempt_id or uuid.uuid4().hex[:12]
    if any(e.get("attempt_id") == attempt_id for e in records):
        raise SystemExit(f"Attempt id already exists: {attempt_id}")

    criteria = [criterion.strip() for criterion in args.criterion if criterion.strip()]
    if not 1 <= len(criteria) <= 4:
        raise SystemExit("A routing decision requires 1 to 4 non-empty criteria.")
    routing_reason = args.routing_reason.strip()
    difficulty_evidence = (args.difficulty_evidence or "").strip() or None
    consequence_evidence = (args.consequence_evidence or "").strip() or None
    baseline_evidence = (args.baseline_evidence or "").strip() or None
    if not routing_reason:
        raise SystemExit("A routing decision requires a non-empty level justification.")

    canonical_capability, canonical_effort = INITIAL_ROUTES[args.operation]
    if (
        args.baseline_capability != canonical_capability
        or args.baseline_effort != canonical_effort
    ) and not baseline_evidence:
        raise SystemExit(
            "A resolved baseline that differs from the category route requires "
            "--baseline-evidence describing runtime availability."
        )

    upward = is_higher(
        args.capability, args.baseline_capability, CAPABILITY_RANK
    ) or is_higher(args.effort, args.baseline_effort, EFFORT_RANK)

    if args.route_basis == "difficulty" and not difficulty_evidence:
        raise SystemExit("A difficulty exception requires --difficulty-evidence.")
    if args.route_basis == "consequence":
        if args.consequence != "critical" or not consequence_evidence:
            raise SystemExit(
                "A consequence route requires --consequence critical and "
                "--consequence-evidence."
            )
    if args.consequence == "critical" and args.route_basis != "consequence":
        raise SystemExit("Critical consequence must use --route-basis consequence.")
    if args.operation == "complex_diagnosis" and args.route_basis != "difficulty":
        raise SystemExit("complex_diagnosis requires an evidence-backed difficulty route.")
    if args.operation == "critical_action" and args.route_basis != "consequence":
        raise SystemExit("critical_action requires an evidence-backed consequence route.")
    if upward and args.route_basis == "initial":
        raise SystemExit(
            "A route above the resolved baseline requires difficulty or "
            "critical-consequence evidence."
        )
    if upward and args.escalation_reason == "input_failure" and not args.previous_attempt:
        raise SystemExit("An input failure must be corrected, not routed upward.")

    if args.material not in {"yes", "no"} or args.cycle is None or args.cycle < 1:
        raise SystemExit("New decisions require --material yes|no and a positive --cycle.")
    if not args.verification_plan:
        raise SystemExit("New decisions require --verification-plan.")
    if args.operation == "analytical_review" and args.verification_plan == "deterministic":
        raise SystemExit("Analytical review requires semantic verification in its plan.")
    if any((args.initial_model, args.initial_effort, args.escalation_from, args.escalation_to)):
        raise SystemExit("Initial route and escalation endpoints are derived from --previous-attempt; omit manual values.")
    family = EXECUTION_ROLES if args.role in EXECUTION_ROLES else {args.role}
    predecessors = [e for e in records if e.get("phase") == "decision"
                    and e.get("lot") == args.lot and e.get("role") in family]
    previous = predecessors[-1] if predecessors else None
    if previous:
        if args.previous_attempt != previous["attempt_id"]:
            raise SystemExit("Reuse the lot and link its latest attempt with --previous-attempt.")
        outcomes = [e for e in records if e.get("phase") == "outcome"
                    and e.get("attempt_id") == args.previous_attempt]
        if len(outcomes) != 1:
            raise SystemExit("The previous attempt needs one outcome before rework.")
        if not args.escalation_reason:
            raise SystemExit("A retry requires --escalation-reason as its diagnosis.")
        model_changed = args.model != previous.get("model")
        effort_changed = args.effort != previous.get("effort")
        cap_changed = args.capability != previous.get("capability")
        if args.escalation_reason in {"input_failure", "instruction_miss", "context_failure", "tool_failure"} and (model_changed or effort_changed or cap_changed):
            raise SystemExit("This diagnosis requires the same model, capability and effort as the previous attempt.")
        if args.escalation_reason == "effort_failure" and (
            model_changed or cap_changed or not is_higher(args.effort, previous.get("effort"), EFFORT_RANK)
        ):
            raise SystemExit("effort_failure requires the same model and capability with higher effort.")
        if args.escalation_reason == "capability_failure" and (
            not model_changed or not is_higher(args.capability, previous.get("capability"), CAPABILITY_RANK)
        ):
            raise SystemExit("capability_failure requires a higher capability model.")
    elif args.previous_attempt or args.role in {"rework", "replacement"} or args.escalation_reason:
        raise SystemExit("A retry must link a prior attempt of the same lot and role family.")

    event = {
        "schema_version": 3,
        "verification_plan": args.verification_plan,
        "timestamp": now(),
        "phase": "decision",
        "attempt_id": attempt_id,
        "cycle": args.cycle,
        "epoch": args.epoch,
        "lot": args.lot,
        "role": args.role,
        "operation": args.operation,
        "success_criteria": criteria,
        "consequence": args.consequence,
        "material": args.material,
        "model": args.model,
        "capability": args.capability,
        "effort": args.effort,
        "baseline_capability": args.baseline_capability,
        "baseline_effort": args.baseline_effort,
        "baseline_evidence": baseline_evidence,
        "route_basis": args.route_basis,
        "routing_reason": routing_reason,
        "difficulty_evidence": difficulty_evidence,
        "consequence_evidence": consequence_evidence,
        "initial_model": args.initial_model,
        "initial_effort": args.initial_effort,
        "escalation_from": args.escalation_from,
        "escalation_to": args.escalation_to,
        "escalation_reason": args.escalation_reason,
        "previous_attempt": args.previous_attempt,
        "retry": previous.get("retry", 0) + 1 if previous else 0,
    }
    if previous:
        event["initial_model"] = previous.get("initial_model", previous["model"])
        event["initial_effort"] = previous.get("initial_effort", previous["effort"])
        if is_higher(args.capability, previous.get("capability"), CAPABILITY_RANK) or is_higher(args.effort, previous.get("effort"), EFFORT_RANK):
            event["escalation_from"] = f"{previous['model']}/{previous['effort']}"
            event["escalation_to"] = f"{args.model}/{args.effort}"
    event = {k: v for k, v in event.items() if v is not None}
    append_event(path, event)
    print(attempt_id)


def cmd_record(args):
    path = Path(args.file).expanduser()
    if args.attempt_id:
        records = load_events(path)
        decisions = [
            e
            for e in records
            if e.get("phase") == "decision" and e.get("attempt_id") == args.attempt_id
        ]
        if len(decisions) != 1:
            raise SystemExit(
                f"Expected one prior decision for attempt {args.attempt_id}; "
                f"found {len(decisions)}."
            )
        if any(
            e.get("phase") == "outcome" and e.get("attempt_id") == args.attempt_id
            for e in records
        ):
            raise SystemExit(f"Outcome already recorded for attempt {args.attempt_id}.")

        decision = decisions[0]
        if decision.get("action_id"):
            raise SystemExit("Use direct-finish for an orchestrator direct action.")
        if decision.get("schema_version") in {2, 3}:
            if args.retry is not None and args.retry != decision["retry"]:
                raise SystemExit("Retry is derived from the decision; do not override it.")
            if any((args.escalation_from, args.escalation_to, args.escalation_reason)):
                raise SystemExit("Record retry/escalation metadata on the pre-launch decision only.")
            required = {"deterministic": (args.structural_result,),
                        "semantic": (args.semantic_result,),
                        "both": (args.structural_result, args.semantic_result)}
            plan = decision["verification_plan"]
            if args.result == "PASS" and args.verification not in {plan, "both"}:
                raise SystemExit("PASS cannot omit a planned verification dimension.")
            if args.result == "PASS" and (
                args.verification not in required or
                any(v != "PASS" for v in required[args.verification]) or
                "FAIL" in (args.structural_result, args.semantic_result) or
                "BLOCKED" in (args.structural_result, args.semantic_result)
            ):
                raise SystemExit("PASS requires passing results for every declared verification dimension.")
            if args.result in {"PASS", "FAIL", "BLOCKED"} and not (args.evidence or "").strip():
                raise SystemExit("A verified outcome requires --evidence pointing to criterion-level checks.")
            if args.reviewed_result:
                if decision.get("schema_version") != 3 or decision.get("role") != "verifier":
                    raise SystemExit("--reviewed-result requires a schema 3 verifier mission.")
                if args.result != "PASS":
                    raise SystemExit("An artifact verdict requires a successful review mission.")
        elif args.reviewed_result:
            raise SystemExit("--reviewed-result requires a schema 3 verifier mission.")

        event = {
            "timestamp": now(),
            "phase": "outcome",
            "attempt_id": args.attempt_id,
            "result": args.result,
            "verification": args.verification,
            "retry": decision.get("retry", args.retry),
            "structural_result": args.structural_result,
            "semantic_result": args.semantic_result,
            "reviewed_result": args.reviewed_result,
            "evidence": args.evidence,
            "escalation_from": args.escalation_from,
            "escalation_to": args.escalation_to,
            "escalation_reason": args.escalation_reason,
            "input_tokens": args.input_tokens,
            "cached_input_tokens": args.cached_input_tokens,
            "output_tokens": args.output_tokens,
            "total_tokens": args.total_tokens,
            "credits": args.credits,
        }
        event = {k: v for k, v in event.items() if v is not None}
        append_event(path, event)
        return

    if not args.role:
        raise SystemExit("Legacy standalone record requires --role.")
    if args.reviewed_result:
        raise SystemExit("--reviewed-result requires a paired verifier mission.")

    event = {
        "timestamp": now(),
        "cycle": args.cycle,
        "epoch": args.epoch,
        "lot": args.lot,
        "role": args.role,
        "category": args.category,
        "risk": args.risk,
        "material": args.material,
        "model": args.model,
        "capability": args.capability,
        "effort": args.effort,
        "initial_model": args.initial_model,
        "initial_effort": args.initial_effort,
        "result": args.result,
        "verification": args.verification,
        "retry": args.retry,
        "escalation_from": args.escalation_from,
        "escalation_to": args.escalation_to,
        "escalation_reason": args.escalation_reason,
        "routing_reason": args.routing_reason,
        "input_tokens": args.input_tokens,
        "cached_input_tokens": args.cached_input_tokens,
        "output_tokens": args.output_tokens,
        "total_tokens": args.total_tokens,
        "credits": args.credits,
    }
    event = {k: v for k, v in event.items() if v is not None}
    append_event(path, event)


def cmd_report(args):
    r = aggregate(load_events(Path(args.file).expanduser()))
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print_report(r)


def cmd_direct_start(args):
    """Record a bounded authorization check before an exact direct action.

    This log is audit evidence, not a lock or authorization source. The caller
    must also use a real external duplicate control where the action runs.
    """
    path = Path(args.file).expanduser()
    records = load_events(path)
    if args.cycle < 1:
        raise SystemExit("A direct action requires a positive cycle.")
    if any(e.get("attempt_id") == args.action_id for e in records):
        raise SystemExit("Action id already exists in this log.")
    for name in ("action_id", "target", "artifact_version", "effect",
                 "authorization_evidence", "precondition_evidence",
                 "duplicate_control", "idempotency_key"):
        if not getattr(args, name).strip():
            raise SystemExit(f"A direct action requires --{name.replace('_', '-')}.")
    prior_actions = []
    for event in records:
        if event.get("phase") != "decision" or not event.get("action_id"):
            continue
        same_action = event.get("action_id") == args.action_id
        same_key = event.get("idempotency_key") == args.idempotency_key
        same_effect = (event.get("target"), event.get("artifact_version"),
                       event.get("effect")) == (args.target, args.artifact_version, args.effect)
        if same_action or same_key:
            raise SystemExit("Possible duplicate direct action: action id or idempotency key already exists.")
        if same_effect:
            prior_actions.append(event)
    if prior_actions:
        latest = prior_actions[-1]
        reconciled = [e for e in records if e.get("phase") == "reconciliation"
                      and e.get("action_id") == latest["action_id"]]
        if (args.reconciled_action != latest["action_id"] or len(reconciled) != 1
                or reconciled[0].get("status") != "no_effect"):
            raise SystemExit("Possible duplicate direct action: reconcile external state read-only before any new attempt.")
    append_event(path, {
        "schema_version": 3, "timestamp": now(), "phase": "decision",
        "attempt_id": args.action_id, "action_id": args.action_id,
        "cycle": args.cycle, "role": "orchestrator", "material": "yes",
        "target": args.target, "artifact_version": args.artifact_version,
        "effect": args.effect, "authorization_evidence": args.authorization_evidence,
        "precondition_evidence": args.precondition_evidence,
        "duplicate_control": args.duplicate_control,
        "idempotency_key": args.idempotency_key,
        "reconciled_action": args.reconciled_action,
    })
    print(args.action_id)


def cmd_direct_finish(args):
    path = Path(args.file).expanduser()
    records = load_events(path)
    decisions = [e for e in records if e.get("phase") == "decision"
                 and e.get("action_id") == args.action_id]
    if len(decisions) != 1:
        raise SystemExit("Expected one direct-start record for this action id.")
    if any(e.get("phase") == "outcome" and e.get("attempt_id") == args.action_id
           for e in records):
        raise SystemExit("Direct action already has an outcome; reconcile read-only, do not overwrite it.")
    if not args.result_evidence.strip():
        raise SystemExit("Direct action outcome requires --result-evidence.")
    if args.status == "confirmed" and not (args.receipt or "").strip():
        raise SystemExit("Confirmed direct action requires an external --receipt.")
    append_event(path, {
        "timestamp": now(), "phase": "outcome", "attempt_id": args.action_id,
        "action_status": args.status,
        "result": "PASS" if args.status == "confirmed" else ("FAIL" if args.status == "failed" else "UNKNOWN"),
        "receipt": args.receipt, "result_evidence": args.result_evidence,
    })


def cmd_direct_reconcile(args):
    path = Path(args.file).expanduser()
    records = load_events(path)
    outcomes = [e for e in records if e.get("phase") == "outcome"
                and e.get("attempt_id") == args.action_id]
    if len(outcomes) != 1 or outcomes[0].get("action_status") != "ambiguous":
        raise SystemExit("Read-only reconciliation requires one ambiguous direct action outcome.")
    if any(e.get("phase") == "reconciliation" and e.get("action_id") == args.action_id
           for e in records):
        raise SystemExit("Direct action already reconciled; do not overwrite the result.")
    if not args.read_only_evidence.strip():
        raise SystemExit("Reconciliation requires --read-only-evidence.")
    if args.status == "confirmed" and not (args.receipt or "").strip():
        raise SystemExit("Confirmed reconciliation requires an external --receipt.")
    append_event(path, {
        "timestamp": now(), "phase": "reconciliation", "action_id": args.action_id,
        "status": args.status, "receipt": args.receipt,
        "read_only_evidence": args.read_only_evidence,
    })


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init", help="Create an empty telemetry JSONL file.")
    s.add_argument("--file", help="Optional explicit JSONL path.")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser(
        "decide", help="Record and validate a compact pre-launch routing decision."
    )
    s.add_argument("--file", required=True)
    s.add_argument("--attempt-id", help="Optional stable id; generated when omitted.")
    s.add_argument("--cycle", type=int)
    s.add_argument("--epoch", type=int)
    s.add_argument("--lot", required=True)
    s.add_argument("--role", required=True, choices=ROLES)
    s.add_argument("--operation", required=True, choices=OPERATIONS)
    s.add_argument(
        "--criterion",
        action="append",
        required=True,
        help="Short observable success criterion; repeat 1 to 4 times.",
    )
    s.add_argument("--consequence", default="low", choices=CONSEQUENCES)
    s.add_argument("--material", default="unknown", choices=MATERIAL)
    s.add_argument("--model", required=True)
    s.add_argument("--capability", required=True, choices=CAPABILITIES[:-1])
    s.add_argument("--effort", required=True, choices=EFFORTS)
    s.add_argument(
        "--baseline-capability", required=True, choices=CAPABILITIES[:-1]
    )
    s.add_argument("--baseline-effort", required=True, choices=EFFORTS)
    s.add_argument(
        "--baseline-evidence",
        help="Required when runtime availability changes the category baseline.",
    )
    s.add_argument("--route-basis", default="initial", choices=ROUTE_BASES)
    s.add_argument("--routing-reason", required=True)
    s.add_argument("--difficulty-evidence")
    s.add_argument("--consequence-evidence")
    s.add_argument("--initial-model")
    s.add_argument("--initial-effort")
    s.add_argument("--escalation-from")
    s.add_argument("--escalation-to")
    s.add_argument("--escalation-reason", choices=ESCALATION_REASONS)
    s.add_argument("--previous-attempt", help="Latest prior attempt of the same stable lot and role family.")
    s.add_argument("--verification-plan", choices=("deterministic", "semantic", "both"))
    s.set_defaults(func=cmd_decide)

    s = sub.add_parser("record", help="Append one telemetry event.")
    s.add_argument("--file", required=True)
    s.add_argument(
        "--attempt-id",
        help="Pair this outcome with a decision; omit only for legacy events.",
    )
    s.add_argument("--cycle", type=int)
    s.add_argument("--epoch", type=int)
    s.add_argument("--lot")
    s.add_argument("--role", choices=ROLES + ("orchestrator",))
    s.add_argument("--category")
    s.add_argument("--risk", choices=("standard", "demanding", "critical"))
    s.add_argument("--material", default="unknown", choices=MATERIAL)
    s.add_argument("--model")
    s.add_argument("--capability", default="unknown", choices=CAPABILITIES)
    s.add_argument("--effort")
    s.add_argument("--initial-model")
    s.add_argument("--initial-effort")
    s.add_argument("--result", default="UNKNOWN", choices=RESULTS)
    s.add_argument("--verification",
                   choices=("none", "deterministic", "semantic", "both"))
    s.add_argument("--retry", type=int)
    s.add_argument("--structural-result", choices=("PASS", "FAIL", "BLOCKED"))
    s.add_argument("--semantic-result", choices=("PASS", "FAIL", "BLOCKED"))
    s.add_argument("--reviewed-result", choices=REVIEWED_RESULTS,
                   help="Verdict on the reviewed artifact, only for a successful verifier mission.")
    s.add_argument("--evidence", help="Path/reference to criterion verdicts and reproducible evidence.")
    s.add_argument("--escalation-from")
    s.add_argument("--escalation-to")
    s.add_argument("--escalation-reason")
    s.add_argument("--routing-reason")
    s.add_argument("--input-tokens", type=int)
    s.add_argument("--cached-input-tokens", type=int)
    s.add_argument("--output-tokens", type=int)
    s.add_argument("--total-tokens", type=int)
    s.add_argument("--credits", type=float)
    s.set_defaults(func=cmd_record)

    s = sub.add_parser("report", help="Aggregate telemetry.")
    s.add_argument("--file", required=True)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_report)

    s = sub.add_parser("direct-start", help="Record checks before one authorized exact action; not a lock.")
    s.add_argument("--file", required=True)
    s.add_argument("--action-id", required=True)
    s.add_argument("--cycle", required=True, type=int)
    s.add_argument("--target", required=True)
    s.add_argument("--artifact-version", required=True)
    s.add_argument("--effect", required=True)
    s.add_argument("--authorization-evidence", required=True)
    s.add_argument("--precondition-evidence", required=True)
    s.add_argument("--duplicate-control", required=True)
    s.add_argument("--idempotency-key", required=True)
    s.add_argument("--reconciled-action", help="Prior ambiguous action proven to have no effect.")
    s.set_defaults(func=cmd_direct_start)

    s = sub.add_parser("direct-finish", help="Record the receipt and observed result of a direct action.")
    s.add_argument("--file", required=True)
    s.add_argument("--action-id", required=True)
    s.add_argument("--status", required=True, choices=("confirmed", "failed", "ambiguous"))
    s.add_argument("--receipt")
    s.add_argument("--result-evidence", required=True)
    s.set_defaults(func=cmd_direct_finish)

    s = sub.add_parser("direct-reconcile", help="Record one read-only check after an ambiguous action.")
    s.add_argument("--file", required=True)
    s.add_argument("--action-id", required=True)
    s.add_argument("--status", required=True, choices=("confirmed", "no_effect", "uncertain"))
    s.add_argument("--receipt")
    s.add_argument("--read-only-evidence", required=True)
    s.set_defaults(func=cmd_direct_reconcile)

    return p


def main():
    args = parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
