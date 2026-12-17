#!/usr/bin/env python3
"""Regression tests for the verification driver's fail-closed gates."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import verify


class AxiomAuditTests(unittest.TestCase):
    def test_audit_declaration_count_is_pinned(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext]\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("exactly 28" in violation for violation in violations))

    def test_primed_declaration_name_is_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.bar'' depends on axioms: [propext]\n", encoding="utf-8"
            )
            with (
                patch.object(verify, "expected_audited_declarations", return_value=["Foo.bar'"]),
                patch.object(verify, "EXPECTED_AUDIT_COUNT", 1),
                patch.object(verify, "EXPECTED_AXIOM_SET", {"propext"}),
            ):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])

    def test_empty_axiom_set_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.bar'' does not depend on any axioms\n", encoding="utf-8"
            )
            with (
                patch.object(verify, "expected_audited_declarations", return_value=["Foo.bar'"]),
                patch.object(verify, "EXPECTED_AUDIT_COUNT", 1),
                patch.object(verify, "EXPECTED_AXIOM_SET", {"propext"}),
            ):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("empty axiom set" in violation for violation in violations))

    def test_unexpected_nonempty_axiom_set_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.bar' depends on axioms: [Classical.choice]\n", encoding="utf-8"
            )
            with (
                patch.object(verify, "expected_audited_declarations", return_value=["Foo.bar'"]),
                patch.object(verify, "EXPECTED_AUDIT_COUNT", 1),
                patch.object(verify, "EXPECTED_AXIOM_SET", {"propext"}),
            ):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("axiom set mismatch" in violation for violation in violations))

    def test_unexpected_audit_output_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext]\nunexpected output\n",
                encoding="utf-8",
            )
            with (
                patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]),
                patch.object(verify, "EXPECTED_AUDIT_COUNT", 1),
                patch.object(verify, "EXPECTED_AXIOM_SET", {"propext"}),
            ):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("unexpected output" in violation for violation in violations))

    def test_expected_axiom_set_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.bar'' depends on axioms: [propext]\n", encoding="utf-8"
            )
            with (
                patch.object(verify, "expected_audited_declarations", return_value=["Foo.bar'"]),
                patch.object(verify, "EXPECTED_AUDIT_COUNT", 1),
                patch.object(verify, "EXPECTED_AXIOM_SET", {"propext"}),
            ):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])


class WarningGateTests(unittest.TestCase):
    def test_warning_gate_rejects_sorry_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "build.txt"
            log_path.write_text(
                "Bad.lean:2: warning: declaration uses 'sorry'\n", encoding="utf-8"
            )
            violations = verify.check_lean_warnings([log_path])
            self.assertEqual(len(violations), 1)
            self.assertIn("build.txt:1", violations[0])

    def test_warning_gate_accepts_clean_log(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "build.txt"
            log_path.write_text("Build completed successfully.\n", encoding="utf-8")
            self.assertEqual(verify.check_lean_warnings([log_path]), [])


class CountGateTests(unittest.TestCase):
    def test_count_gate_accepts_expected_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "tests.txt"
            log_path.write_text("Ran 23 tests in 0.01s\n\nOK\n", encoding="utf-8")
            with (
                patch.object(verify, "EXPECTED_LEAN_FILE_COUNT", 12),
                patch.object(verify, "EXPECTED_TEST_COUNT", 23),
            ):
                violations = verify.check_expected_counts([Path(f"{index}.lean") for index in range(12)], log_path)
            self.assertEqual(violations, [])

    def test_count_gate_rejects_missing_lean_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "tests.txt"
            log_path.write_text("Ran 23 tests in 0.01s\n\nOK\n", encoding="utf-8")
            with (
                patch.object(verify, "EXPECTED_LEAN_FILE_COUNT", 12),
                patch.object(verify, "EXPECTED_TEST_COUNT", 23),
            ):
                violations = verify.check_expected_counts([Path(f"{index}.lean") for index in range(11)], log_path)
            self.assertTrue(any("Lean file count" in violation for violation in violations))

    def test_count_gate_rejects_missing_regression_test(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "tests.txt"
            log_path.write_text("Ran 22 tests in 0.01s\n\nOK\n", encoding="utf-8")
            with (
                patch.object(verify, "EXPECTED_LEAN_FILE_COUNT", 12),
                patch.object(verify, "EXPECTED_TEST_COUNT", 23),
            ):
                violations = verify.check_expected_counts([Path(f"{index}.lean") for index in range(12)], log_path)
            self.assertTrue(any("regression test count" in violation for violation in violations))


class BuildGateTests(unittest.TestCase):
    def test_build_runs_project_targets_one_at_a_time(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
            calls.append(command)
            return SimpleNamespace(returncode=0, stdout="ok\n")

        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "build.txt"
            with patch.object(verify.subprocess, "run", side_effect=fake_run):
                exit_code = verify.run_build(log_path)
            self.assertFalse(log_path.read_text(encoding="utf-8").endswith("\n\n"))

        expected_calls = [
            ["lake", "build", target] for target in verify.BUILD_TARGETS
        ] + [["lake", "build"]]
        self.assertEqual(calls, expected_calls)
        self.assertEqual(exit_code, 0)

    def test_build_stops_after_failed_target(self) -> None:
        calls: list[list[str]] = []

        def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
            calls.append(command)
            returncode = 1 if len(calls) == 2 else 0
            return SimpleNamespace(returncode=returncode, stdout="target failed\n")

        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "build.txt"
            with patch.object(verify.subprocess, "run", side_effect=fake_run):
                exit_code = verify.run_build(log_path)
            self.assertIn("target failed", log_path.read_text(encoding="utf-8"))

        self.assertEqual(len(calls), 2)
        self.assertEqual(exit_code, 1)


class CIConfigTests(unittest.TestCase):
    def test_ci_runs_full_verification_driver(self) -> None:
        workflow = (verify.ROOT / ".github" / "workflows" / "ci.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("build: false", workflow)
        self.assertIn("run: python3 scripts/verify.py", workflow)
        self.assertNotIn("python3 scripts/verify.py --no-build", workflow)


if __name__ == "__main__":
    unittest.main()
