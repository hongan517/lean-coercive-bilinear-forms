#!/usr/bin/env python3
"""Scan project-owned Lean sources for forbidden proof escapes."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"\b(?:sorry|admit|axiom|sorryAx)\b")


def lean_sources() -> list[Path]:
    files = [ROOT / "Main.lean", ROOT / "CoerciveForms.lean", ROOT / "Audit.lean", ROOT / "ApiCheck.lean"]
    files.extend(sorted((ROOT / "CoerciveForms").rglob("*.lean")))
    return [path for path in files if path.is_file()]


def main() -> int:
    findings: list[str] = []
    sources = lean_sources()
    for path in sources:
        text = path.read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if PATTERN.search(line):
                findings.append(f"{path.relative_to(ROOT)}:{line_number}:{line.strip()}")
    print(f"scanned_files={len(sources)}")
    print(f"forbidden_matches={len(findings)}")
    for finding in findings:
        print(finding)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
