import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "telemetry.py"


class TelemetryRoutingTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.telemetry = Path(self.tempdir.name) / "routing.jsonl"
        self.run_cli("init", "--file", str(self.telemetry))

    def run_cli(self, *args, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=check,
            capture_output=True,
            text=True,
        )

    def decide(self, *, lot, operation, capability, effort,
               baseline_capability, baseline_effort, extra=()):
        result = self.run_cli(
            "decide",
            "--file", str(self.telemetry),
            "--lot", lot,
            "--role", "executor",
            "--cycle", "1", "--material", "yes",
            "--verification-plan", "deterministic",
            "--operation", operation,
            "--criterion", "all requested records are accounted for",
            "--model", "runtime-model",
            "--capability", capability,
            "--effort", effort,
            "--baseline-capability", baseline_capability,
            "--baseline-effort", baseline_effort,
            "--routing-reason", "bounded operation with observable checks",
            *extra,
        )
        return result.stdout.strip()

    def test_security_issue_inventory_and_grouping_stay_economic(self):
        inventory = self.decide(
            lot="security-inventory",
            operation="extraction_mechanical",
            capability="efficient",
            effort="low",
            baseline_capability="efficient",
            baseline_effort="low",
        )
        self.run_cli(
            "record", "--file", str(self.telemetry),
            "--attempt-id", inventory, "--result", "PASS",
            "--verification", "deterministic",
            "--structural-result", "PASS", "--evidence", "checks.json",
        )

        grouping = self.decide(
            lot="security-grouping",
            operation="synthesis_classification",
            capability="efficient",
            effort="low",
            baseline_capability="efficient",
            baseline_effort="low",
        )
        self.run_cli(
            "record", "--file", str(self.telemetry),
            "--attempt-id", grouping, "--result", "PASS",
            "--verification", "both",
            "--structural-result", "PASS", "--semantic-result", "PASS",
            "--evidence", "checks.json",
        )

        report = self.run_cli(
            "report", "--file", str(self.telemetry), "--json"
        )
        data = json.loads(report.stdout)
        self.assertEqual(data["routing_decisions"]["coverage_pct"], 100.0)
        self.assertEqual(
            data["routing_decisions"]["low_cost_premium_without_evidence"], 0
        )
        self.assertEqual(data["by_operation"]["extraction_mechanical"], 1)
        self.assertEqual(data["by_operation"]["synthesis_classification"], 1)

    def test_volume_stays_economic_and_implementation_uses_balanced_route(self):
        volume = self.decide(
            lot="large-inventory-shard",
            operation="extraction_mechanical",
            capability="efficient",
            effort="low",
            baseline_capability="efficient",
            baseline_effort="low",
        )
        implementation = self.decide(
            lot="ordinary-implementation",
            operation="implementation",
            capability="balanced",
            effort="medium",
            baseline_capability="balanced",
            baseline_effort="medium",
        )
        self.assertTrue(volume)
        self.assertTrue(implementation)

    def test_initial_basis_cannot_hide_an_upward_route(self):
        result = self.run_cli(
            "decide",
            "--file", str(self.telemetry),
            "--lot", "oversized-security-analysis",
            "--role", "executor",
            "--operation", "synthesis_classification",
            "--criterion", "issues are grouped",
            "--model", "runtime-model",
            "--capability", "strong",
            "--effort", "medium",
            "--baseline-capability", "efficient",
            "--baseline-effort", "low",
            "--route-basis", "initial",
            "--routing-reason", "security repository",
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("above the resolved baseline", result.stderr)

    def test_category_baseline_cannot_be_inflated_without_runtime_evidence(self):
        result = self.run_cli(
            "decide",
            "--file", str(self.telemetry),
            "--lot", "inflated-security-baseline",
            "--role", "executor",
            "--operation", "synthesis_classification",
            "--criterion", "issues are grouped",
            "--model", "runtime-model",
            "--capability", "strong",
            "--effort", "medium",
            "--baseline-capability", "strong",
            "--baseline-effort", "medium",
            "--route-basis", "initial",
            "--routing-reason", "security repository",
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("baseline-evidence", result.stderr)

    def test_complex_diagnosis_requires_difficulty_evidence(self):
        result = self.run_cli(
            "decide",
            "--file", str(self.telemetry),
            "--lot", "race-diagnosis",
            "--role", "executor",
            "--operation", "complex_diagnosis",
            "--criterion", "the causal chain explains both traces",
            "--model", "runtime-model",
            "--capability", "strong",
            "--effort", "medium",
            "--baseline-capability", "strong",
            "--baseline-effort", "medium",
            "--route-basis", "difficulty",
            "--routing-reason", "non-local causal diagnosis",
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("difficulty-evidence", result.stderr)

        attempt = self.decide(
            lot="race-diagnosis-with-evidence",
            operation="complex_diagnosis",
            capability="strong",
            effort="medium",
            baseline_capability="strong",
            baseline_effort="medium",
            extra=(
                "--route-basis", "difficulty",
                "--difficulty-evidence",
                "two authoritative traces imply conflicting cross-service order",
            ),
        )
        self.assertTrue(attempt)

    def test_critical_action_can_start_powerful_with_consequence_evidence(self):
        attempt = self.decide(
            lot="credential-rotation",
            operation="critical_action",
            capability="frontier",
            effort="high",
            baseline_capability="frontier",
            baseline_effort="high",
            extra=(
                "--route-basis", "consequence",
                "--consequence", "critical",
                "--consequence-evidence",
                "a wrong production rotation can revoke service access",
            ),
        )
        self.assertTrue(attempt)

        collapsed = self.decide(
            lot="credential-rotation-no-frontier",
            operation="critical_action",
            capability="strong",
            effort="high",
            baseline_capability="strong",
            baseline_effort="high",
            extra=(
                "--baseline-evidence",
                "the runtime exposes strong as its highest capability",
                "--route-basis", "consequence",
                "--consequence", "critical",
                "--consequence-evidence",
                "a wrong production rotation can revoke service access",
            ),
        )
        self.assertTrue(collapsed)

    def test_input_failure_cannot_drive_an_upgrade(self):
        result = self.run_cli(
            "decide",
            "--file", str(self.telemetry),
            "--lot", "missing-input-retry",
            "--role", "rework",
            "--operation", "synthesis_classification",
            "--criterion", "all records are classified",
            "--model", "runtime-model",
            "--capability", "balanced",
            "--effort", "medium",
            "--baseline-capability", "efficient",
            "--baseline-effort", "low",
            "--route-basis", "difficulty",
            "--difficulty-evidence", "the first attempt lacked an input file",
            "--routing-reason", "retry after a missing input",
            "--escalation-reason", "input_failure",
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must be corrected", result.stderr)

    def simple_decision(self, lot, *extra):
        return self.decide(
            lot=lot, operation="synthesis_classification", capability="efficient",
            effort="low", baseline_capability="efficient", baseline_effort="low",
            extra=extra,
        )

    def outcome(self, attempt, result, structural="PASS", semantic=None):
        flags = ("--semantic-result", semantic) if semantic else ()
        return self.run_cli(
            "record", "--file", str(self.telemetry), "--attempt-id", attempt,
            "--result", result, "--verification", "both" if semantic else "deterministic",
            "--structural-result", structural, "--evidence", "criterion-verdicts.json",
            *flags,
        )

    def report(self):
        return json.loads(self.run_cli("report", "--file", str(self.telemetry), "--json").stdout)

    def test_session_pattern_preserves_missions_and_semantic_failures(self):
        # Three audits: structural PASS, semantic FAIL, then same-route repairs.
        for lot in ("content", "app", "ava"):
            first = self.simple_decision(lot, "--verification-plan", "both")
            self.outcome(first, "FAIL", semantic="FAIL")
            retry = self.simple_decision(
                lot, "--cycle", "2", "--role", "rework", "--verification-plan", "both",
                "--previous-attempt", first, "--escalation-reason", "instruction_miss",
            )
            self.outcome(retry, "PASS", semantic="PASS")
        integration = self.decide(
            lot="integration", operation="implementation", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--cycle", "3"),
        )
        self.outcome(integration, "PASS")
        report = self.report()
        self.assertEqual((report["events"], report["attempted_lots"], report["completed_lots"]), (7, 4, 4))
        self.assertEqual(report["first_pass"]["rate_pct"], 25.0)
        self.assertEqual(report["first_pass"]["by_dimension"]["structural"]["rate_pct"], 100.0)
        self.assertEqual(report["first_pass"]["by_dimension"]["semantic"]["rate_pct"], 0.0)
        self.assertEqual(report["retry"]["turns"], 3)
        self.assertEqual(report["retry"]["rate_pct"], 75.0)
        self.assertEqual(report["escalation"]["lots"], 0)
        self.assertEqual(report["delegation"]["continuity_pct"], 100.0)

    def test_failed_missions_remain_in_rate_denominator(self):
        self.outcome(self.simple_decision("failed"), "FAIL", structural="FAIL")
        self.outcome(self.simple_decision("passed"), "PASS")
        report = self.report()
        self.assertEqual(report["completed_lots"], 1)
        self.assertEqual(report["first_pass"]["total"], 2)
        self.assertEqual(report["first_pass"]["rate_pct"], 50.0)

    def test_retry_link_rejects_renamed_lot_pending_and_duplicate(self):
        first = self.simple_decision("stable")
        for lot, extra in (
            ("stable", ()),
            ("renamed", ("--previous-attempt", first, "--escalation-reason", "instruction_miss")),
            ("stable", ("--previous-attempt", first, "--escalation-reason", "instruction_miss")),
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                self.simple_decision(lot, *extra)
        self.outcome(first, "FAIL", structural="FAIL")
        with self.assertRaises(subprocess.CalledProcessError):
            self.outcome(first, "PASS")
        retry = self.simple_decision("stable", "--previous-attempt", first,
                                     "--escalation-reason", "instruction_miss")
        bad = self.run_cli("record", "--file", str(self.telemetry), "--attempt-id", retry,
                           "--retry", "0", check=False)
        self.assertNotEqual(bad.returncode, 0)

    def test_pass_cannot_hide_semantic_failure_or_missing_review(self):
        attempt = self.simple_decision("audit", "--verification-plan", "both")
        for semantic in (None, "FAIL", "BLOCKED"):
            with self.assertRaises(subprocess.CalledProcessError):
                self.outcome(attempt, "PASS", semantic=semantic)
        self.outcome(attempt, "PASS", semantic="PASS")

    def test_analytical_review_is_balanced_and_requires_semantics(self):
        kwargs = dict(lot="review", operation="analytical_review", capability="balanced",
                      effort="medium", baseline_capability="balanced", baseline_effort="medium")
        with self.assertRaises(subprocess.CalledProcessError):
            self.decide(**kwargs)
        attempt = self.decide(**kwargs, extra=("--verification-plan", "both"))
        self.outcome(attempt, "PASS", semantic="PASS")
        self.assertEqual(self.report()["routing_decisions"]["upward_exceptions"], 0)

    def test_legacy_log_flags_unreliable_metrics_without_rewriting(self):
        records = []
        for index, lot in enumerate(("audit", "audit-revision")):
            records.extend([
                dict(phase="decision", attempt_id=str(index), lot=lot, cycle=index + 1,
                     role="executor", model="runtime-model", material="unknown"),
                dict(phase="outcome", attempt_id=str(index), result="FAIL" if not index else "PASS", retry=0),
            ])
        self.telemetry.write_text("\n".join(json.dumps(e) for e in records), encoding="utf-8")
        original = self.telemetry.read_bytes()
        report = self.report()
        for metric, field in (("first_pass", "rate_pct"), ("retry", "rate_pct"),
                              ("delegation", "continuity_pct")):
            self.assertIsNone(report[metric][field])
        self.assertFalse(report["data_quality"]["lineage_known"])
        self.assertEqual(self.telemetry.read_bytes(), original)

    def test_new_decisions_require_material_cycle_and_plan(self):
        for flags in (("--material", "unknown"), ("--cycle", "0")):
            with self.assertRaises(subprocess.CalledProcessError):
                self.simple_decision("missing", *flags)

    def test_pending_decision_prevents_final_rate_claim(self):
        self.simple_decision("pending")
        report = self.report()
        self.assertEqual(report["routing_decisions"]["integrity"]["pending_decisions"], 1)
        self.assertIsNone(report["first_pass"]["rate_pct"])

    def test_effort_escalation_is_derived_and_not_a_new_mission(self):
        first = self.simple_decision("audit")
        self.outcome(first, "FAIL", structural="FAIL")
        retry = self.simple_decision(
            "audit", "--previous-attempt", first, "--escalation-reason", "effort_failure",
            "--effort", "medium", "--route-basis", "difficulty",
            "--difficulty-evidence", "complete inputs but two required comparisons were left unfinished",
        )
        self.outcome(retry, "PASS")
        report = self.report()
        self.assertEqual(report["attempted_lots"], 1)
        self.assertEqual(report["escalation"]["lots"], 1)
        self.assertEqual(report["escalation"]["matrix"], {"runtime-model/low -> runtime-model/medium": 1})

    def test_input_repair_retains_an_already_elevated_route(self):
        route = ("--effort", "medium", "--route-basis", "difficulty",
                 "--difficulty-evidence", "two conflicting authoritative classifications")
        first = self.simple_decision("audit", *route)
        self.outcome(first, "FAIL", structural="FAIL")
        retry = self.simple_decision("audit", *route, "--previous-attempt", first,
                                     "--escalation-reason", "input_failure")
        self.outcome(retry, "PASS")
        self.assertEqual(self.report()["escalation"]["lots"], 0)

    def test_orchestrator_execution_is_not_a_child_turn(self):
        self.outcome(self.simple_decision("child"), "PASS")
        self.run_cli("record", "--file", str(self.telemetry), "--role", "orchestrator",
                     "--cycle", "2", "--material", "yes", "--result", "PASS")
        report = self.report()
        self.assertEqual(report["events"], 1)
        self.assertEqual(sum(report["by_model"].values()), 1)
        self.assertEqual(report["routing_decisions"]["coverage_pct"], 100.0)
        self.assertEqual(report["delegation"]["orchestrator_material_events"], 1)
        self.assertEqual(report["delegation"]["continuity_pct"], 50.0)

    def test_latest_failed_or_pending_attempt_invalidates_completion(self):
        first = self.simple_decision("audit")
        self.outcome(first, "PASS")
        retry = self.simple_decision("audit", "--previous-attempt", first,
                                     "--escalation-reason", "other")
        self.assertEqual(self.report()["completed_lots"], 0)
        self.outcome(retry, "FAIL", structural="FAIL")
        self.assertEqual(self.report()["completed_lots"], 0)

    def test_verified_outcome_requires_evidence_and_decision_requires_plan(self):
        attempt = self.simple_decision("audit")
        result = self.run_cli("record", "--file", str(self.telemetry), "--attempt-id", attempt,
                              "--result", "FAIL", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--evidence", result.stderr)
        result = self.run_cli(
            "decide", "--file", str(self.telemetry), "--lot", "other", "--role", "executor",
            "--cycle", "1", "--material", "yes", "--operation", "extraction_mechanical",
            "--criterion", "exact inventory", "--model", "runtime-model",
            "--capability", "efficient", "--effort", "low",
            "--baseline-capability", "efficient", "--baseline-effort", "low",
            "--routing-reason", "mechanical", check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--verification-plan", result.stderr)

    def test_verifier_only_cycle_counts_as_delegated_material(self):
        attempt = self.decide(
            lot="review-only", operation="analytical_review", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--role", "verifier", "--verification-plan", "both"),
        )
        self.run_cli("record", "--file", str(self.telemetry), "--attempt-id", attempt,
                     "--result", "PASS", "--verification", "both",
                     "--structural-result", "PASS", "--semantic-result", "PASS",
                     "--reviewed-result", "FAIL", "--evidence", "review.json")
        report = self.report()
        self.assertEqual(report["attempted_lots"], 1)
        self.assertEqual(report["completed_lots"], 1)
        self.assertEqual(report["first_pass"]["rate_pct"], 100.0)
        self.assertEqual(report["delegation"]["continuity_pct"], 100.0)
        self.assertEqual(report["artifact_reviews"]["by_verdict"]["FAIL"], 1)

    def test_execution_and_review_with_same_lot_remain_two_missions(self):
        execution = self.simple_decision("shared-lot")
        self.outcome(execution, "PASS")
        review = self.decide(
            lot="shared-lot", operation="analytical_review", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--role", "verifier", "--verification-plan", "both"),
        )
        self.outcome(review, "PASS", semantic="PASS")
        report = self.report()
        self.assertEqual(report["attempted_lots"], 2)
        self.assertEqual(report["completed_lots"], 2)

    def test_review_repair_keeps_verifier_family_and_previous_attempt(self):
        first = self.decide(
            lot="review", operation="analytical_review", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--role", "verifier", "--verification-plan", "both"),
        )
        self.run_cli("record", "--file", str(self.telemetry), "--attempt-id", first,
                     "--result", "FAIL", "--verification", "both",
                     "--structural-result", "PASS", "--semantic-result", "FAIL",
                     "--evidence", "factual-error.json")
        second = self.decide(
            lot="review", operation="analytical_review", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--role", "verifier", "--verification-plan", "both",
                   "--previous-attempt", first, "--escalation-reason", "instruction_miss"),
        )
        self.run_cli("record", "--file", str(self.telemetry), "--attempt-id", second,
                     "--result", "PASS", "--verification", "both",
                     "--structural-result", "PASS", "--semantic-result", "PASS",
                     "--evidence", "corrected-review.json")
        decisions = [json.loads(line) for line in self.telemetry.read_text(encoding="utf-8").splitlines()
                     if json.loads(line).get("phase") == "decision"]
        self.assertEqual(decisions[1]["previous_attempt"], first)
        self.assertEqual(decisions[1]["role"], "verifier")
        self.assertEqual(decisions[1]["retry"], 1)
        self.assertEqual(self.report()["retry"]["rate_pct"], 100.0)
        self.assertEqual(self.report()["artifact_reviews"]["unknown_verdicts"], 2)

    def test_reviewed_verdict_rejected_outside_successful_verifier(self):
        executor = self.simple_decision("build")
        denied = self.run_cli("record", "--file", str(self.telemetry),
                              "--attempt-id", executor, "--result", "PASS",
                              "--verification", "deterministic", "--structural-result", "PASS",
                              "--reviewed-result", "FAIL", "--evidence", "checks.json", check=False)
        self.assertNotEqual(denied.returncode, 0)
        review = self.decide(
            lot="review", operation="analytical_review", capability="balanced",
            effort="medium", baseline_capability="balanced", baseline_effort="medium",
            extra=("--role", "verifier", "--verification-plan", "both"),
        )
        denied = self.run_cli("record", "--file", str(self.telemetry),
                              "--attempt-id", review, "--result", "FAIL",
                              "--verification", "both", "--structural-result", "PASS",
                              "--semantic-result", "FAIL", "--reviewed-result", "FAIL",
                              "--evidence", "wrong-review.json", check=False)
        self.assertNotEqual(denied.returncode, 0)

    def test_legacy_verifier_without_artifact_verdict_is_unknown_and_immutable(self):
        records = [
            dict(schema_version=2, phase="decision", attempt_id="old", lot="review",
                 role="verifier", cycle=1, material="yes", model="old-model"),
            dict(phase="outcome", attempt_id="old", result="PASS", retry=0),
        ]
        self.telemetry.write_text("\n".join(json.dumps(e) for e in records) + "\n", encoding="utf-8")
        original = self.telemetry.read_bytes()
        report = self.report()
        self.assertEqual(report["attempted_lots"], 1)
        self.assertEqual(report["delegation"]["continuity_pct"], 100.0)
        self.assertEqual(report["artifact_reviews"]["unknown_verdicts"], 1)
        self.assertEqual(self.telemetry.read_bytes(), original)

    def test_prepared_direct_action_is_counted_once_and_duplicate_refused(self):
        flags = ("direct-start", "--file", str(self.telemetry), "--action-id", "ship-1",
                 "--cycle", "2", "--target", "staging/app", "--artifact-version", "sha256:abc",
                 "--effect", "activate-release", "--authorization-evidence", "user-request:42",
                 "--precondition-evidence", "preflight.json", "--duplicate-control", "api-idempotency-key",
                 "--idempotency-key", "ship-1")
        self.run_cli(*flags)
        duplicate = self.run_cli(*flags, check=False)
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("already exists", duplicate.stderr)
        self.run_cli("direct-finish", "--file", str(self.telemetry), "--action-id", "ship-1",
                     "--status", "confirmed", "--receipt", "receipt-123",
                     "--result-evidence", "external-state.json")
        events = [json.loads(line) for line in self.telemetry.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(events[0]["authorization_evidence"], "user-request:42")
        self.assertEqual(events[0]["artifact_version"], "sha256:abc")
        self.assertEqual(events[1]["receipt"], "receipt-123")
        report = self.report()
        self.assertEqual(report["events"], 0)
        self.assertEqual(report["delegation"]["orchestrator_material_events"], 1)
        self.assertEqual(report["delegation"]["cycles_with_material"], 1)
        self.assertEqual(report["delegation"]["cycles_with_delegated_material"], 0)
        self.assertEqual(report["delegation"]["cycles_with_direct_material"], 1)
        self.assertEqual(report["direct_actions"]["confirmed"], 1)
        self.assertEqual(report["routing_decisions"]["coverage_pct"], None)
        self.assertFalse(any("orchestration collapse" in d for d in report["diagnostics"]))

    def test_ambiguous_direct_action_cannot_be_retried_from_telemetry(self):
        base = ("--file", str(self.telemetry), "--cycle", "1", "--target", "staging/app",
                "--artifact-version", "sha256:abc", "--effect", "activate-release",
                "--authorization-evidence", "user-request:42",
                "--precondition-evidence", "preflight.json",
                "--duplicate-control", "api-idempotency-key", "--idempotency-key", "ship-1")
        self.run_cli("direct-start", "--action-id", "ship-1", *base)
        self.run_cli("direct-finish", "--file", str(self.telemetry), "--action-id", "ship-1",
                     "--status", "ambiguous", "--result-evidence", "timeout.json")
        second = tuple("ship-2" if item == "ship-1" else item for item in base)
        denied = self.run_cli("direct-start", "--action-id", "ship-2", *second, check=False)
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("reconcile external state", denied.stderr)
        self.assertEqual(self.report()["direct_actions"]["ambiguous"], 1)
        self.run_cli("direct-reconcile", "--file", str(self.telemetry),
                     "--action-id", "ship-1", "--status", "no_effect",
                     "--read-only-evidence", "external-query.json")
        self.run_cli("direct-start", "--action-id", "ship-2", *second,
                     "--reconciled-action", "ship-1")
        self.assertEqual(self.report()["direct_actions"]["reconciled_no_effect"], 1)
        self.assertEqual(self.report()["direct_actions"]["pending"], 1)
        self.assertEqual(self.report()["delegation"]["orchestrator_material_events"], 1)


if __name__ == "__main__":
    unittest.main()
