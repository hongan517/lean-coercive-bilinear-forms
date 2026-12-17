# Verification Report

- **Date:** 2026-12-17
- **Project:** `lean-coercive-bilinear-forms`
- **Lean toolchain:** `leanprover/lean4:v4.33.1`
- **Mathlib:** `v4.33.1`
- **Mathlib manifest revision:** `0df444a360eaa60ab8c11dca51a86af692955474`

## 1. Summary

All Lake library targets build successfully, and all 12 project-owned Lean files pass individual checks. The forbidden-proof scan reports no matches. The axiom audit reports only the standard Lean/Mathlib axioms `propext`, `Classical.choice`, and `Quot.sound` for every audited theorem. No project-defined axiom, `sorry`, or `admit` is used.

These checks establish Lean kernel acceptance of the stated propositions and absence of the scanned proof escapes. They do not replace mathematical review of whether the statements faithfully encode the intended mathematics.

## 2. Environment and reproducibility

The versions are pinned by:

- `lean-toolchain`
- `lakefile.toml`
- `lake-manifest.json`

The project imports focused Mathlib modules rather than the whole `Mathlib` umbrella. This keeps the build graph smaller while retaining the standard Mathlib structures and lemmas.

## 3. Executed checks

### 3.1 Full build

Command:

```bash
lake build
```

Result:

```text
Build completed successfully (1864 jobs).
```

Exit code: `0`.

The recorded run was incremental and replayed up-to-date jobs; the changed modules were rebuilt and the build graph completed all 1864 jobs. The log contains Mathlib style-header warnings about missing copyright headers and module docstrings, but no errors.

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

The scanner checks project-owned Lean sources for the tokens `sorry`, `admit`, `axiom`, and `sorryAx`. It is a lexical guard, not a complete proof-escape analyzer; the axiom audit below is the stronger kernel-level check.

Full output: `docs/verification_logs/forbidden_scan.txt`.

### 3.4 Axiom audit

Command:

```bash
lake env lean Audit.lean
```

Result: exit code `0`.

The audit covers 21 declarations, including the coercivity/kernel theorems, weak-solution subtraction and uniqueness, both stability forms, the Mathlib bridge lemmas, the scalar instance, the zero-form counterexample, and the nonsymmetric instance with both variable-order witnesses.

Every audited declaration reports exactly:

```text
[propext, Classical.choice, Quot.sound]
```

No project-defined axiom appears.

Full output: `docs/verification_logs/axioms.txt`.

### 3.5 API declaration checks

Command:

```bash
lake env lean ApiCheck.lean
```

Result: exit code `0`.

The check prints the inferred types of the key Mathlib declarations used by the project, including `ContinuousLinearMap.mul`, `ContinuousLinearMap.le_opNorm`, root `IsCoercive`, `LinearMap.mkContinuous₂`, `Prod.norm_def`, norm/zero lemmas, and ordered-field cancellation lemmas.

Full output: `docs/verification_logs/api_checks.txt`.

## 4. Mathematical fidelity review

The review criteria are:

- coercivity means `0 < α` and `α * ‖x‖² ≤ B x x` for every `x`;
- weak solutions quantify over every test vector `v` and use the order `B u v = F v`;
- the kernel theorem concerns the first-variable slice `u ↦ B(u, ·)`;
- the stability estimate uses the operator norm of `F₁ - F₂`;
- no completeness, inner-product, symmetry, or finite-dimensionality assumption is introduced;
- the nonsymmetric positive witness holds in the intended order and the swapped equation is proved to fail;
- the zero-form example proves failure of uniqueness and failure of coercivity for every positive constant;
- documentation does not claim the full Lax--Milgram existence theorem.

Final independent review status: **mathematical fidelity review passed**. The pre-commit privacy, security, reproducibility, and evidence review reported no security concerns or code logic errors; its only blocking item was the stale pending-status line in this section, which has now been replaced. The variable-order witness was independently rechecked after the fix: the positive witness holds in the intended order and the swapped equation is proved to fail.

## 5. Scope limitations

The project does not formalize:

- the existence half of Lax--Milgram;
- PDE regularity theory;
- a complete Hilbert-space variational framework;
- a non-complete-space example;
- a comparison theorem against Mathlib's full Lax--Milgram development.

The positive examples live on `ℝ` and `ℝ × ℝ`, which are complete and finite-dimensional. The abstract theorems are stated for an arbitrary real normed space, but the examples alone do not demonstrate that generality.

## 6. Evidence files

- `docs/verification_logs/build.txt`
- `docs/verification_logs/single_file.txt`
- `docs/verification_logs/forbidden_scan.txt`
- `docs/verification_logs/axioms.txt`
- `docs/verification_logs/api_checks.txt`
