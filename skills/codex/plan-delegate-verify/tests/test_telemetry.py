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


if __name__ == "__main__":
    unittest.main()
