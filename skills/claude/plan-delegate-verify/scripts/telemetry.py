#!/usr/bin/env python3
"""Lightweight append-only routing telemetry for plan-delegate-verify (Claude Code, v5).

Stores JSONL in the session scratchpad (or the system temp directory) and
produces compact aggregate reports. Standard-library only.

Claude Code specifics: two routing axes (model tier and the per-call
reasoning ``effort`` of the Agent tool), no platform token/credit usage
visible to the orchestrator (the user reads it with ``/usage``), and an
explicit rework mode that distinguishes SendMessage follow-ups from fresh
spawns.

v5 additions, all optional and backward compatible with v3/v4 files:
- ``effort``: the effort passed to the Agent tool (or the model's default).
  The report breaks turns down by effort and by route (``model@effort``).
- top-tier turns are ``fable`` turns at any effort and ``opus`` turns at
  effort high, xhigh or max; an ``opus`` turn without recorded effort
  (v3/v4 files) still counts as top-tier, as before.
- ``effort_up`` rework mode, ``depth_failure`` escalation reason, and the
  ``small`` authorized execution reason (work under the delegation floor).

v4 additions, all optional and backward compatible with v3 files:
- ``exec_class`` / ``exec_reason``: an orchestrator material execution is either
  ``authorized`` (declared in the plan: single browser, user authorization gate,
  non-delegable tool, trivial glue) or ``fallback`` (undeclared absorption of
  delegable work). Only ``fallback`` counts toward orchestration collapse.
  Legacy events without ``exec_class`` are ``unclassified`` and treated as
  fallback, with a dedicated diagnostic asking to classify them.
- ``block_kind``: why a BLOCKED result happened (``permission`` marks the lot
  status BLOCKED-PERMISSION).
- ``exclusive`` / ``writes``: the shared resource a lot holds exclusively, and
  the resources an event writes to. The report flags writes on a resource
  while another lot holds it.
- ``phase``: ``open`` at spawn, ``close`` at result. A close merges into its
  open so one turn is counted once. Legacy files (no phase) get a heuristic:
  a result ``UNKNOWN`` event followed by a same-key event is one turn.
- top-tier cap per cycle = max(2, C + 1) where C is the number of distinct
  critical lots executed by child agents in that cycle.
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

ROLES = ("discovery", "planner", "executor", "verifier", "rework", "replacement", "orchestrator")
EXEC_ROLES = {"executor", "rework", "replacement"}
RESULTS = ("PASS", "FAIL", "BLOCKED", "CANCELLED", "UNKNOWN")
CAPABILITIES = ("efficient", "balanced", "strong", "frontier", "unknown")
MODEL_TIER = {"haiku": "efficient", "sonnet": "balanced", "opus": "strong", "fable": "frontier"}
EFFORTS = ("low", "medium", "high", "xhigh", "max")
HIGH_EFFORTS = {"high", "xhigh", "max"}
MATERIAL = ("yes", "no", "unknown")
REWORK_MODES = ("sendmessage", "fresh_same_tier", "effort_up", "tier_up", "spec_fix", "reword")
ESCALATION_REASONS = (
    "instruction_miss", "context_failure", "depth_failure", "capability_failure",
    "specification_failure", "permission_block", "other",
)
EXEC_CLASSES = ("authorized", "fallback")
AUTHORIZED_REASONS = ("single-browser", "user-gate", "non-delegable-tool", "trivial-glue", "small")
EXEC_REASONS = AUTHORIZED_REASONS + ("fallback",)
BLOCK_KINDS = ("permission", "dependency", "user-decision", "external", "other")
PHASES = ("open", "close")
ENGINES = ("agent", "workflow")
RISKS = ("standard", "demanding", "critical")
BASE_TOP_TIER_CAP = 2


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_path(base_dir: str | None) -> Path:
    base = Path(base_dir).expanduser() if base_dir else Path(tempfile.gettempdir())
    base = base / "plan-delegate-verify"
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


def pct(n: int | float, d: int | float) -> float | None:
    return None if not d else round(100.0 * n / d, 1)


def tier_of(model: str | None, explicit: str | None) -> str:
    if explicit and explicit != "unknown":
        return explicit
    return MODEL_TIER.get((model or "").lower(), "unknown")


def is_top_tier(capability: str, effort: str | None) -> bool:
    """fable at any effort; opus at high/xhigh/max, or with no recorded effort (legacy)."""
    if capability == "frontier":
        return True
    if capability == "strong":
        return effort is None or effort in HIGH_EFFORTS
    return False


def route_of(model: str | None, effort: str | None) -> str:
    m = model or "unknown"
    return f"{m}@{effort}" if effort else m


def top_tier_cap(critical_lots: int) -> int:
    """Critical-cycle cap on top-tier child turns: max(2, C + 1)."""
    return max(BASE_TOP_TIER_CAP, critical_lots + 1)


def cycle_top_tier_cap(cycle_risk: str | None, critical_lots: int) -> int:
    """Cap by cycle class: standard 0, demanding 1, critical max(2, C + 1).

    A cycle with no recorded risk (legacy files) keeps the v4 cap max(2, C + 1).
    """
    if cycle_risk == "standard":
        return 0
    if cycle_risk == "demanding":
        return 1
    return top_tier_cap(critical_lots)


def _turn_key(e: dict[str, Any]) -> tuple:
    return (
        str(e.get("cycle")), str(e.get("lot")), e.get("role"),
        e.get("model"), e.get("rework_mode"),
    )


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v]


def coalesce_turns(events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Merge open/close pairs into single turns, in file order.

    Explicit: ``phase: open`` then ``phase: close`` with the same key.
    Legacy heuristic: an event without phase whose result is UNKNOWN is a
    pending open; the next same-key event without phase closes it.
    Returns (turns, number_of_merged_close_events).
    """
    turns: list[dict[str, Any]] = []
    pending: dict[tuple, dict[str, Any]] = {}
    merged = 0
    for raw in events:
        e = dict(raw)
        key = _turn_key(e)
        phase = e.get("phase")
        if phase == "open":
            e["opened_at"] = e.get("timestamp")
            turns.append(e)
            pending[key] = e
            continue
        if phase == "close":
            target = pending.pop(key, None)
            if target is None:
                turns.append(e)
                continue
            _merge_close(target, e)
            merged += 1
            continue
        # legacy heuristic
        target = pending.get(key)
        if target is not None and target.get("phase") is None:
            pending.pop(key)
            _merge_close(target, e)
            target["merged_by_heuristic"] = True
            merged += 1
            continue
        turns.append(e)
        if e.get("result", "UNKNOWN") == "UNKNOWN":
            e["opened_at"] = e.get("timestamp")
            pending[key] = e
    return turns, merged


def _merge_close(target: dict[str, Any], close: dict[str, Any]) -> None:
    for k, v in close.items():
        if k in ("phase", "timestamp"):
            continue
        if k == "material" and v == "unknown":
            continue
        if v is not None:
            target[k] = v
    target["closed_at"] = close.get("timestamp")
    target["phase"] = "closed"


def _span(t: dict[str, Any]) -> tuple[str, str | None]:
    """Time span of a turn: [open, close]; a turn still open runs to None (now)."""
    if t.get("opened_at"):
        return t["opened_at"], t.get("closed_at")
    at = t.get("timestamp") or ""
    return at, at


def exclusivity_breaches(turns: list[dict[str, Any]]) -> list[str]:
    """Detect writes on a resource while another lot holds it exclusively.

    A hold recorded with an open event lasts from its open to its close (or to
    now while still open). A write counts over the whole span of its turn, so
    a write declared at close is not dated back to the turn's open. A legacy
    hold recorded as a single event has no span: it is flagged only against a
    write in the same cycle.
    """
    out = []
    for h in turns:
        for r in _as_list(h.get("exclusive")):
            h_lot, h_cycle = str(h.get("lot")), str(h.get("cycle"))
            timed = bool(h.get("opened_at"))
            h_start, h_end = _span(h)
            for t in turns:
                if str(t.get("lot")) == h_lot:
                    continue
                if r not in set(_as_list(t.get("writes"))) | set(_as_list(t.get("exclusive"))):
                    continue
                if timed:
                    w_start, w_end = _span(t)
                    overlap = (h_end is None or w_start <= h_end) and (w_end is None or w_end >= h_start)
                else:
                    overlap = str(t.get("cycle")) == h_cycle
                if overlap:
                    out.append(f"'{t.get('lot')}' ({t.get('role')}) wrote '{r}' while '{h_lot}' held it")
    return sorted(set(out))


def _status(e: dict[str, Any]) -> str:
    result = e.get("result") or "UNKNOWN"
    if result == "PASS":
        return "DONE"
    if result == "BLOCKED":
        return "BLOCKED-PERMISSION" if e.get("block_kind") == "permission" else "BLOCKED"
    return result


def cycle_turn_budget(cycle_risk: str | None, n: int) -> int | None:
    """Child-turn budget of an execution cycle; None when its class is unknown."""
    if cycle_risk == "standard":
        return n + 1
    if cycle_risk == "demanding":
        return n + min(2, n) + 1
    if cycle_risk == "critical":
        return n + min(2, n) + 2
    return None


def _counts_for_lot(e: dict[str, Any]) -> bool:
    """Turns that decide a lot's status: material execution, delegated or not."""
    if e.get("role") in EXEC_ROLES:
        return e.get("material") != "no"
    return e.get("role") == "orchestrator" and e.get("material") == "yes"


def aggregate(events: list[dict[str, Any]]) -> dict[str, Any]:
    turns, merged = coalesce_turns(events)

    by_model = Counter()
    by_effort = Counter()
    by_route = Counter()
    top_tier = 0
    by_capability = Counter()
    by_role = Counter()
    by_subagent = Counter()
    by_result = Counter()
    by_rework_mode = Counter()
    escalation_matrix = Counter()
    escalation_reasons = Counter()
    top_tier_by_cycle = Counter()
    turns_by_cycle = Counter()
    critical_lots_by_cycle: dict[str, set] = defaultdict(set)
    exec_lots_by_cycle: dict[str, set] = defaultdict(set)
    effort_cycles_without_risk: set = set()
    risk_by_cycle: dict[str, str] = {}
    block_kinds = Counter()
    permission_blocked_lots: list[str] = []
    exec_by_class = Counter()
    exec_by_reason = Counter()
    exclusive_resources: dict[str, set] = defaultdict(set)

    lot_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cycles_with_material = set()
    cycles_with_delegated_material = set()
    cycles_with_fallback = set()
    cycles_authorized_only = set()
    orchestrator_material = 0
    fallback_events = 0
    unclassified_events = 0
    child_turns = 0

    for e in turns:
        role = e.get("role") or "unknown"
        cap = tier_of(e.get("model"), e.get("capability"))
        result = e.get("result") or "UNKNOWN"
        by_role[role] += 1
        by_result[result] += 1
        cycle = e.get("cycle")
        cyc = str(cycle) if cycle is not None else None
        risk = e.get("risk")
        if cyc is not None and risk in RISKS and e.get("material") == "yes":
            if cyc not in risk_by_cycle or RISKS.index(risk) > RISKS.index(risk_by_cycle[cyc]):
                risk_by_cycle[cyc] = risk

        if role != "orchestrator":
            child_turns += 1
            by_model[e.get("model") or "unknown"] += 1
            by_effort[e.get("effort") or "unspecified"] += 1
            by_route[route_of(e.get("model"), e.get("effort"))] += 1
            by_capability[cap] += 1
            by_subagent[e.get("subagent_type") or "unknown"] += 1
            top = is_top_tier(cap, e.get("effort"))
            if top:
                top_tier += 1
            if cyc is not None:
                turns_by_cycle[cyc] += 1
                if top:
                    top_tier_by_cycle[cyc] += 1
                if role in EXEC_ROLES and e.get("risk") == "critical" and e.get("lot"):
                    critical_lots_by_cycle[cyc].add(str(e["lot"]))
                if role in EXEC_ROLES and e.get("material") != "no" and e.get("lot"):
                    exec_lots_by_cycle[cyc].add(str(e["lot"]))
                if e.get("effort") and role != "discovery":
                    effort_cycles_without_risk.add(cyc)

        if e.get("lot"):
            lot_events[str(e["lot"])].append(e)

        if e.get("rework_mode"):
            by_rework_mode[e["rework_mode"]] += 1
        if e.get("escalation_reason"):
            escalation_reasons[e["escalation_reason"]] += 1
        src, dst = e.get("escalation_from"), e.get("escalation_to")
        if src and dst:
            escalation_matrix[f"{src} -> {dst}"] += 1

        if result == "BLOCKED":
            kind = e.get("block_kind") or "unspecified"
            block_kinds[kind] += 1
            if kind == "permission" and e.get("lot"):
                permission_blocked_lots.append(str(e["lot"]))  # history, resolved or not

        for r in _as_list(e.get("exclusive")):
            exclusive_resources[r].add(str(e.get("lot")))

        material = e.get("material", "unknown")
        if material == "yes" and cyc is not None:
            cycles_with_material.add(cyc)
            if role in EXEC_ROLES:
                cycles_with_delegated_material.add(cyc)
        if role == "orchestrator" and material == "yes":
            orchestrator_material += 1
            klass = e.get("exec_class") or "unclassified"
            exec_by_class[klass] += 1
            exec_by_reason[e.get("exec_reason") or "unspecified"] += 1
            if klass == "fallback":
                fallback_events += 1
            elif klass == "unclassified":
                unclassified_events += 1
            if klass != "authorized" and cyc is not None:
                cycles_with_fallback.add(cyc)

    # A cycle whose only material work is authorized orchestrator execution
    # does not require delegation and leaves the continuity denominator.
    for cyc in cycles_with_material:
        if cyc not in cycles_with_delegated_material and cyc not in cycles_with_fallback:
            cycles_authorized_only.add(cyc)
    continuity_den = cycles_with_material - cycles_authorized_only
    continuity_num = cycles_with_delegated_material & continuity_den

    completed_lots = 0
    orchestrator_lots = 0
    completed_orchestrator_lots = 0
    lots_with_exec = 0
    first_pass_pass = 0
    first_pass_total = 0
    retried_lots = 0
    escalated_lots = 0
    over_reworked_lots = []
    replacement_without_sendmessage = []
    first_pass_by_model = defaultdict(lambda: [0, 0])
    first_pass_by_route = defaultdict(lambda: [0, 0])
    lot_status: dict[str, str] = {}

    for lot, es in lot_events.items():
        deciding = [e for e in es if _counts_for_lot(e)]
        if not deciding:
            continue
        # The last material turn decides, delegated or executed by the
        # orchestrator: a lot reopened after its evidence was invalidated is
        # not DONE because an earlier turn passed.
        status = _status(deciding[-1])
        lot_status[lot] = status
        execs = [e for e in deciding if e.get("role") in EXEC_ROLES]
        if not execs:
            orchestrator_lots += 1
            if status == "DONE":
                completed_orchestrator_lots += 1
            continue
        lots_with_exec += 1
        if status == "DONE":
            completed_lots += 1

        first = execs[0]
        if first.get("result", "UNKNOWN") != "UNKNOWN":  # a pending first turn has no verdict yet
            fm = first.get("model") or "unknown"
            fr = route_of(first.get("model"), first.get("effort"))
            first_pass_total += 1
            first_pass_by_model[fm][1] += 1
            first_pass_by_route[fr][1] += 1
            if first.get("result") == "PASS":
                first_pass_pass += 1
                first_pass_by_model[fm][0] += 1
                first_pass_by_route[fr][0] += 1

        reworks = execs[1:]
        if reworks:
            retried_lots += 1
        # At most two reworks per diagnosed failure mode, not per lot.
        per_mode = Counter(e.get("escalation_reason") or "unspecified" for e in reworks)
        for mode, n in sorted(per_mode.items()):
            if n > 2:
                over_reworked_lots.append(f"{lot} ({mode})")
        if any(e.get("escalation_from") and e.get("escalation_to") for e in reworks):
            escalated_lots += 1
        modes = [e.get("rework_mode") for e in reworks]
        # No agent to resume after a refused spawn or inside a Workflow wave.
        resumable = first.get("engine") != "workflow" and "reword" not in modes
        if resumable and any(e.get("role") == "replacement" for e in reworks) and "sendmessage" not in modes:
            replacement_without_sendmessage.append(lot)

    def success_map(d):
        return {
            k: {"passed": v[0], "total": v[1], "rate_pct": pct(v[0], v[1])}
            for k, v in sorted(d.items())
        }

    cycles_sorted = sorted(set(turns_by_cycle) | cycles_with_material, key=lambda x: (len(x), x))
    final_permission_blocked = sorted(l for l, st in lot_status.items() if st == "BLOCKED-PERMISSION")

    report = {
        "events": len(events),
        "merged_close_events": merged,
        "heuristic_merges": sum(1 for x in turns if x.get("merged_by_heuristic")),
        "child_turns": child_turns,
        "lots": lots_with_exec,
        "completed_lots": completed_lots,
        "orchestrator_lots": orchestrator_lots,
        "material_lots": lots_with_exec + orchestrator_lots,
        "completed_material_lots": completed_lots + completed_orchestrator_lots,
        "lot_status": lot_status,
        "by_model": dict(by_model),
        "by_effort": dict(by_effort),
        "by_route": dict(by_route),
        "by_capability": dict(by_capability),
        "by_role": dict(by_role),
        "by_subagent_type": dict(by_subagent),
        "by_result": dict(by_result),
        "by_cycle": {
            c: {
                "child_turns": turns_by_cycle[c],
                "top_tier_turns": top_tier_by_cycle[c],
                "cycle_risk": risk_by_cycle.get(c),
                "execution_lots": len(exec_lots_by_cycle[c]),
                "turn_budget": cycle_turn_budget(risk_by_cycle.get(c), len(exec_lots_by_cycle[c])),
                "critical_lots": len(critical_lots_by_cycle[c]),
                "top_tier_cap": cycle_top_tier_cap(risk_by_cycle.get(c), len(critical_lots_by_cycle[c])),
                "risk_missing_with_effort": c in effort_cycles_without_risk and c not in risk_by_cycle,
            }
            for c in cycles_sorted
        },
        "first_pass": {
            "passed": first_pass_pass,
            "total": first_pass_total,
            "rate_pct": pct(first_pass_pass, first_pass_total),
            "by_model": success_map(first_pass_by_model),
            "by_route": success_map(first_pass_by_route),
        },
        "retry": {
            "lots": retried_lots,
            "rate_pct": pct(retried_lots, lots_with_exec),
            "by_mode": dict(by_rework_mode),
            "over_reworked_lots": over_reworked_lots,
            "replacement_without_sendmessage": replacement_without_sendmessage,
        },
        "escalation": {
            "lots": escalated_lots,
            "rate_pct": pct(escalated_lots, lots_with_exec),
            "matrix": dict(escalation_matrix),
            "reasons": dict(escalation_reasons),
        },
        "delegation": {
            "cycles_with_material": len(cycles_with_material),
            "cycles_with_delegated_material": len(cycles_with_delegated_material),
            "cycles_authorized_only": sorted(cycles_authorized_only, key=lambda x: (len(x), x)),
            "continuity_pct": pct(len(continuity_num), len(continuity_den)),
            "continuity_basis": f"{len(continuity_num)}/{len(continuity_den)}",
            "orchestrator_material_events": orchestrator_material,
            "orchestrator_by_class": dict(exec_by_class),
            "orchestrator_by_reason": dict(exec_by_reason),
            "fallback_events": fallback_events,
            "unclassified_events": unclassified_events,
        },
        "blocks": {
            "by_kind": dict(block_kinds),
            "permission_blocked_lots": final_permission_blocked,
            "permission_blocked_history": sorted(set(permission_blocked_lots)),
        },
        "exclusivity": {
            "resources": {r: sorted(lots) for r, lots in sorted(exclusive_resources.items())},
            "breaches": exclusivity_breaches(turns),
        },
        "top_tier_share_pct": pct(top_tier, child_turns),
        "platform_usage": "not exposed to the orchestrator; the user can read per-subagent usage with /usage",
    }
    report["diagnostics"] = diagnostics(report)
    return report


def diagnostics(r: dict[str, Any]) -> list[str]:
    out = []
    fp = r["first_pass"]["rate_pct"]
    er = r["escalation"]["rate_pct"]
    d = r["delegation"]
    dc = d["continuity_pct"]

    if r.get("heuristic_merges"):
        out.append(
            f"Recording: {r['heuristic_merges']} turn(s) recorded without --phase were merged by "
            "heuristic; prefer --phase open/close so turns are counted once."
        )
    if fp is not None and fp < 65:
        out.append("Possible under-routing: overall first-pass success is below 65%.")
    if er is not None and er > 25:
        out.append("Possible under-routing: more than 25% of lots escalated.")
    if dc is not None and dc < 90:
        out.append(
            f"Possible orchestration collapse: delegation continuity is below 90% "
            f"({d['continuity_basis']} cycles requiring delegation)."
        )
    if d["fallback_events"] > 0:
        out.append(
            f"Orchestration collapse risk: {d['fallback_events']} fallback orchestrator "
            "execution(s) of delegable work; material work should remain delegated."
        )
    if d["unclassified_events"] > 0:
        out.append(
            f"Classification gap: {d['unclassified_events']} orchestrator material event(s) without "
            "--exec-class (treated as fallback); record authorized executions with "
            "--exec-class authorized --exec-reason <" + "|".join(AUTHORIZED_REASONS) + ">."
        )
    auth = d["orchestrator_by_class"].get("authorized", 0)
    if auth:
        out.append(
            f"Authorized orchestrator executions: {auth} (declared in plan); not counted as collapse."
        )
    for m, stats in r["first_pass"]["by_model"].items():
        if stats["total"] >= 3 and stats["rate_pct"] is not None and stats["rate_pct"] < 60:
            out.append(
                f"Possible under-routing for model '{m}': first-pass success "
                f"{stats['rate_pct']}% across {stats['total']} lots; consider starting similar lots "
                "one effort level or one tier up."
            )
    unspecified = r["by_effort"].get("unspecified", 0)
    if unspecified:
        out.append(
            f"Recording: {unspecified} child turn(s) without --effort; opus turns among them count "
            "as top-tier. Record the effort passed, or the model's default."
        )
    for lot in r["retry"]["over_reworked_lots"]:
        out.append(f"Rework discipline: lot {lot} exceeded two reworks for one failure mode; "
                   "it should have been re-planned.")
    for lot in r["retry"]["replacement_without_sendmessage"]:
        out.append(f"Rework discipline: lot '{lot}' spawned a replacement without trying a SendMessage rework first.")
    for c, s in r["by_cycle"].items():
        if s["turn_budget"] is not None and s["child_turns"] > s["turn_budget"]:
            out.append(
                f"Budget: cycle {c} used {s['child_turns']} child turns, above its {s['cycle_risk']} "
                f"budget of {s['turn_budget']} for {s['execution_lots']} execution lot(s)."
            )
        if s["risk_missing_with_effort"]:
            out.append(
                f"Recording: cycle {c} has no --risk; its budgets cannot be checked and the legacy "
                "top-tier cap max(2, C + 1) applies."
            )
        if s["top_tier_turns"] > s["top_tier_cap"]:
            out.append(
                f"Budget: cycle {c} used {s['top_tier_turns']} top-tier turns (fable, or opus at high+ effort), "
                f"above its cap of {s['top_tier_cap']} "
                f"({s['cycle_risk'] or 'unclassified'} cycle; critical cycles allow max(2, C + 1), "
                f"C = {s['critical_lots']})."
            )
    for lot in r["blocks"]["permission_blocked_lots"]:
        out.append(
            f"Permission: lot '{lot}' ended BLOCKED-PERMISSION; add the rule to the "
            "'authorizations and tools' plan step before the next wave."
        )
    for b in r["exclusivity"]["breaches"]:
        out.append(f"Exclusivity breach: {b}.")
    if not out:
        out.append("No obvious routing anomaly detected from the recorded telemetry.")
    return out


def print_report(r: dict[str, Any]) -> None:
    print("ROUTING AUDIT")
    print("=" * 60)
    print(f"Events: {r['events']}  | Child turns: {r['child_turns']}  | "
          f"Material lots: {r['material_lots']} ({r['lots']} delegated, "
          f"{r['orchestrator_lots']} by the orchestrator)  | Completed: {r['completed_material_lots']}")
    if r.get("merged_close_events"):
        print(f"(open/close pairs merged: {r['merged_close_events']})")
    print()

    def section(title: str, data: dict[str, Any]):
        if not data:
            return
        print(title)
        print("-" * len(title))
        for k, v in sorted(data.items(), key=lambda kv: (-kv[1], kv[0]) if isinstance(kv[1], int) else kv[0]):
            print(f"{k:28} {v}")
        print()

    section("By model", r["by_model"])
    section("By effort", r["by_effort"])
    section("By route (model@effort)", r["by_route"])
    section("By tier", r["by_capability"])
    section("By role", r["by_role"])
    section("By subagent_type", r["by_subagent_type"])

    print("By cycle")
    print("-" * 8)
    for c, s in r["by_cycle"].items():
        budget = s["turn_budget"] if s["turn_budget"] is not None else "-"
        print(f"cycle {c:<6} {s['cycle_risk'] or 'unclassified':<12} child turns {s['child_turns']}/{budget:<4} "
              f"top-tier {s['top_tier_turns']}/{s['top_tier_cap']} (critical lots {s['critical_lots']})")
    print()

    fp = r["first_pass"]
    print("Routing quality")
    print("-" * 15)
    print(f"First-pass success: {fp['passed']}/{fp['total']} ({fp['rate_pct']}%)")
    print(f"Retry rate: {r['retry']['rate_pct']}%  modes: {r['retry']['by_mode']}")
    print(f"Escalation rate: {r['escalation']['rate_pct']}%  reasons: {r['escalation']['reasons']}")
    print(f"Top-tier share of child turns: {r['top_tier_share_pct']}%")
    print()

    section("Escalation matrix", r["escalation"]["matrix"])

    d = r["delegation"]
    print("Delegation")
    print("-" * 10)
    print(f"Continuity: {d['continuity_basis']} cycles requiring delegation ({d['continuity_pct']}%)")
    if d["cycles_authorized_only"]:
        print(f"Cycles with authorized orchestrator execution only: {', '.join(d['cycles_authorized_only'])}")
    print(f"Orchestrator material events: {d['orchestrator_material_events']}  "
          f"by class: {d['orchestrator_by_class']}  by reason: {d['orchestrator_by_reason']}")
    print()

    if r["blocks"]["by_kind"] or r["exclusivity"]["resources"]:
        print("Blocks and exclusivity")
        print("-" * 22)
        if r["blocks"]["by_kind"]:
            print(f"BLOCKED by kind: {r['blocks']['by_kind']}  "
                  f"BLOCKED-PERMISSION lots: {r['blocks']['permission_blocked_lots']}")
        for res, lots in r["exclusivity"]["resources"].items():
            print(f"exclusive '{res}': held by {', '.join(lots)}")
        print()

    print("Platform usage")
    print("-" * 14)
    print(f"Token/credit consumption: {r['platform_usage']}.")
    print()

    print("Diagnostics")
    print("-" * 11)
    for item in r["diagnostics"]:
        print(f"- {item}")


def cmd_init(args):
    path = Path(args.file).expanduser() if args.file else default_path(args.dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    print(path)


def build_event(args) -> dict[str, Any]:
    if args.role in EXEC_ROLES | {"planner", "verifier", "discovery"} and not args.model:
        raise SystemExit("--model is required for child-agent roles")
    if args.role in {"rework", "replacement"} and not args.rework_mode:
        raise SystemExit("--rework-mode is required for rework/replacement events")
    if args.exec_class and args.role != "orchestrator":
        raise SystemExit("--exec-class applies only to role orchestrator")
    if args.role == "orchestrator" and args.material == "yes" and not args.exec_class:
        raise SystemExit("--exec-class authorized|fallback is required for orchestrator material execution")
    if args.exec_class == "authorized" and (not args.exec_reason or args.exec_reason == "fallback"):
        raise SystemExit("--exec-reason " + "|".join(AUTHORIZED_REASONS) + " is required with --exec-class authorized")
    if args.effort and args.role == "orchestrator":
        raise SystemExit("--effort applies only to child-agent roles")
    if args.block_kind and args.result != "BLOCKED":
        raise SystemExit("--block-kind requires --result BLOCKED")
    event = {
        "timestamp": now(),
        "cycle": args.cycle,
        "lot": args.lot,
        "phase": args.phase,
        "role": args.role,
        "category": args.category,
        "risk": args.risk,
        "material": args.material,
        "model": args.model,
        "capability": tier_of(args.model, args.capability) if args.model else None,
        "effort": args.effort,
        "subagent_type": args.subagent_type,
        "engine": args.engine,
        "initial_model": args.initial_model,
        "result": args.result,
        "block_kind": args.block_kind,
        "verification": args.verification,
        "rework_mode": args.rework_mode,
        "escalation_from": args.escalation_from,
        "escalation_to": args.escalation_to,
        "escalation_reason": args.escalation_reason,
        "exec_class": args.exec_class,
        "exec_reason": args.exec_reason,
        "exclusive": args.exclusive or None,
        "writes": args.writes or None,
        "routing_reason": args.routing_reason,
        "note": args.note,
    }
    return {k: v for k, v in event.items() if v is not None}


def cmd_record(args):
    append_event(Path(args.file).expanduser(), build_event(args))


def cmd_report(args):
    r = aggregate(load_events(Path(args.file).expanduser()))
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print_report(r)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init", help="Create an empty telemetry JSONL file.")
    s.add_argument("--file", help="Optional explicit JSONL path.")
    s.add_argument("--dir", help="Base directory (use the session scratchpad); defaults to the system temp dir.")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("record", help="Append one telemetry event.")
    s.add_argument("--file", required=True)
    s.add_argument("--cycle", type=int)
    s.add_argument("--lot")
    s.add_argument("--phase", choices=PHASES,
                   help="open at spawn, close at result; a close merges into its open (one turn).")
    s.add_argument("--role", required=True, choices=ROLES)
    s.add_argument("--category")
    s.add_argument("--risk", choices=("standard", "demanding", "critical"))
    s.add_argument("--material", default="unknown", choices=MATERIAL)
    s.add_argument("--model", help="Exact Agent tool model override: haiku | sonnet | opus | fable")
    s.add_argument("--effort", choices=EFFORTS,
                   help="Effort passed to the Agent tool, or the model's default when none was passed "
                        "(opus/haiku: medium; sonnet/fable: high).")
    s.add_argument("--capability", default="unknown", choices=CAPABILITIES,
                   help="Only needed for a model the script does not know.")
    s.add_argument("--subagent-type")
    s.add_argument("--engine", choices=ENGINES,
                   help="workflow for a turn run by agent() inside a Workflow wave; default agent.")
    s.add_argument("--initial-model")
    s.add_argument("--result", default="UNKNOWN", choices=RESULTS)
    s.add_argument("--block-kind", choices=BLOCK_KINDS,
                   help="With --result BLOCKED; 'permission' marks the lot BLOCKED-PERMISSION.")
    s.add_argument("--verification", choices=("none", "deterministic", "semantic", "both"))
    s.add_argument("--rework-mode", choices=REWORK_MODES)
    s.add_argument("--escalation-from")
    s.add_argument("--escalation-to")
    s.add_argument("--escalation-reason", choices=ESCALATION_REASONS)
    s.add_argument("--exec-class", choices=EXEC_CLASSES,
                   help="Orchestrator material execution: authorized (declared in plan) or fallback.")
    s.add_argument("--exec-reason", choices=EXEC_REASONS)
    s.add_argument("--exclusive", action="append", metavar="RESOURCE",
                   help="Shared resource held exclusively by this lot (repeatable).")
    s.add_argument("--writes", action="append", metavar="RESOURCE",
                   help="Shared resource this turn writes to (repeatable).")
    s.add_argument("--routing-reason")
    s.add_argument("--note")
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
