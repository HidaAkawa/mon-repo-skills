"""Unit tests for telemetry.py (v5).

Run from the skill directory:
    python -m unittest discover -s scripts -p "test_*.py"
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import telemetry as t  # noqa: E402


def ev(**kw):
    base = {"timestamp": "2026-09-13T12:00:00+00:00", "material": "yes", "result": "PASS"}
    base.update(kw)
    return base


class CoalesceTests(unittest.TestCase):
    def test_explicit_open_close_is_one_turn(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="opus", phase="open", result="UNKNOWN"),
            ev(cycle=1, lot="L1", role="executor", model="opus", phase="close", result="PASS",
               timestamp="2026-09-13T12:10:00+00:00"),
        ]
        turns, merged = t.coalesce_turns(events)
        self.assertEqual(merged, 1)
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]["result"], "PASS")
        self.assertEqual(turns[0]["opened_at"], "2026-09-13T12:00:00+00:00")
        self.assertEqual(turns[0]["closed_at"], "2026-09-13T12:10:00+00:00")

    def test_legacy_unknown_then_result_is_one_turn(self):
        events = [
            ev(cycle=2, lot="L5", role="executor", model="opus", result="UNKNOWN"),
            ev(cycle=2, lot="L5", role="executor", model="opus", result="PASS"),
        ]
        turns, merged = t.coalesce_turns(events)
        self.assertEqual((len(turns), merged), (1, 1))
        r = t.aggregate(events)
        self.assertEqual(r["heuristic_merges"], 1)
        self.assertTrue(any("merged by heuristic" in x for x in r["diagnostics"]))

    def test_explicit_phases_raise_no_recording_warning(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="opus", effort="medium", phase="open", result="UNKNOWN"),
            ev(cycle=1, lot="L1", role="executor", model="opus", effort="medium", phase="close"),
        ]
        self.assertFalse(any("heuristic" in x for x in t.aggregate(events)["diagnostics"]))

    def test_legacy_distinct_turns_stay_distinct(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", result="FAIL"),
            ev(cycle=1, lot="L1", role="rework", model="sonnet", result="PASS", rework_mode="sendmessage"),
        ]
        turns, merged = t.coalesce_turns(events)
        self.assertEqual((len(turns), merged), (2, 0))

    def test_close_without_open_counts_as_turn(self):
        turns, merged = t.coalesce_turns([ev(cycle=1, lot="L1", role="executor", model="haiku", phase="close")])
        self.assertEqual((len(turns), merged), (1, 0))


class DelegationTests(unittest.TestCase):
    def test_authorized_only_cycle_leaves_denominator(self):
        events = [
            ev(cycle=0, lot="L0", role="orchestrator", exec_class="authorized", exec_reason="single-browser"),
            ev(cycle=1, lot="L1", role="executor", model="sonnet"),
            ev(cycle=1, lot="L7", role="orchestrator", exec_class="authorized", exec_reason="user-gate"),
        ]
        r = t.aggregate(events)
        d = r["delegation"]
        self.assertEqual(d["continuity_pct"], 100.0)
        self.assertEqual(d["cycles_authorized_only"], ["0"])
        self.assertEqual(d["fallback_events"], 0)
        self.assertEqual(d["orchestrator_by_class"], {"authorized": 2})
        self.assertFalse(any(x.startswith(("Possible orchestration collapse", "Orchestration collapse risk")) for x in r["diagnostics"]))

    def test_fallback_counts_as_collapse(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet"),
            ev(cycle=2, lot="L2", role="orchestrator", exec_class="fallback", exec_reason="fallback"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["delegation"]["continuity_pct"], 50.0)
        self.assertTrue(any("fallback orchestrator" in x for x in r["diagnostics"]))

    def test_legacy_unclassified_is_conservative_and_flagged(self):
        events = [ev(cycle=1, lot="L0", role="orchestrator")]
        r = t.aggregate(events)
        self.assertEqual(r["delegation"]["unclassified_events"], 1)
        self.assertEqual(r["delegation"]["continuity_pct"], 0.0)
        self.assertTrue(any("Classification gap" in x for x in r["diagnostics"]))


class BudgetTests(unittest.TestCase):
    def test_cap_formula(self):
        self.assertEqual(t.top_tier_cap(0), 2)
        self.assertEqual(t.top_tier_cap(1), 2)
        self.assertEqual(t.top_tier_cap(3), 4)

    def test_three_critical_lots_allow_three_opus_turns(self):
        events = [ev(cycle=2, lot=f"L{i}", role="executor", model="opus", risk="critical") for i in range(3)]
        r = t.aggregate(events)
        c = r["by_cycle"]["2"]
        self.assertEqual((c["critical_lots"], c["top_tier_cap"], c["top_tier_turns"]), (3, 4, 3))
        self.assertFalse(any(x.startswith("Budget") for x in r["diagnostics"]))

    def test_cap_overrun_flagged(self):
        events = [ev(cycle=1, lot=f"L{i}", role="executor", model="opus", risk="demanding") for i in range(3)]
        r = t.aggregate(events)
        self.assertEqual(r["by_cycle"]["1"]["top_tier_cap"], 1)
        self.assertTrue(any("above its cap of 1" in x for x in r["diagnostics"]))

    def test_standard_cycle_allows_no_top_tier_turn(self):
        r = t.aggregate([ev(cycle=1, lot="L1", role="executor", model="fable", effort="low", risk="standard")])
        self.assertEqual(r["by_cycle"]["1"]["top_tier_cap"], 0)
        self.assertTrue(any("above its cap of 0" in x for x in r["diagnostics"]))

    def test_cycle_class_is_highest_risk(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium", risk="standard"),
            ev(cycle=1, lot="L2", role="executor", model="opus", effort="high", risk="demanding"),
        ]
        c = t.aggregate(events)["by_cycle"]["1"]
        self.assertEqual((c["cycle_risk"], c["top_tier_cap"], c["top_tier_turns"]), ("demanding", 1, 1))

    def test_legacy_cycle_without_risk_keeps_v4_cap(self):
        events = [ev(cycle=1, lot=f"L{i}", role="executor", model="opus") for i in range(2)]
        c = t.aggregate(events)["by_cycle"]["1"]
        self.assertEqual((c["cycle_risk"], c["top_tier_cap"]), (None, 2))

    def test_opus_at_low_or_medium_effort_is_not_top_tier(self):
        events = [ev(cycle=1, lot=f"L{i}", role="executor", model="opus", effort=e, risk="standard")
                  for i, e in enumerate(("low", "medium", "medium"))]
        r = t.aggregate(events)
        self.assertEqual(r["by_cycle"]["1"]["top_tier_turns"], 0)
        self.assertFalse(any(x.startswith("Budget") for x in r["diagnostics"]))
        self.assertEqual(r["by_route"], {"opus@low": 1, "opus@medium": 2})

    def test_opus_high_and_fable_any_effort_are_top_tier(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="opus", effort="high"),
            ev(cycle=1, lot="L2", role="executor", model="fable", effort="low"),
            ev(cycle=1, lot="L3", role="executor", model="sonnet", effort="max"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["by_cycle"]["1"]["top_tier_turns"], 2)
        self.assertEqual(r["top_tier_share_pct"], 66.7)

    def test_missing_effort_is_flagged(self):
        r = t.aggregate([ev(cycle=1, lot="L1", role="executor", model="sonnet")])
        self.assertTrue(any("without --effort" in x for x in r["diagnostics"]))


class EffortTests(unittest.TestCase):
    def test_first_pass_by_route(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium", result="FAIL"),
            ev(cycle=1, lot="L1", role="rework", model="sonnet", effort="high", result="PASS",
               rework_mode="effort_up", escalation_from="sonnet@medium", escalation_to="sonnet@high",
               escalation_reason="depth_failure"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["first_pass"]["by_route"]["sonnet@medium"]["passed"], 0)
        self.assertEqual(r["retry"]["by_mode"], {"effort_up": 1})
        self.assertEqual(r["escalation"]["matrix"], {"sonnet@medium -> sonnet@high": 1})

    def test_small_is_an_authorized_reason(self):
        r = t.aggregate([
            ev(cycle=1, lot="L1", role="executor", model="haiku", effort="low"),
            ev(cycle=1, lot="L2", role="orchestrator", exec_class="authorized", exec_reason="small"),
        ])
        self.assertEqual(r["delegation"]["fallback_events"], 0)
        self.assertEqual(r["delegation"]["continuity_pct"], 100.0)


class LotStatusTests(unittest.TestCase):
    def test_reopened_lot_takes_its_last_result(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium", result="PASS"),
            ev(cycle=2, lot="L1", role="rework", model="sonnet", effort="medium", result="FAIL",
               rework_mode="sendmessage"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["lot_status"]["L1"], "FAIL")
        self.assertEqual(r["completed_lots"], 0)

    def test_open_without_close_is_in_progress(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium", result="PASS"),
            ev(cycle=2, lot="L1", role="rework", model="sonnet", effort="medium", result="UNKNOWN",
               rework_mode="fresh_same_tier", phase="open"),
        ]
        self.assertEqual(t.aggregate(events)["lot_status"]["L1"], "UNKNOWN")


class BlockAndExclusivityTests(unittest.TestCase):
    def test_permission_block_status(self):
        events = [ev(cycle=1, lot="L4", role="executor", model="opus", result="BLOCKED", block_kind="permission")]
        r = t.aggregate(events)
        self.assertEqual(r["lot_status"]["L4"], "BLOCKED-PERMISSION")
        self.assertEqual(r["blocks"]["permission_blocked_lots"], ["L4"])
        self.assertTrue(any("BLOCKED-PERMISSION" in x for x in r["diagnostics"]))

    def test_plain_block_status(self):
        r = t.aggregate([ev(cycle=1, lot="L4", role="executor", model="opus", result="BLOCKED")])
        self.assertEqual(r["lot_status"]["L4"], "BLOCKED")
        self.assertEqual(r["blocks"]["by_kind"], {"unspecified": 1})

    def test_exclusivity_breach_detected_inside_window(self):
        events = [
            ev(cycle=3, lot="L13", role="orchestrator", exec_class="authorized", exec_reason="user-gate",
               phase="open", result="UNKNOWN", exclusive=["app:main"], timestamp="2026-09-13T13:00:00+00:00"),
            ev(cycle=3, lot="L9", role="executor", model="sonnet", writes=["app:main"],
               timestamp="2026-09-13T13:05:00+00:00"),
            ev(cycle=3, lot="L13", role="orchestrator", exec_class="authorized", exec_reason="user-gate",
               phase="close", result="PASS", timestamp="2026-09-13T13:30:00+00:00"),
        ]
        r = t.aggregate(events)
        self.assertEqual(len(r["exclusivity"]["breaches"]), 1)
        self.assertIn("L9", r["exclusivity"]["breaches"][0])
        self.assertEqual(r["exclusivity"]["resources"], {"app:main": ["L13"]})

    def test_no_breach_outside_window(self):
        events = [
            ev(cycle=3, lot="L13", role="orchestrator", exec_class="authorized", exec_reason="user-gate",
               phase="open", result="UNKNOWN", exclusive="app:main", timestamp="2026-09-13T13:00:00+00:00"),
            ev(cycle=3, lot="L13", role="orchestrator", exec_class="authorized", exec_reason="user-gate",
               phase="close", result="PASS", timestamp="2026-09-13T13:30:00+00:00"),
            ev(cycle=3, lot="L9", role="executor", model="sonnet", writes="app:main",
               timestamp="2026-09-13T13:35:00+00:00"),
        ]
        self.assertEqual(t.aggregate(events)["exclusivity"]["breaches"], [])


class FullReviewTests(unittest.TestCase):
    """Cases from the full Codex review of v5 (2026-11-28)."""

    def test_write_declared_at_close_inside_hold_is_a_breach(self):
        events = [
            ev(cycle=1, lot="B", role="executor", model="sonnet", phase="open", result="UNKNOWN",
               timestamp="2026-11-28T10:00:00+00:00"),
            ev(cycle=1, lot="A", role="executor", model="opus", phase="open", result="UNKNOWN",
               exclusive=["main"], timestamp="2026-11-28T10:05:00+00:00"),
            ev(cycle=1, lot="B", role="executor", model="sonnet", phase="close", writes=["main"],
               timestamp="2026-11-28T10:10:00+00:00"),
            ev(cycle=1, lot="A", role="executor", model="opus", phase="close",
               timestamp="2026-11-28T10:15:00+00:00"),
        ]
        breaches = t.aggregate(events)["exclusivity"]["breaches"]
        self.assertEqual(len(breaches), 1)
        self.assertIn("'B'", breaches[0])

    def test_write_before_an_open_hold_is_not_a_breach(self):
        events = [
            ev(cycle=1, lot="B", role="executor", model="sonnet", writes=["main"],
               timestamp="2026-11-28T09:55:00+00:00"),
            ev(cycle=1, lot="A", role="executor", model="opus", phase="open", result="UNKNOWN",
               exclusive=["main"], timestamp="2026-11-28T10:00:00+00:00"),
        ]
        self.assertEqual(t.aggregate(events)["exclusivity"]["breaches"], [])

    def test_orchestrator_user_gate_after_permission_block_closes_the_lot(self):
        events = [
            ev(cycle=1, lot="L4", role="executor", model="sonnet", result="BLOCKED", block_kind="permission"),
            ev(cycle=1, lot="L4", role="orchestrator", exec_class="authorized", exec_reason="user-gate"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["lot_status"]["L4"], "DONE")
        self.assertEqual(r["blocks"]["permission_blocked_lots"], [])
        self.assertEqual(r["blocks"]["permission_blocked_history"], ["L4"])
        self.assertFalse(any("ended BLOCKED-PERMISSION" in x for x in r["diagnostics"]))

    def test_failed_orchestrator_follow_up_reopens_a_delegated_pass(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet"),
            ev(cycle=2, lot="L1", role="orchestrator", exec_class="fallback", exec_reason="fallback",
               result="FAIL"),
        ]
        r = t.aggregate(events)
        self.assertEqual(r["lot_status"]["L1"], "FAIL")
        self.assertEqual(r["completed_lots"], 0)

    def test_close_without_material_keeps_material_yes(self):
        events = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", phase="open", result="UNKNOWN",
               risk="standard"),
            ev(cycle=1, lot="L1", role="executor", model="sonnet", phase="close", material="unknown"),
        ]
        turns, _ = t.coalesce_turns(events)
        self.assertEqual(turns[0]["material"], "yes")
        self.assertEqual(t.aggregate(events)["by_cycle"]["1"]["cycle_risk"], "standard")

    def test_discovery_turns_are_not_lots(self):
        events = [ev(cycle=0, lot=f"D{i}", role="discovery", model="haiku", effort="low", material="no")
                  for i in range(3)]
        events.append(ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium",
                         risk="standard", result="FAIL"))
        r = t.aggregate(events)
        self.assertEqual((r["material_lots"], r["first_pass"]["total"], r["first_pass"]["passed"]), (1, 1, 0))
        self.assertEqual(r["child_turns"], 4)

    def test_turn_budget_overrun_is_flagged(self):
        events = [ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium", risk="standard",
                     result="FAIL")]
        events += [ev(cycle=1, lot="L1", role="rework", model="sonnet", effort="medium", risk="standard",
                      rework_mode="sendmessage", escalation_reason=reason, result="FAIL")
                   for reason in ("instruction_miss", "context_failure")]
        r = t.aggregate(events)
        self.assertEqual(r["by_cycle"]["1"]["turn_budget"], 2)
        self.assertTrue(any("above its standard budget of 2" in x for x in r["diagnostics"]))

    def test_orchestrator_only_cycle_is_listed(self):
        r = t.aggregate([ev(cycle=3, lot="L9", role="orchestrator", exec_class="authorized",
                            exec_reason="user-gate", risk="critical")])
        self.assertIn("3", r["by_cycle"])

    def test_missing_risk_with_effort_is_flagged(self):
        r = t.aggregate([ev(cycle=1, lot="L1", role="executor", model="opus", effort="high")])
        self.assertTrue(any("has no --risk" in x for x in r["diagnostics"]))

    def test_pending_first_turn_is_not_a_first_pass_failure(self):
        r = t.aggregate([ev(cycle=1, lot="L1", role="executor", model="sonnet", effort="medium",
                            phase="open", result="UNKNOWN")])
        self.assertEqual((r["first_pass"]["total"], r["first_pass"]["rate_pct"]), (0, None))
        self.assertFalse(any("under-routing" in x for x in r["diagnostics"]))

    def test_two_reworks_per_failure_mode_are_allowed(self):
        events = [ev(cycle=1, lot="L1", role="executor", model="sonnet", result="FAIL")]
        for reason in ("instruction_miss", "instruction_miss", "context_failure"):
            events.append(ev(cycle=1, lot="L1", role="rework", model="sonnet", rework_mode="sendmessage",
                             escalation_reason=reason, result="FAIL"))
        self.assertEqual(t.aggregate(events)["retry"]["over_reworked_lots"], [])
        events.append(ev(cycle=1, lot="L1", role="rework", model="sonnet", rework_mode="sendmessage",
                         escalation_reason="instruction_miss", result="FAIL"))
        self.assertEqual(t.aggregate(events)["retry"]["over_reworked_lots"], ["L1 (instruction_miss)"])

    def test_replacement_without_resumable_agent_is_not_flagged(self):
        workflow = [
            ev(cycle=1, lot="L1", role="executor", model="sonnet", engine="workflow", result="FAIL"),
            ev(cycle=1, lot="L1", role="replacement", model="sonnet", rework_mode="fresh_same_tier"),
        ]
        reword = [
            ev(cycle=1, lot="L2", role="executor", model="sonnet", result="BLOCKED", block_kind="permission"),
            ev(cycle=1, lot="L2", role="replacement", model="sonnet", rework_mode="reword"),
        ]
        plain = [
            ev(cycle=1, lot="L3", role="executor", model="sonnet", result="FAIL"),
            ev(cycle=1, lot="L3", role="replacement", model="sonnet", rework_mode="fresh_same_tier"),
        ]
        r = t.aggregate(workflow + reword + plain)
        self.assertEqual(r["retry"]["replacement_without_sendmessage"], ["L3"])


class CliTests(unittest.TestCase):
    def _run(self, *argv):
        args = t.parser().parse_args(list(argv))
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return buf.getvalue()

    def test_record_and_report_roundtrip_with_new_fields(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "t.jsonl")
            self._run("init", "--file", f)
            self._run("record", "--file", f, "--cycle", "1", "--lot", "L1", "--phase", "open",
                      "--role", "executor", "--model", "sonnet", "--effort", "medium", "--material", "yes",
                      "--exclusive", "repo:main")
            self._run("record", "--file", f, "--cycle", "1", "--lot", "L1", "--phase", "close",
                      "--role", "executor", "--model", "sonnet", "--material", "yes", "--result", "PASS")
            self._run("record", "--file", f, "--cycle", "1", "--lot", "L2", "--role", "orchestrator",
                      "--material", "yes", "--exec-class", "authorized", "--exec-reason", "single-browser",
                      "--result", "PASS")
            self._run("record", "--file", f, "--cycle", "1", "--lot", "L3", "--role", "executor",
                      "--model", "sonnet", "--material", "yes", "--result", "BLOCKED", "--block-kind", "permission")
            out = json.loads(self._run("report", "--file", f, "--json"))
            self.assertEqual(out["child_turns"], 2)
            self.assertEqual(out["merged_close_events"], 1)
            self.assertEqual(out["lot_status"], {"L1": "DONE", "L2": "DONE", "L3": "BLOCKED-PERMISSION"})
            self.assertEqual((out["lots"], out["orchestrator_lots"], out["material_lots"],
                              out["completed_material_lots"]), (2, 1, 3, 2))
            self.assertEqual(out["delegation"]["orchestrator_by_reason"], {"single-browser": 1})
            lines = Path(f).read_text(encoding="utf-8").splitlines()
            self.assertEqual(json.loads(lines[0])["exclusive"], ["repo:main"])
            self.assertEqual(json.loads(lines[0])["effort"], "medium")
            self.assertEqual(out["by_route"]["sonnet@medium"], 1)
            text = self._run("report", "--file", f)
            self.assertIn("ROUTING AUDIT", text)

    def test_orchestrator_material_requires_exec_class(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "t.jsonl")
            with self.assertRaises(SystemExit):
                self._run("record", "--file", f, "--role", "orchestrator", "--material", "yes")

    def test_effort_rejected_for_orchestrator(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "t.jsonl")
            with self.assertRaises(SystemExit):
                self._run("record", "--file", f, "--role", "orchestrator", "--material", "yes",
                          "--exec-class", "authorized", "--exec-reason", "small", "--effort", "low")

    def test_block_kind_requires_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "t.jsonl")
            with self.assertRaises(SystemExit):
                self._run("record", "--file", f, "--role", "executor", "--model", "haiku",
                          "--result", "PASS", "--block-kind", "permission")

    def test_v3_file_still_reports(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v3.jsonl"
            rows = [
                {"cycle": 1, "lot": "L1", "role": "executor", "model": "sonnet", "material": "yes", "result": "PASS"},
                {"cycle": 1, "lot": "L0", "role": "orchestrator", "model": "fable", "material": "yes", "result": "PASS"},
            ]
            f.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            out = json.loads(self._run("report", "--file", str(f), "--json"))
            self.assertEqual(out["child_turns"], 1)
            self.assertEqual(out["delegation"]["unclassified_events"], 1)


if __name__ == "__main__":
    unittest.main()
