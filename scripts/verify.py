#!/usr/bin/env python3
"""Run the complete reproducible verification suite for this Lean project."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "docs" / "verification_logs"
EXCLUDED_DIRS = {".git", ".lake", ".venv", "node_modules", "venv"}
AXIOM_ALLOWLIST = {"propext", "Classical.choice", "Quot.sound"}
EXPECTED_AXIOM_SET = set(AXIOM_ALLOWLIST)
EXPECTED_AUDIT_COUNT = 28
EXPECTED_LEAN_FILE_COUNT = 12
EXPECTED_TEST_COUNT = 39
BUILD_TARGETS = [
    "CoerciveForms.Basic.Definitions",
    "CoerciveForms.Theory.Coercivity",
    "CoerciveForms.Theory.Injectivity",
    "CoerciveForms.Theory.Uniqueness",
    "CoerciveForms.Theory.Stability",
    "CoerciveForms.Examples.ScalarExample",
    "CoerciveForms.Examples.Counterexample",
    "CoerciveForms.Examples.NonSymmetricExample",
    "CoerciveForms",
    "Main",
]
AXIOM_LINE = re.compile(r"^'(.*)' depends on axioms: \[(.*)\]$")
AXIOM_EMPTY_LINE = re.compile(r"^'(.*)' does not depend on any axioms$")
WARNING_LINE = re.compile(r"\bwarning:", re.IGNORECASE)
TEST_COUNT_LINE = re.compile(r"^Ran (\d+) tests?\b", re.MULTILINE)
AUDIT_COMMAND = re.compile(r"^#print axioms\s+(\S+)\s*$", re.MULTILINE)
LEAN_ENV = os.environ.copy()
LEAN_ENV["LEAN_NUM_THREADS"] = "1"
LEAN_ENV.pop("LEAN_OPTIONS", None)


def lean_sources() -> list[Path]:
    files: list[Path] = []
    for directory, subdirectories, filenames in os.walk(ROOT):
        subdirectories[:] = [name for name in subdirectories if name not in EXCLUDED_DIRS]
        for filename in filenames:
            if filename.endswith(".lean"):
                path = Path(directory) / filename
                if path.is_file():
                    files.append(path)
    return sorted(files)


def run(command: list[str], log_path: Path) -> int:
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        env=LEAN_ENV,
    )
    log_path.write_text(result.stdout, encoding="utf-8")
    return result.returncode


def run_build(log_path: Path) -> int:
    """Build project modules serially to avoid concurrent Mathlib worker OOMs."""
    log_path.write_text("", encoding="utf-8")
    commands = [["lake", "build", target] for target in BUILD_TARGETS]
    commands.append(["lake", "build"])
    for command in commands:
        result = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            env=LEAN_ENV,
        )
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"$ {' '.join(command)}\n")
            handle.write(result.stdout)
            if not result.stdout.endswith("\n"):
                handle.write("\n")
        if result.returncode != 0:
            return result.returncode
    return 0


def check_lean_warnings(log_paths: list[Path]) -> list[str]:
    """Reject Lean warnings so proof escapes cannot hide behind exit code zero."""
    violations: list[str] = []
    for log_path in log_paths:
        for line_number, line in enumerate(
            log_path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if WARNING_LINE.search(line):
                violations.append(f"{log_path.name}:{line_number}: {line.strip()}")
    return violations


def check_expected_counts(sources: list[Path], tests_log: Path) -> list[str]:
    """Prevent silent loss of Lean sources or regression tests."""
    violations: list[str] = []
    if len(sources) != EXPECTED_LEAN_FILE_COUNT:
        violations.append(
            "Lean file count mismatch: "
            f"expected {EXPECTED_LEAN_FILE_COUNT}, found {len(sources)}"
        )
    match = TEST_COUNT_LINE.search(tests_log.read_text(encoding="utf-8"))
    if not match:
        violations.append("could not parse regression test count from tests.txt")
    elif int(match.group(1)) != EXPECTED_TEST_COUNT:
        violations.append(
            "regression test count mismatch: "
            f"expected {EXPECTED_TEST_COUNT}, found {match.group(1)}"
        )
    return violations


def expected_audited_declarations() -> list[str]:
    audit_source = (ROOT / "Audit.lean").read_text(encoding="utf-8")
    return AUDIT_COMMAND.findall(audit_source)


def check_axiom_allowlist(log_path: Path) -> tuple[list[str], int]:
    expected = expected_audited_declarations()
    observed: dict[str, set[str]] = {}
    violations: list[str] = []

    for line in log_path.read_text(encoding="utf-8").splitlines():
        match = AXIOM_LINE.match(line)
        if match:
            name, axioms_text = match.groups()
            axioms = {item.strip() for item in axioms_text.split(",") if item.strip()}
        else:
            empty_match = AXIOM_EMPTY_LINE.match(line)
            if empty_match:
                name = empty_match.group(1)
                axioms = set()
            else:
                if not line.strip():
                    continue
                if "depends on axioms:" in line or "does not depend on any axioms" in line:
                    violations.append(f"unparseable axiom line: {line}")
                else:
                    violations.append(f"unexpected output in axiom audit: {line}")
                continue
        if name in observed:
            violations.append(f"duplicate audit declaration: {name}")
        observed[name] = axioms
        unexpected = axioms - AXIOM_ALLOWLIST
        if unexpected:
            violations.append(f"{name}: unexpected axioms {sorted(unexpected)}")
        if not axioms:
            violations.append(f"{name}: empty axiom set is not allowed for pinned audits")
        elif axioms != EXPECTED_AXIOM_SET:
            violations.append(
                f"{name}: axiom set mismatch; expected {sorted(EXPECTED_AXIOM_SET)}, "
                f"found {sorted(axioms)}"
            )

    missing = sorted(set(expected) - set(observed))
    extra = sorted(set(observed) - set(expected))
    if missing:
        violations.append(f"missing audited declarations: {missing}")
    if extra:
        violations.append(f"unexpected audited declarations: {extra}")
    if len(expected) != len(set(expected)):
        violations.append("Audit.lean contains duplicate #print axioms commands")
    if not expected:
        violations.append("Audit.lean contains no #print axioms commands")
    if len(expected) != EXPECTED_AUDIT_COUNT:
        violations.append(
            "Audit.lean must contain exactly "
            f"{EXPECTED_AUDIT_COUNT} #print axioms commands; found {len(expected)}"
        )

    return violations, len(observed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-build",
        action="store_true",
        help="skip lake build (for example, after a separate CI build step)",
    )
    args = parser.parse_args()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    sources = lean_sources()
    if not sources:
        print("No project-owned Lean files found.", file=sys.stderr)
        return 1

    build_exit: int | None = None
    if not args.no_build:
        build_exit = run_build(LOG_DIR / "build.txt")

    scan_exit = run(
        [sys.executable, str(ROOT / "scripts" / "scan_forbidden.py")],
        LOG_DIR / "forbidden_scan.txt",
    )
    test_exit = run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "scripts",
            "-p",
            "test_*.py",
            "-v",
        ],
        LOG_DIR / "tests.txt",
    )
    axiom_exit = run(["lake", "env", "lean", "Audit.lean"], LOG_DIR / "axioms.txt")
    api_exit = run(["lake", "env", "lean", "ApiCheck.lean"], LOG_DIR / "api_checks.txt")

    single_log = LOG_DIR / "single_file.txt"
    single_exit = 0
    with single_log.open("w", encoding="utf-8") as handle:
        for path in sources:
            relative = path.relative_to(ROOT).as_posix()
            result = subprocess.run(
                ["lake", "env", "lean", relative],
                cwd=ROOT,
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
                env=LEAN_ENV,
            )
            handle.write(result.stdout)
            handle.write(f"{relative} exit={result.returncode}\n")
            if result.returncode != 0:
                single_exit = result.returncode
        handle.write(f"exit_codes={len(sources)} all_passed={'yes' if single_exit == 0 else 'no'}\n")

    axiom_violations, audited_count = check_axiom_allowlist(LOG_DIR / "axioms.txt")
    count_violations = check_expected_counts(sources, LOG_DIR / "tests.txt")
    warning_logs = [LOG_DIR / "axioms.txt", LOG_DIR / "api_checks.txt", single_log]
    if build_exit is not None or (LOG_DIR / "build.txt").exists():
        warning_logs.insert(0, LOG_DIR / "build.txt")
    warning_violations = check_lean_warnings(warning_logs)
    build_status = "skipped" if build_exit is None else str(build_exit)
    print(
        f"BUILD_EXIT={build_status} SCAN_EXIT={scan_exit} TEST_EXIT={test_exit} "
        f"AXIOM_EXIT={axiom_exit} API_EXIT={api_exit} SINGLE_FILE_EXIT={single_exit}"
    )
    print(f"lean_files={len(sources)}")
    print(f"audited_declarations={audited_count}")
    print(f"axiom_allowlist={','.join(sorted(AXIOM_ALLOWLIST))}")
    print(f"axiom_violations={len(axiom_violations)}")
    print(f"count_violations={len(count_violations)}")
    print(f"lean_warnings={len(warning_violations)}")

    failures: list[str] = []
    if build_exit not in (None, 0):
        failures.append(f"lake build failed with exit code {build_exit}")
    if scan_exit != 0:
        failures.append(f"forbidden scan failed with exit code {scan_exit}")
    if test_exit != 0:
        failures.append(f"regression tests failed with exit code {test_exit}")
    if axiom_exit != 0:
        failures.append(f"axiom audit command failed with exit code {axiom_exit}")
    if api_exit != 0:
        failures.append(f"API check failed with exit code {api_exit}")
    if single_exit != 0:
        failures.append(f"single-file checks failed with exit code {single_exit}")
    failures.extend(axiom_violations)
    failures.extend(count_violations)
    failures.extend(warning_violations)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        print(f"Logs: {LOG_DIR}", file=sys.stderr)
        return 1

    print("ALL_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
