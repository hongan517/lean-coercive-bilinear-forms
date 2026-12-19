#!/usr/bin/env python3
# Copyright (c) 2026 hongan517
# SPDX-License-Identifier: MIT

"""Scan project-owned Lean sources for forbidden proof escapes.

The scanner is a lexical guard, not a complete proof-escape analyzer. It masks
comments and non-interpolated literals, then searches executable-looking source
text for proof escapes, initializers/IO, and unrelated metaprogramming
constructs. Guillemet-quoted names and brace-containing strings are scanned
conservatively because they can alias or contain proof escapes.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git",
    ".lake",
    ".venv",
    "node_modules",
    "venv",
    "audit_evidence",
}
PATTERN = re.compile(
    r"\b(?:sorry|admit|axiom|sorryAx|native_decide|unsafe|opaque|"
    r"implemented_by|run_cmd|run_tac|run_meta|run_elab|macro|macro_rules|"
    r"elab|elab_rules|command_elab|term_elab|mkSorry|admitGoal|addDecl|"
    r"addDeclCore|addAndCompile|axiomDecl|thmDecl|trustCompiler|ofReduceBool|"
    r"lcProof|unsafeCast|bv_decide|meta|syntax|partial|extern|"
    r"tactic|doElem_elab|try_tactic|grind_tactic|sym_simproc|sym_dsimproc|"
    r"sym_discharger|initialize|builtin_initialize|init|IO)\b"
    r"|@\s*\[\s*tactic\s*\]"
    r"|#\s*(?:eval|exit)\b"
    r"|\bdecide\s*\+\s*native\b"
    r"|set_option\s*«\s*debug\s*\.\s*skipKernelTC\s*»"
    r"|set_option\s*(?:«\s*debug\s*»|debug)\s*\.\s*"
    r"(?:«\s*skipKernelTC\s*»|skipKernelTC)(?!\w)"
)


def lean_sources() -> list[Path]:
    """Discover project-owned Lean files while excluding dependency/build trees."""
    files: list[Path] = []
    for directory, subdirectories, filenames in os.walk(ROOT):
        subdirectories[:] = [name for name in subdirectories if name not in EXCLUDED_DIRS]
        for filename in filenames:
            if filename.endswith(".lean"):
                path = Path(directory) / filename
                if path.is_file():
                    files.append(path)
    return sorted(files)


def _raw_string_end(text: str, index: int) -> int | None:
    """Return the end of a Lean raw string starting at ``index``, if any."""
    cursor = index + 1
    while cursor < len(text) and text[cursor] == "#":
        cursor += 1
    if cursor >= len(text) or text[cursor] != '"':
        return None
    closing = '"' + "#" * (cursor - index - 1)
    end = text.find(closing, cursor + 1)
    return len(text) if end == -1 else end + len(closing)


def _is_identifier_char(char: str) -> bool:
    """Return whether ``char`` can continue a Lean identifier or prime."""
    return char.isalnum() or char in "_'"


def _char_literal_end(text: str, index: int) -> int | None:
    """Return the end of a Lean character literal starting at ``index``, if any."""
    if index > 0 and _is_identifier_char(text[index - 1]):
        return None
    if index + 1 >= len(text) or text[index + 1] in "\r\n":
        return None
    if text[index + 1] == "\\":
        # Skip the backslash and exactly one escaped character. In particular,
        # for the backslash character literal `'\\'` the second backslash is
        # the escaped character, and the following quote is the terminator.
        cursor = index + 3
        while cursor < len(text):
            if text[cursor] == "'":
                return cursor + 1
            if text[cursor] in "\r\n":
                return None
            cursor += 1
        return None
    if (
        index + 2 < len(text)
        and text[index + 1] != "'"
        and text[index + 2] == "'"
    ):
        return index + 3
    return None


def _string_end(text: str, index: int) -> int:
    """Return the end of an ordinary Lean string starting at ``index``."""
    cursor = index + 1
    while cursor < len(text):
        if text[cursor] == "\\":
            cursor += 2
        elif text[cursor] == '"':
            return cursor + 1
        else:
            cursor += 1
    return len(text)


def _interpolation_end(text: str, index: int) -> int:
    """Return the end of a `{...}` interpolation body, including its brace."""
    depth = 1
    cursor = index
    while cursor < len(text):
        if text[cursor] == '"':
            end = _string_end(text, cursor)
            if "{" in text[cursor:end]:
                cursor = _interpolated_string_end(text, cursor)
            else:
                cursor = end
            continue
        if text[cursor] == "'":
            end = _char_literal_end(text, cursor)
            if end is not None:
                cursor = end
                continue
        if text[cursor] == "«":
            end = text.find("»", cursor + 1)
            cursor = len(text) if end == -1 else end + 1
            continue
        if text[cursor] == "r":
            end = _raw_string_end(text, cursor)
            if end is not None:
                cursor = end
                continue
        if text.startswith("--", cursor):
            end = text.find("\n", cursor)
            cursor = len(text) if end == -1 else end
            continue
        if text.startswith("/-", cursor):
            depth_comment = 1
            cursor += 2
            while cursor < len(text) and depth_comment:
                if text.startswith("/-", cursor):
                    depth_comment += 1
                    cursor += 2
                elif text.startswith("-/", cursor):
                    depth_comment -= 1
                    cursor += 2
                else:
                    cursor += 1
            continue
        if text[cursor] == "{":
            depth += 1
        elif text[cursor] == "}":
            depth -= 1
            if depth == 0:
                return cursor + 1
        cursor += 1
    return len(text)


def _interpolated_string_end(text: str, index: int) -> int:
    """Return the end of a Lean interpolated string starting at ``index``."""
    cursor = index + 1
    while cursor < len(text):
        if text[cursor] == "\\":
            cursor += 2
        elif text[cursor] == '"':
            return cursor + 1
        elif text[cursor] == "{":
            cursor = _interpolation_end(text, cursor + 1)
        else:
            cursor += 1
    return len(text)


def mask_non_code(text: str) -> str:
    """Replace comments and literals with spaces, preserving newlines.

    Lean has several lexical forms that can contain comment-like or quote-like
    text: character literals, guillemet-quoted identifiers, and raw strings.
    They must be recognized before comment and string markers are considered.
    Guillemet-quoted names are skipped lexically but not masked because they can
    alias existing proof escapes such as `«sorryAx»`. Brace-containing strings
    are deliberately left unmasked because they may be interpolations whose brace
    expressions contain proof escapes; these choices can produce conservative
    false positives.
    """
    masked = list(text)
    index = 0
    length = len(text)

    def blank(start: int, stop: int) -> None:
        for position in range(start, stop):
            if masked[position] != "\n":
                masked[position] = " "

    while index < length:
        if text[index] == "r":
            end = _raw_string_end(text, index)
            if end is not None:
                blank(index, end)
                index = end
                continue
        if text[index] == "«":
            end = text.find("»", index + 1)
            end = length if end == -1 else end + 1
            # Quoted identifiers can name existing proof escapes, for example
            # `«sorryAx»`. Skip their delimiters lexically but scan the name.
            index = end
            continue
        if text[index] == "'":
            end = _char_literal_end(text, index)
            if end is not None:
                blank(index, end)
                index = end
                continue
        if text.startswith("--", index):
            end = text.find("\n", index)
            if end == -1:
                end = length
            blank(index, end)
            index = end
            continue
        if text.startswith("/-", index):
            start = index
            depth = 1
            index += 2
            while index < length and depth:
                if text.startswith("/-", index):
                    depth += 1
                    index += 2
                elif text.startswith("-/", index):
                    depth -= 1
                    index += 2
                else:
                    index += 1
            blank(start, index)
            continue
        if text[index] == '"':
            end = _string_end(text, index)
            if "{" in text[index:end]:
                # Any brace-containing string may be an interpolation, even
                # when the prefix is m!, println!, or separated by comments.
                # Scan it conservatively instead of masking possible code.
                index = _interpolated_string_end(text, index)
            else:
                blank(index, end)
                index = end
            continue
        index += 1

    return "".join(masked)


def forbidden_matches(text: str) -> list[tuple[int, str]]:
    """Return ``(line_number, line_text)`` for forbidden tokens in code."""
    masked = mask_non_code(text)
    matches: list[tuple[int, str]] = []
    for match in PATTERN.finditer(masked):
        line_number = masked.count("\n", 0, match.start()) + 1
        line_start = masked.rfind("\n", 0, match.start()) + 1
        line_end = masked.find("\n", match.start())
        if line_end == -1:
            line_end = len(masked)
        matches.append((line_number, masked[line_start:line_end].strip()))
    return matches


def main() -> int:
    findings: list[str] = []
    sources = lean_sources()
    for path in sources:
        text = path.read_text(encoding="utf-8")
        for line_number, line in forbidden_matches(text):
            findings.append(f"{path.relative_to(ROOT)}:{line_number}:{line}")
    print(f"scanned_files={len(sources)}")
    print(f"forbidden_matches={len(findings)}")
    for finding in findings:
        print(finding)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
