#!/usr/bin/env python3
# Copyright (c) 2026 hongan517
# SPDX-License-Identifier: MIT

"""Regression tests for the Lean forbidden-token scanner."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import scan_forbidden


class ForbiddenMatchTests(unittest.TestCase):
    def test_detects_sorry_in_code(self) -> None:
        text = "theorem bad : False := sorry"
        self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_additional_metaprogramming_tokens(self) -> None:
        tokens = [
            "macro_rules",
            "elab_rules",
            "run_tac",
            "mkSorry",
            "admitGoal",
            "addDecl",
            "axiomDecl",
            "trustCompiler",
            "ofReduceBool",
        ]
        for token in tokens:
            with self.subTest(token=token):
                self.assertEqual(len(scan_forbidden.forbidden_matches(f"#check {token}")), 1)

    def test_detects_guillemet_skip_kernel_option(self) -> None:
        texts = [
            "set_option «debug».skipKernelTC true",
            "set_option debug.«skipKernelTC» true",
            "set_option «debug».«skipKernelTC» true in\ntheorem ok : True := trivial",
            "set_option «debug.skipKernelTC» true",
            "set_option «debug.skipKernelTC» true in\ntheorem ok : True := trivial",
            "set_option«debug».«skipKernelTC» true",
            "set_option«debug».skipKernelTC true",
        ]
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_code_after_identifier_prime(self) -> None:
        texts = [
            "def f (x' : Char → Nat) : Nat := x' '\"'\ntheorem bad : False := sorry",
            "import Init\ninstance : SDiff Nat := ⟨fun a _ => a⟩\n"
            "example (x' : Nat) : x'\\ (by sorry : Nat) = x' := rfl",
        ]
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_metaprogramming_and_trusted_computation_tokens(self) -> None:
        tokens = [
            "run_meta",
            "run_elab",
            "command_elab",
            "term_elab",
            "addAndCompile",
            "addDeclCore",
            "thmDecl",
            "lcProof",
            "unsafeCast",
            "bv_decide",
        ]
        for token in tokens:
            with self.subTest(token=token):
                self.assertEqual(len(scan_forbidden.forbidden_matches(f"#check {token}")), 1)

    def test_detects_meta_syntax_and_tactic_attribute(self) -> None:
        texts = [
            "meta def forbidden : Nat := 0",
            "syntax \"forbidden\" : term",
            "@[tactic] meta def forbiddenTactic : TacticM Unit := pure ()",
        ]
        for text, expected in zip(texts, [1, 1, 2]):
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), expected)

    def test_detects_keyed_tactic_and_elaborator_attributes(self) -> None:
        texts = [
            "@[tactic Lean.Parser.Tactic.skip] def mySkip : Tactic := fun _ => pure ()",
            "attribute [tactic Lean.Parser.Tactic.skip] myTactic",
            "@[doElem_elab] def forbiddenElab := 1",
            "@[try_tactic] def forbiddenTry := 1",
            "@[grind_tactic] def forbiddenGrind := 1",
            "@[sym_simproc] def forbiddenSimproc := 1",
            "@[sym_dsimproc] def forbiddenDsimproc := 1",
            "@[sym_discharger] def forbiddenDischarger := 1",
        ]
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_initializers_and_io(self) -> None:
        texts = [
            ("initialize do IO.println \"x\"", 2),
            ("builtin_initialize do IO.Process.exit 0", 2),
            ("@[init] def forbiddenInit := 1", 1),
            ("attribute [init] forbiddenInit", 1),
        ]
        for text, expected in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), expected)

    def test_detects_native_decide_and_exit(self) -> None:
        texts = [
            "theorem bad : True := by decide +native",
            "#exit",
        ]
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_sorry_after_quote_char_literal(self) -> None:
        text = "def c : Char := '\"'\ntheorem bad : False := sorry"
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 2)

    def test_detects_sorry_after_backslash_char_literal(self) -> None:
        text = "def x : Char × Char × Char := ('\\\\', (sorry : Char), 'a')"
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 1)

    def test_detects_sorry_after_guillemet_comment_marker(self) -> None:
        text = "def «--» : Nat := 1\ntheorem bad : False := sorry"
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 2)

    def test_detects_sorry_after_raw_string(self) -> None:
        text = 'def s : String := r#"raw"#\ntheorem bad : False := sorry'
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 2)

    def test_detects_sorry_inside_interpolated_string(self) -> None:
        text = 'def s : String := s!"{show Nat from sorry}"'
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 1)

    def test_detects_sorry_after_nested_string_in_interpolation(self) -> None:
        text = 'def s : String := s!"{show Nat from (let x := "x"; sorry)}"'
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 1)

    def test_detects_m_interpolation(self) -> None:
        text = 'def s : String := m!"{show Nat from (let x := "x"; sorry)}"'
        self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_println_interpolation(self) -> None:
        text = 'def main : IO Unit := println! "{ (sorry : Nat) }"'
        self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 2)

    def test_detects_comment_separated_interpolation(self) -> None:
        texts = [
            'def s : String := s!/-c-/"{ (sorry : Nat) }"',
            'def s : String := s! -- c\n"{ (sorry : Nat) }"',
        ]
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(len(scan_forbidden.forbidden_matches(text)), 1)

    def test_detects_sorry_ax_inside_guillemet_identifier(self) -> None:
        text = "theorem bad : False := «sorryAx» False true"
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 1)

    def test_detects_multiline_skip_kernel_option(self) -> None:
        text = "set_option\ndebug.skipKernelTC true"
        matches = scan_forbidden.forbidden_matches(text)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], 1)

    def test_masks_nested_block_comments(self) -> None:
        text = "/- outer /- inner sorry -/ still -/\ntheorem ok : True := trivial"
        self.assertEqual(scan_forbidden.forbidden_matches(text), [])

    def test_masks_string_literals(self) -> None:
        text = 'def s : String := "sorry"\ntheorem ok : True := trivial'
        self.assertEqual(scan_forbidden.forbidden_matches(text), [])

    def test_masks_char_literals(self) -> None:
        text = "def c : Char := '\\''\ntheorem ok : True := trivial"
        self.assertEqual(scan_forbidden.forbidden_matches(text), [])

    def test_guillemet_identifier_without_forbidden_token_is_clean(self) -> None:
        text = "def «--» : Nat := 1\ntheorem ok : True := trivial"
        self.assertEqual(scan_forbidden.forbidden_matches(text), [])


class ScannerIntegrationTests(unittest.TestCase):
    def test_main_detects_bypass_and_excludes_dependency_tree(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / ".lake").mkdir()
            (root / ".lake" / "Ignored.lean").write_text(
                "theorem ignored : False := sorry", encoding="utf-8"
            )
            (root / "audit_evidence").mkdir()
            (root / "audit_evidence" / "CoreTheoremChecks.lean").write_text(
                "theorem auxiliary : False := sorry", encoding="utf-8"
            )
            (root / "Bad.lean").write_text(
                "def c : Char := '\"'\ntheorem bad : False := sorry",
                encoding="utf-8",
            )
            original_root = scan_forbidden.ROOT
            scan_forbidden.ROOT = root
            try:
                output = io.StringIO()
                with redirect_stdout(output):
                    exit_code = scan_forbidden.main()
            finally:
                scan_forbidden.ROOT = original_root
            self.assertEqual(exit_code, 1)
            self.assertIn("scanned_files=1", output.getvalue())
            self.assertIn("forbidden_matches=1", output.getvalue())
            self.assertIn("Bad.lean:2", output.getvalue())


if __name__ == "__main__":
    unittest.main()
