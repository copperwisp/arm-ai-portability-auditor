from pathlib import Path
import tempfile
import unittest

from src.arm_portability_auditor import gate_failures, scan


class ArmPortabilityAuditorTests(unittest.TestCase):
    def test_sample_project_surfaces_expected_risks(self) -> None:
        root = Path(__file__).resolve().parents[1] / "examples" / "sample-ai-service"
        result = scan(root)
        rule_ids = {finding["rule_id"] for finding in result["findings"]}
        self.assertIn("platform-amd64-pin", rule_ids)
        self.assertIn("cuda-only-path", rule_ids)
        self.assertIn("gpu-only-library-risk", rule_ids)
        self.assertLess(result["portability_score"], 100)

    def test_arm_ready_sample_has_no_findings(self) -> None:
        root = Path(__file__).resolve().parents[1] / "examples" / "arm-ready-ai-service"
        result = scan(root)

        self.assertEqual(result["finding_count"], 0)
        self.assertEqual(result["portability_score"], 100)

    def test_generated_reports_are_skipped_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "audit-report.md").write_text("linux/amd64 cuda mkl", encoding="utf-8")
            (root / "self-audit-report.json").write_text('{"note": "onnxruntime-gpu"}', encoding="utf-8")
            (root / "README.md").write_text("This project runs on portable Python.", encoding="utf-8")

            result = scan(root)

        self.assertEqual(result["finding_count"], 0)
        self.assertEqual(result["files_scanned"], 1)
        self.assertEqual(result["files_skipped"], 2)
        self.assertEqual(set(result["skipped_files"]), {"audit-report.md", "self-audit-report.json"})

    def test_custom_exclude_pattern_suppresses_fixture_noise(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "fixtures").mkdir()
            (root / "fixtures" / "nonportable.md").write_text("linux/amd64 cuda", encoding="utf-8")
            (root / "service.md").write_text("Arm64 validation uses a cloud runner.", encoding="utf-8")

            result = scan(root, exclude_patterns=["fixtures/*"])

        self.assertEqual(result["finding_count"], 0)
        self.assertEqual(result["files_scanned"], 1)
        self.assertEqual(result["files_skipped"], 1)

    def test_gate_failures_flag_high_severity_findings(self) -> None:
        root = Path(__file__).resolve().parents[1] / "examples" / "sample-ai-service"
        result = scan(root)

        failures = gate_failures(result, fail_on="high")

        self.assertTrue(any("high=" in failure for failure in failures))

    def test_gate_failures_flag_score_threshold(self) -> None:
        root = Path(__file__).resolve().parents[1] / "examples" / "sample-ai-service"
        result = scan(root)

        failures = gate_failures(result, fail_under_score=90)

        self.assertTrue(any("below required 90/100" in failure for failure in failures))

    def test_gate_failures_pass_arm_ready_sample(self) -> None:
        root = Path(__file__).resolve().parents[1] / "examples" / "arm-ready-ai-service"
        result = scan(root)

        failures = gate_failures(result, fail_on="high", fail_under_score=100)

        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()
