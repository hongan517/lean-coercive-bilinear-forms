# Verification Report

- **Date:** 2026-12-18
- **Project:** `lean-coercive-bilinear-forms`
- **Lean toolchain:** `leanprover/lean4:v4.33.1`
- **Mathlib:** `v4.33.1`
- **Mathlib manifest revision:** `0df444a360eaa60ab8c11dca51a86af692955474`

## 1. Summary

The project builds successfully from a clean project build directory. All 12 project-owned Lean files pass individual checks. The forbidden-proof scan reports no matches and excludes the auxiliary `audit_evidence/` directory. The axiom audit covers the 28 declarations listed in `Audit.lean`; the verification script asserts that the requested and observed declaration sets match, requires every reported axiom set to be a subset of `propext`, `Classical.choice`, and `Quot.sound`, accepts empty and partial standard-axiom sets, rejects allowlist-external axioms, and rejects unexpected audit output. A Lean-environment coverage check discovers 33 public theorem constants in the formal project modules, applies 5 exact-name exclusions with recorded reasons, and confirms that the remaining 28 are exactly the declarations requested by `Audit.lean`. All 54 scanner/verifier regression tests pass. The driver also pins 12 project-owned Lean files and 54 regression tests, clears ambient `LEAN_OPTIONS`, and checks existing build logs in `--no-build` mode. No Lean warning is present in the checked logs.

Stage B and the subsequent engineering fixes made only engineering, documentation, comment/header, and verification-evidence changes. They did not change the core mathematical definitions, theorem statements, typeclass assumptions, or proof logic.

These checks establish Lean kernel acceptance of the stated propositions and absence of the scanned proof escapes. They do not replace mathematical review of whether the statements faithfully encode the intended mathematics.

## 2. Environment and reproducibility

The versions are pinned by:

- `lean-toolchain`
- `lakefile.toml`
- `lake-manifest.json`

The project imports focused Mathlib modules rather than the whole `Mathlib` umbrella. The verification script sets `LEAN_NUM_THREADS=1` and builds project modules in dependency order with one `lake build <target>` invocation at a time before the aggregate build, preventing concurrent Mathlib workers from exhausting memory. It removes ambient `LEAN_OPTIONS` so host-specific options cannot change warning or elaboration behavior.

Primary reproduction command:

```bash
python scripts/verify.py
```

On Windows, use `py` instead of `python` if that is the available launcher. Avoid `lake update` when reproducing the locked dependency graph.

## 3. Executed checks

### 3.1 Clean full build

The existing `.lake/build` directory was moved aside before this run, so all project modules were rebuilt rather than replayed.

Command:

```bash
python scripts/verify.py
```

The build phase invokes `lake build <target>` serially for each entry in `BUILD_TARGETS`, in dependency order, and then runs the aggregate `lake build`. This avoids concurrent Mathlib workers exhausting memory; `LEAN_NUM_THREADS=1` is also set for every subprocess.

Final aggregate result:

```text
$ lake build
Build completed successfully (1864 jobs).
```

Measured from `docs/verification_logs/build.txt`:

```text
built=10
replayed=0
warnings=0
errors=0
```

All 11 serialized Lake invocations exited successfully. Exit code: `0`.

Full output: `docs/verification_logs/build.txt`.

### 3.2 Single-file checks

Command pattern:

```bash
lake env lean <file>
```

All 12 project-owned Lean files were checked individually:

```text
exit_codes=12 all_passed=yes
```

The files are the eight library modules, the aggregate import, `Main.lean`, `Audit.lean`, and `ApiCheck.lean`.

Full output: `docs/verification_logs/single_file.txt`.

### 3.3 Forbidden proof escape scan

Command:

```bash
python scripts/scan_forbidden.py
```

Result:

```text
scanned_files=12
forbidden_matches=0
```

Exit code: `0`.

The scanner discovers project-owned Lean files dynamically, excludes dependency/build directories and the auxiliary `audit_evidence/` directory, masks comments, non-interpolated string literals, character literals, and raw strings, and scans the whole masked source so multi-line options are not missed. Character literals are recognized only at token boundaries with a valid body, so identifier primes cannot hide later code. Guillemet-quoted names are skipped lexically but scanned because they can alias proof escapes such as `«sorryAx»`; every brace-containing string is scanned conservatively regardless of prefix because it may be an interpolation. It checks for, among other tokens, `sorry`, `admit`, `axiom`, `sorryAx`, `native_decide`, `unsafe`, `opaque`, `implemented_by`, `run_cmd`, `run_tac`, `run_meta`, `run_elab`, `macro`, `macro_rules`, `elab`, `elab_rules`, `command_elab`, `term_elab`, `mkSorry`, `admitGoal`, `addDecl`, `addDeclCore`, `addAndCompile`, `axiomDecl`, `thmDecl`, `trustCompiler`, `ofReduceBool`, `lcProof`, `unsafeCast`, `bv_decide`, `meta`, `syntax`, `partial`, `extern`, keyed tactic/elaborator attributes, `initialize`, `builtin_initialize`, `init`, `IO`, `#eval`, `#exit`, `decide +native`, and `debug.skipKernelTC` including guillemet-quoted option components with or without whitespace. It is a lexical guard, not a complete proof-escape analyzer; the axiom audit below is the stronger kernel-level check.

Full output: `docs/verification_logs/forbidden_scan.txt`.

### 3.4 Axiom audit and allowlist assertion

Command:

```bash
lake env lean Audit.lean
```

Result: exit code `0`.

The audit covers the 28 declarations listed in `Audit.lean`. These are exactly the public theorem constants that remain after applying the explicit exclusions described in section 3.5. They include the diagonal coercivity results, Mathlib bridge lemmas, first-variable kernel theorem, weak-solution subtraction and uniqueness, both stability forms, scalar and zero-form results, nonsymmetric helper lemmas, and both variable-order witnesses.

Every audited declaration currently reports:

```text
[propext, Classical.choice, Quot.sound]
```

`scripts/verify.py` additionally:

- extracts the expected declaration names from `Audit.lean`;
- compares them with the declarations actually reported by Lean;
- rejects missing, duplicate, or unexpected declarations;
- rejects unexpected nonempty output lines in the axiom audit log;
- requires each reported axiom set to be a subset of `propext`, `Classical.choice`, and `Quot.sound`;
- accepts empty and partial standard-axiom sets, while rejecting any allowlist-external axiom.

Full output: `docs/verification_logs/axioms.txt`.

### 3.5 Lean-environment theorem coverage

Command pattern:

```bash
lake env lean <generated coverage program>
```

`scripts/verify.py` renders `scripts/audit_coverage.lean.in` with imports for every formal project module, runs it against the compiled Lean environment, and parses a strict `MODULE` / `THEOREM` / `SUMMARY` protocol. The Lean program inspects `ConstantInfo.isTheorem` values in the imported module data and excludes internal/private names. It does not regex-parse theorem statements.

Result:

```text
formal_modules=10
discovered_public_theorems=33
audit_exclusions=5
required_audited_theorems=28
audited_declarations=28
coverage_violations=0
```

The five exact-name exclusions in `scripts/audit_exclusions.json` are the two `IsCoercive` structure projections and three definitional helper equations. Each exclusion has a mandatory reason. The coverage check fails for a newly added unaudited public theorem, a deleted or renamed theorem with a stale `Audit.lean` entry, an excluded theorem that is also audited, or a stale exclusion.

Full outputs: `docs/verification_logs/theorem_coverage.txt` and `docs/verification_logs/theorem_coverage_program.txt`.

### 3.6 Scanner and verifier regression tests

Command:

```bash
python -m unittest discover -s scripts -p 'test_*.py' -v
```

Result:

```text
Ran 54 tests
OK
```

Exit code: `0`. The tests cover ordinary forbidden tokens, metaprogramming and trusted-computation tokens, guillemet-quoted `debug.skipKernelTC` components with or without whitespace, identifier-prime character-literal and backslash bypasses, keyed tactic/elaborator attributes, initializers and IO, nested comments, string and character literals including the backslash character, brace-containing interpolation forms including `m!`, `println!`, comment-separated prefixes, and nested strings, guillemet-quoted identifiers including `«sorryAx»`, raw strings, multi-line `set_option` handling, dynamic discovery with dependency-tree and `audit_evidence/` exclusion, full/partial/empty/forbidden axiom sets, malformed axiom lists, unexpected audit output, primed declaration names, Lean-environment coverage rendering and strict output parsing including duplicate-summary rejection, explicit exclusion validation, missing and stale theorem audits, source/test count gates, serialized build sequencing, early build failure, CI driver configuration, and the Lean-warning gate.

Full output: `docs/verification_logs/tests.txt`.

### 3.7 API declaration checks

Command:

```bash
lake env lean ApiCheck.lean
```

Result: exit code `0`.

The check prints the inferred types of the key Mathlib declarations used by the project, including `ContinuousLinearMap.mul`, `ContinuousLinearMap.le_opNorm`, root `IsCoercive`, `LinearMap.mkContinuous₂`, `Prod.norm_def`, norm/zero lemmas, and ordered-field cancellation lemmas.

Full output: `docs/verification_logs/api_checks.txt`.

### 3.8 Unified verification driver

The complete clean-build run executed all gates through the same driver:

```bash
python scripts/verify.py
```

Exact summary:

```text
BUILD_EXIT=0 SCAN_EXIT=0 TEST_EXIT=0 AXIOM_EXIT=0 API_EXIT=0 SINGLE_FILE_EXIT=0 COVERAGE_EXIT=0
lean_files=12
audited_declarations=28
discovered_public_theorems=33
audit_exclusions=5
axiom_allowlist=Classical.choice,Quot.sound,propext
axiom_violations=0
coverage_violations=0
count_violations=0
lean_warnings=0
ALL_CHECKS_PASSED
```

Exit code: `0`. The driver also rejects any `warning:` line in the build, axiom, API, theorem-coverage, or single-file logs, so a `sorry` warning cannot pass merely because Lean returned exit code zero. In `--no-build` mode it still checks an existing `docs/verification_logs/build.txt`. It pins the 12 Lean files and 54 regression tests; theorem-audit coverage is enforced by set equality after explicit exclusions rather than by a fixed audit count.

## 4. Continuous integration

`.github/workflows/ci.yml` runs on pushes to `main`, pull requests targeting `main`, and manual dispatches.

The workflow uses:

- `actions/checkout@v4`;
- `leanprover/lean-action@v1.7.1` with `auto-config: false`, `build: false`, `test: false`, `lint: false`, `mk_all-check: false`, and `use-mathlib-cache: true`;
- `LEAN_NUM_THREADS=1`;
- `python3 scripts/verify.py` after the action's toolchain/cache setup, so the build and all gates run against fresh CI output.

The action inputs were checked against the `v1.7.1` `action.yml`. The action is used for toolchain and Mathlib-cache setup only; the project driver performs the build, scanner/regression tests, axiom allowlist audit, Lean-environment theorem-coverage check, API checks, single-file checks, and warning gate. This avoids checking a stale committed build log in CI.

`mk_all-check` is intentionally disabled. `lake exe mk_all --check` fails with `no such file or directory: Main` because the `Main` library has no `Main/` directory, while `lake exe mk_all --lib CoerciveForms --check` reports `CoerciveForms.lean` as out of date because its imports are not sorted. Enabling the check would fail for structural reasons unrelated to proof correctness.

## 5. Mathematical fidelity review

The Stage A independent mathematical/API audit passed with no Critical, High, or Medium findings. The reviewed criteria were:

- coercivity means `0 < α` and `α * ‖x‖² ≤ B x x` for every `x`;
- weak solutions quantify over every test vector `v` and use the order `B u v = F v`;
- the kernel theorem concerns the first-variable slice `u ↦ B(u, ·)`;
- the stability estimate uses the operator norm of `F₁ - F₂`;
- no completeness, inner-product, symmetry, or finite-dimensionality assumption is introduced;
- the nonsymmetric positive witness holds in the intended order and the swapped equation is proved to fail;
- the zero-form example proves failure of uniqueness and failure of coercivity for every positive constant;
- documentation does not claim the full Lax--Milgram existence theorem.

Stage B added documentation clarifications that the transpose has the same diagonal and remains coercive, and that the stability estimate is Lipschitz stability on the domain where solutions exist. The independent Stage B documentation review confirmed that these clarifications are mathematically accurate. Stage B did not alter any of the reviewed Lean definitions, theorem statements, typeclass assumptions, or proofs.

The subsequent engineering fixes changed only scanning exclusions, axiom-allowlist semantics, theorem-coverage tooling, tests, documentation, and verification logs. No mathematical definition, theorem statement, assumption, or proof was changed.

## 6. Scope limitations

The project does not formalize:

- the existence half of Lax--Milgram;
- PDE regularity theory;
- a complete Hilbert-space variational framework;
- a non-complete-space example;
- a comparison theorem against Mathlib's full Lax--Milgram development.

The positive examples live on `ℝ` and `ℝ × ℝ`, which are complete and finite-dimensional. The abstract theorems are stated for an arbitrary real normed space, but the examples alone do not demonstrate that generality.

The forbidden-token scanner is lexical and does not analyze arbitrary Lean metaprogramming. The axiom audit is the stronger check for the declarations it covers.

## 7. Evidence files

- `docs/verification_logs/build.txt`
- `docs/verification_logs/single_file.txt`
- `docs/verification_logs/forbidden_scan.txt`
- `docs/verification_logs/tests.txt`
- `docs/verification_logs/axioms.txt`
- `docs/verification_logs/api_checks.txt`
- `docs/verification_logs/theorem_coverage.txt`
- `docs/verification_logs/theorem_coverage_program.txt`
- `scripts/scan_forbidden.py`
- `scripts/verify.py`
- `scripts/audit_coverage.lean.in`
- `scripts/audit_exclusions.json`
- `scripts/test_scan_forbidden.py`
- `scripts/test_verify.py`
- `.github/workflows/ci.yml`
