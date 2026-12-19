#!/usr/bin/env python3
# Copyright (c) 2026 hongan517
# SPDX-License-Identifier: MIT

"""Regression tests for the verification driver's fail-closed gates."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import verify


class AxiomAuditTests(unittest.TestCase):
    def test_all_allowed_axioms_are_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext, Classical.choice, Quot.sound]\n",
                encoding="utf-8",
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])

    def test_partial_allowed_axiom_set_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext]\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])

    def test_empty_axiom_set_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' does not depend on any axioms\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])

    def test_axiom_outside_allowlist_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext, sorryAx]\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("unexpected axioms" in violation for violation in violations))

    def test_unexpected_audit_output_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' depends on axioms: [propext]\nunexpected output\n",
                encoding="utf-8",
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertTrue(any("unexpected output" in violation for violation in violations))

    def test_malformed_axiom_lists_are_rejected(self) -> None:
        malformed = [
            "'Foo.a' depends on axioms: []\n",
            "'Foo.a' depends on axioms: [propext,]\n",
            "'Foo.a' depends on axioms: [propext, propext]\n",
        ]
        for text in malformed:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temporary_directory:
                log_path = Path(temporary_directory) / "axioms.txt"
                log_path.write_text(text, encoding="utf-8")
                with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                    with self.assertRaises(ValueError):
                        verify.check_axiom_allowlist(log_path)

    def test_primed_declaration_name_is_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.bar'' depends on axioms: [propext]\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.bar'"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])

    def test_audit_count_is_not_pinned(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "axioms.txt"
            log_path.write_text(
                "'Foo.a' does not depend on any axioms\n", encoding="utf-8"
            )
            with patch.object(verify, "expected_audited_declarations", return_value=["Foo.a"]):
                violations, count = verify.check_axiom_allowlist(log_path)
            self.assertEqual(count, 1)
            self.assertEqual(violations, [])


class TheoremCoverageTests(unittest.TestCase):
    def test_lean_sources_excludes_audit_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "Formal.lean").write_text("theorem ok : True := trivial\n", encoding="utf-8")
            (root / "audit_evidence").mkdir()
            (root / "audit_evidence" / "Auxiliary.lean").write_text(
                "theorem auxiliary : True := trivial\n", encoding="utf-8"
            )
            with patch.object(verify, "ROOT", root):
                sources = verify.lean_sources()
            self.assertEqual([path.name for path in sources], ["Formal.lean"])

    def test_normal_project_passes_with_explicit_exclusion(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a", "Foo.b", "Foo.helper"},
            {"Foo.a", "Foo.b"},
            {"Foo.helper": "definitional helper"},
        )
        self.assertEqual(violations, [])

    def test_new_unaudited_public_theorem_fails(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a", "Foo.b", "Foo.new"},
            {"Foo.a", "Foo.b"},
            {},
        )
        self.assertTrue(any("missing audited theorems" in item for item in violations))
        self.assertTrue(any("Foo.new" in item for item in violations))

    def test_new_public_theorem_passes_after_audit_entry_is_added(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a", "Foo.b", "Foo.new"},
            {"Foo.a", "Foo.b", "Foo.new"},
            {},
        )
        self.assertEqual(violations, [])

    def test_deleted_audited_theorem_with_stale_audit_entry_fails(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a", "Foo.b"},
            {"Foo.a", "Foo.b", "Foo.deleted"},
            {},
        )
        self.assertTrue(any("unexpected audited theorems" in item for item in violations))
        self.assertTrue(any("Foo.deleted" in item for item in violations))

    def test_stale_exclusion_fails(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a"},
            {"Foo.a"},
            {"Foo.deleted": "stale helper"},
        )
        self.assertTrue(any("stale audit exclusions" in item for item in violations))

    def test_excluded_theorem_must_not_also_be_audited(self) -> None:
        violations = verify.check_theorem_coverage(
            {"Foo.a"},
            {"Foo.a"},
            {"Foo.a": "helper"},
        )
        self.assertTrue(any("unexpected audited theorems" in item for item in violations))

    def test_formal_source_modules_exclude_audit_tooling(self) -> None:
        modules = verify.formal_source_modules(verify.lean_sources())
        self.assertIn("CoerciveForms", modules)
        self.assertIn("CoerciveForms.Theory.Stability", modules)
        self.assertIn("Main", modules)
        self.assertNotIn("Audit", modules)
        self.assertNotIn("ApiCheck", modules)

    def test_coverage_program_imports_every_formal_module(self) -> None:
        program = verify.render_coverage_program(["CoerciveForms", "Main"])
        self.assertIn("import CoerciveForms", program)
        self.assertIn("import Main", program)
        self.assertIn("`CoerciveForms", program)
        self.assertIn("`Main", program)
        self.assertNotIn("{{IMPORTS}}", program)
        self.assertNotIn("{{MODULES}}", program)

    def test_coverage_output_parser_accepts_consistent_output(self) -> None:
        output = (
            "MODULE\tCoerciveForms\n"
            "THEOREM\tCoerciveForms.a\tCoerciveForms\n"
            "SUMMARY\tdiscovered=1\n"
        )
        discovered, violations = verify.parse_coverage_output(
            output, {"CoerciveForms"}
        )
        self.assertEqual(discovered, {"CoerciveForms.a": "CoerciveForms"})
        self.assertEqual(violations, [])

    def test_coverage_output_parser_rejects_duplicate_summary(self) -> None:
        output = (
            "MODULE\tCoerciveForms\n"
            "THEOREM\tCoerciveForms.a\tCoerciveForms\n"
            "SUMMARY\tdiscovered=1\n"
            "SUMMARY\tdiscovered=1\n"
        )
        with self.assertRaises(ValueError):
            verify.parse_coverage_output(output, {"CoerciveForms"})

    def test_coverage_output_parser_rejects_unexpected_output(self) -> None:
        output = (
            "MODULE\tCoerciveForms\n"
            "THEOREM\tCoerciveForms.a\tCoerciveForms\n"
            "unexpected output\n"
            "SUMMARY\tdiscovered=1\n"
        )
        _, violations = verify.parse_coverage_output(output, {"CoerciveForms"})
        self.assertTrue(any("unexpected coverage output" in item for item in violations))

    def test_audit_exclusion_reasons_are_required(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "audit_exclusions.json"
            path.write_text('{"Foo.helper": ""}', encoding="utf-8")
            with self.assertRaises(ValueError):
                verify.load_audit_exclusions(path)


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
