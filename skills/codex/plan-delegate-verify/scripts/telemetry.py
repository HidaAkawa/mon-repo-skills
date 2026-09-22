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
RESULTS = ("PASS", "FAIL", "BLOCKED", "CANCELLED", "UNKNOWN")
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

    lot_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cycles_with_material = set()
    cycles_with_delegated_material = set()
    orchestrator_material = 0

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

        if e.get("lot"):
            lot_events[str(e["lot"])].append(e)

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
            if e.get("role") in {"executor", "rework", "replacement"}:
                cycles_with_delegated_material.add(str(cycle))

        if e.get("role") == "orchestrator" and material == "yes":
            orchestrator_material += 1

    completed_lots = 0
    first_pass_pass = 0
    retried_lots = 0
    escalated_lots = 0
    first_pass_by_model = defaultdict(lambda: [0, 0])
    first_pass_by_cap = defaultdict(lambda: [0, 0])
    attempted_lots = 0
    first_pass_dimensions = {key: [0, 0] for key in ("structural", "semantic")}
    returned_ids = {e.get("attempt_id") for e in turns}
    pending_lots = {e.get("lot") for e in events
                    if e.get("phase") == "decision"
                    and e.get("role") in {"executor", "rework", "replacement"}
                    and e.get("attempt_id") not in returned_ids}

    for lot, es in lot_events.items():
        execs = [e for e in es if e.get("role") in {"executor", "rework", "replacement"}]
        if not execs:
            continue
        attempted_lots += 1
        final_results = [e.get("result") for e in execs]
        if final_results[-1] == "PASS" and lot not in pending_lots:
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
    lineage_known = all(e.get("schema_version") == 2 for e in child_turns)
    material_unknown = sum(e.get("material") not in {"yes", "no"}
                           or e.get("cycle") is None for e in turns)
    integrity_ok = not any(integrity[k] for k in (
        "orphan_outcomes", "duplicate_decisions", "duplicate_outcomes",
        "outcomes_before_decisions", "pending_decisions"))
    rates_reliable = lineage_known and integrity_ok
    report = {
        "events": len(child_turns),
        "telemetry_records": len(events),
        "completed_lots": completed_lots,
        "attempted_lots": attempted_lots,
        "data_quality": {
            "lineage_known": lineage_known,
            "material_unknown_turns": material_unknown,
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
            "coverage_pct": pct(integrity["matched_outcomes"], len(child_turns)),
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
            "continuity_pct": pct(
                len(cycles_with_delegated_material), len(cycles_with_material)
            ) if not material_unknown and integrity_ok else None,
            "orchestrator_material_events": orchestrator_material,
        },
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
    if dc is not None and dc < 90:
        out.append("Possible orchestration collapse: delegation continuity is below 90%.")
    if r["delegation"]["orchestrator_material_events"] > 0:
        out.append("Review orchestrator material-execution events; material work should normally remain delegated.")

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
    execution_roles = {"executor", "rework", "replacement"}
    family = execution_roles if args.role in execution_roles else {args.role}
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
        "schema_version": 2,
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
        if decision.get("schema_version") == 2:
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

        event = {
            "timestamp": now(),
            "phase": "outcome",
            "attempt_id": args.attempt_id,
            "result": args.result,
            "verification": args.verification,
            "retry": decision.get("retry", args.retry),
            "structural_result": args.structural_result,
            "semantic_result": args.semantic_result,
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

    return p


def main():
    args = parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
