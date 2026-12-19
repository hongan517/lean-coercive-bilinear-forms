#!/usr/bin/env python3
# Copyright (c) 2026 hongan517
# SPDX-License-Identifier: MIT

"""Run the complete reproducible verification suite for this Lean project."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "docs" / "verification_logs"
EXCLUDED_DIRS = {".git", ".lake", ".venv", "node_modules", "venv", "audit_evidence"}
AXIOM_ALLOWLIST = {"propext", "Classical.choice", "Quot.sound"}
EXPECTED_LEAN_FILE_COUNT = 12
EXPECTED_TEST_COUNT = 54
AUDIT_TOOLING_FILES = {"Audit.lean", "ApiCheck.lean"}
AUDIT_EXCLUSIONS_PATH = ROOT / "scripts" / "audit_exclusions.json"
COVERAGE_TEMPLATE_PATH = ROOT / "scripts" / "audit_coverage.lean.in"
MODULE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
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
AXIOM_LINE = re.compile(r"^'(.*)' depends on axioms: (\[.*\])$")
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


def formal_source_modules(sources: list[Path]) -> list[str]:
    """Return module names for mathematical sources, excluding audit tooling."""
    modules: list[str] = []
    for path in sources:
        relative = path.relative_to(ROOT)
        if relative.as_posix() in AUDIT_TOOLING_FILES:
            continue
        module = ".".join(relative.with_suffix("").parts)
        if not MODULE_NAME.fullmatch(module):
            raise ValueError(f"unsupported Lean module name: {module}")
        modules.append(module)
    return sorted(set(modules))


def render_coverage_program(modules: list[str]) -> str:
    """Render the Lean environment inspector for the given formal modules."""
    if not modules:
        raise ValueError("no formal source modules found")
    for module in modules:
        if not MODULE_NAME.fullmatch(module):
            raise ValueError(f"unsupported Lean module name: {module}")
    template = COVERAGE_TEMPLATE_PATH.read_text(encoding="utf-8")
    imports = "\n".join(f"import {module}" for module in modules)
    module_literals = ", ".join(f"`{module}" for module in modules)
    program = template.replace("{{IMPORTS}}", imports).replace("{{MODULES}}", module_literals)
    if "{{IMPORTS}}" in program or "{{MODULES}}" in program:
        raise ValueError("unrendered placeholder in theorem coverage program")
    return program


def parse_coverage_output(
    text: str, expected_modules: set[str]
) -> tuple[dict[str, str], list[str]]:
    """Parse the strict Lean coverage protocol and reject partial output."""
    discovered: dict[str, str] = {}
    seen_modules: set[str] = set()
    violations: list[str] = []
    summary_count: int | None = None

    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) == 2 and fields[0] == "MODULE":
            module = fields[1]
            if module in seen_modules:
                violations.append(f"duplicate coverage module: {module}")
            seen_modules.add(module)
        elif len(fields) == 3 and fields[0] == "THEOREM":
            name, module = fields[1], fields[2]
            if name in discovered:
                violations.append(f"duplicate discovered theorem: {name}")
            if module not in expected_modules:
                violations.append(
                    f"theorem {name} reported from unexpected module: {module}"
                )
            discovered[name] = module
        elif len(fields) == 2 and fields[0] == "SUMMARY":
            if summary_count is not None:
                raise ValueError("duplicate coverage summary")
            match = re.fullmatch(r"discovered=(\d+)", fields[1])
            if not match:
                violations.append(f"invalid coverage summary: {line}")
            else:
                summary_count = int(match.group(1))
        else:
            violations.append(f"unexpected coverage output at line {line_number}: {line}")

    missing_modules = sorted(expected_modules - seen_modules)
    extra_modules = sorted(seen_modules - expected_modules)
    if missing_modules:
        violations.append(f"missing coverage modules: {missing_modules}")
    if extra_modules:
        violations.append(f"unexpected coverage modules: {extra_modules}")
    if summary_count is None:
        violations.append("missing coverage summary")
    elif summary_count != len(discovered):
        violations.append(
            f"coverage summary count mismatch: expected {summary_count}, "
            f"found {len(discovered)}"
        )
    return discovered, violations


def load_audit_exclusions(path: Path = AUDIT_EXCLUSIONS_PATH) -> dict[str, str]:
    """Load exact-name theorem exclusions and require an auditable reason."""

    def reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate audit exclusion: {key}")
            result[key] = value
        return result

    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)
    if not isinstance(data, dict):
        raise ValueError("audit exclusions must be a JSON object")
    exclusions: dict[str, str] = {}
    for name, reason in data.items():
        if not isinstance(name, str) or not name or any(char.isspace() for char in name):
            raise ValueError(f"invalid audit exclusion name: {name!r}")
        if "*" in name:
            raise ValueError(f"audit exclusions must use exact names: {name}")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"audit exclusion requires a reason: {name}")
        exclusions[name] = reason
    return exclusions


def check_theorem_coverage(
    discovered: set[str], audited: set[str], exclusions: dict[str, str]
) -> list[str]:
    """Require exact equality after applying explicit, inspectable exclusions."""
    violations: list[str] = []
    excluded = set(exclusions)
    stale_exclusions = sorted(excluded - discovered)
    if stale_exclusions:
        violations.append(f"stale audit exclusions: {stale_exclusions}")

    required = discovered - excluded
    missing = sorted(required - audited)
    extra = sorted(audited - required)
    if missing:
        violations.append(f"missing audited theorems: {missing}")
    if extra:
        violations.append(f"unexpected audited theorems: {extra}")
    return violations


def run_theorem_coverage(
    log_path: Path, sources: list[Path]
) -> tuple[int, dict[str, str], list[str]]:
    """Inspect the compiled Lean environment instead of regex-parsing theorems."""
    modules = formal_source_modules(sources)
    program = render_coverage_program(modules)
    program_log = log_path.with_name("theorem_coverage_program.txt")
    program_log.write_text(program, encoding="utf-8")

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".lean", delete=False
        ) as handle:
            handle.write(program)
            temporary_path = Path(handle.name)
        exit_code = run(["lake", "env", "lean", str(temporary_path)], log_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    raw_output = log_path.read_text(encoding="utf-8")
    header = (
        "$ lake env lean <generated theorem coverage program>\n"
        f"formal_source_modules={','.join(modules)}\n"
    )
    log_path.write_text(header + raw_output, encoding="utf-8")
    if exit_code != 0:
        return exit_code, {}, [f"theorem coverage command failed with exit code {exit_code}"]

    discovered, violations = parse_coverage_output(raw_output, set(modules))
    return exit_code, discovered, violations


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
            if not (axioms_text.startswith("[") and axioms_text.endswith("]")):
                raise ValueError(f"malformed axiom list for {name}: {axioms_text}")
            items = [item.strip() for item in axioms_text[1:-1].split(",")]
            if not items or any(not item or any(char.isspace() for char in item) for item in items):
                raise ValueError(f"malformed axiom list for {name}: {axioms_text}")
            if len(items) != len(set(items)):
                raise ValueError(f"duplicate axioms in audit record for {name}: {axioms_text}")
            axioms = set(items)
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
    coverage_exit, discovered_theorems, coverage_violations = run_theorem_coverage(
        LOG_DIR / "theorem_coverage.txt", sources
    )
    try:
        audit_exclusions = load_audit_exclusions()
    except (OSError, ValueError) as error:
        audit_exclusions = {}
        coverage_violations.append(f"could not load audit exclusions: {error}")
    else:
        if coverage_exit == 0:
            coverage_violations.extend(
                check_theorem_coverage(
                    set(discovered_theorems),
                    set(expected_audited_declarations()),
                    audit_exclusions,
                )
            )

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
    warning_logs = [
        LOG_DIR / "axioms.txt",
        LOG_DIR / "api_checks.txt",
        LOG_DIR / "theorem_coverage.txt",
        single_log,
    ]
    if build_exit is not None or (LOG_DIR / "build.txt").exists():
        warning_logs.insert(0, LOG_DIR / "build.txt")
    warning_violations = check_lean_warnings(warning_logs)
    build_status = "skipped" if build_exit is None else str(build_exit)
    print(
        f"BUILD_EXIT={build_status} SCAN_EXIT={scan_exit} TEST_EXIT={test_exit} "
        f"AXIOM_EXIT={axiom_exit} API_EXIT={api_exit} SINGLE_FILE_EXIT={single_exit} "
        f"COVERAGE_EXIT={coverage_exit}"
    )
    print(f"lean_files={len(sources)}")
    print(f"audited_declarations={audited_count}")
    print(f"discovered_public_theorems={len(discovered_theorems)}")
    print(f"audit_exclusions={len(audit_exclusions)}")
    print(f"axiom_allowlist={','.join(sorted(AXIOM_ALLOWLIST))}")
    print(f"axiom_violations={len(axiom_violations)}")
    print(f"coverage_violations={len(coverage_violations)}")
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
    if coverage_exit != 0:
        failures.append(f"theorem coverage check failed with exit code {coverage_exit}")
    if single_exit != 0:
        failures.append(f"single-file checks failed with exit code {single_exit}")
    failures.extend(axiom_violations)
    failures.extend(coverage_violations)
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
