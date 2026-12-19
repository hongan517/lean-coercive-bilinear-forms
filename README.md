# Lean 4 Formalization of Coercive Bilinear Forms and Uniqueness of Weak Solutions

A small, reproducible Lean 4 project formalizing elementary consequences of coercivity for continuous real bilinear forms on an arbitrary real normed space.

The project uses Lean `v4.33.1` and Mathlib `v4.33.1`. It does **not** claim to formalize the full Lax--Milgram existence theorem, PDE regularity, or a general Hilbert-space variational theory.

## Mathematical setting

Let `V` be a real normed vector space. No completeness, inner product, symmetry, or finite-dimensionality assumption is made.

```lean
abbrev ContinuousBilinearForm (V : Type*)
    [NormedAddCommGroup V] [NormedSpace ℝ V] :=
  V →L[ℝ] V →L[ℝ] ℝ

structure IsCoercive (B : ContinuousBilinearForm V) (α : ℝ) : Prop where
  alpha_pos : 0 < α
  bound : ∀ x : V, α * ‖x‖ ^ 2 ≤ B x x

def IsWeakSolution (B : ContinuousBilinearForm V)
    (F : V →L[ℝ] ℝ) (u : V) : Prop :=
  ∀ v : V, B u v = F v
```

The variable order is intentional: in `B u v`, `u` is the solution vector and `v` is the test vector.

Mathlib already has a root-level existential predicate `IsCoercive B`. The project keeps a namespaced wrapper with an explicit constant and proves both bridge directions:

- `CoerciveForms.IsCoercive.to_mathlib`
- `CoerciveForms.IsCoercive.of_mathlib`

## Main results

| Declaration | Mathematical content |
|---|---|
| `IsCoercive.diag_nonneg` | `0 ≤ B x x` |
| `IsCoercive.diag_pos` | `x ≠ 0 → 0 < B x x` |
| `IsCoercive.diag_eq_zero_iff` | `B x x = 0 ↔ x = 0` |
| `IsCoercive.eq_zero_of_apply_eq_zero` | `(∀ v, B u v = 0) → u = 0` |
| `IsWeakSolution.sub` | subtraction of weak forms |
| `weakSolution_unique` | two weak solutions for the same `F` are equal |
| `weakSolution_stability` | `α * ‖u₁ - u₂‖ ≤ ‖F₁ - F₂‖` |
| `weakSolution_stability_div` | `‖u₁ - u₂‖ ≤ (1 / α) * ‖F₁ - F₂‖` |

The right-hand side of the stability estimate is the operator norm of `F₁ - F₂` in `V →L[ℝ] ℝ`. In particular, on the domain where the weak solutions exist, the solution map is Lipschitz with respect to the right-hand side, with constant `1 / α`; the project does not assert existence.

## Examples and counterexample

- **Real multiplication:** `B(x,y) = x*y` is coercive with constant `1`. For the identity functional `F(y) = y`, `u = 1` is a concrete weak solution and every weak solution equals `1`.
- **Nonsymmetric form:** on `ℝ × ℝ` with the product max norm,
  `B(x,y) = x₁y₁ + x₂y₂ + x₁y₂` is coercive with constant `1/2` and is not symmetric. For `F(v) = v₁ + v₂`, the vector `u = (1,0)` is a weak solution, while the swapped equation `B(v,u) = F(v)` fails at `v = (0,1)`; this discriminates the solution/test order. The transpose `Bᵀ(u,v) = B(v,u)` has the same diagonal and is therefore coercive as well; the witness concerns equation order, not a failure of coercivity or uniqueness after transposition.
- **Zero form:** on `ℝ`, the zero form with zero right-hand side has two distinct weak solutions, `0` and `1`. It is not coercive for any positive constant.

## Repository layout

```text
CoerciveForms/
  Basic/Definitions.lean
  Theory/
    Coercivity.lean
    Injectivity.lean
    Uniqueness.lean
    Stability.lean
  Examples/
    ScalarExample.lean
    NonSymmetricExample.lean
    Counterexample.lean
CoerciveForms.lean
Main.lean
Audit.lean
ApiCheck.lean
LICENSE
scripts/
  audit_coverage.lean.in
  audit_exclusions.json
  scan_forbidden.py
  verify.py
  test_scan_forbidden.py
  test_verify.py
.github/
  workflows/
    ci.yml
docs/
  Mathematical_Background.md
  Formalization_Design.md
  Verification_Report.md
  verification_logs/
    theorem_coverage.txt
    theorem_coverage_program.txt
```

## Reproduce the verification

From the repository root:

```bash
python scripts/verify.py
```

On Windows, use `py` instead of `python` if that is the available launcher. The script builds each project module in dependency order, one `lake build <target>` invocation at a time, then runs the aggregate `lake build`; this prevents concurrent Mathlib workers from exhausting memory on Windows. It then runs the forbidden-proof scan, the scanner and verifier regression tests, the axiom audit with an allowlist assertion, a Lean-environment theorem-coverage check, the API checks, and an individual `lake env lean` check for every project-owned Lean file. It writes the recorded outputs to `docs/verification_logs/` and exits nonzero if any check fails or if Lean emits a warning. It sets `LEAN_NUM_THREADS=1`, clears ambient `LEAN_OPTIONS`, and pins the project-owned Lean file count and regression-test count so coverage cannot silently shrink.

The underlying commands are:

```bash
# scripts/verify.py invokes one lake build <target> per BUILD_TARGETS entry, serially
lake build
python scripts/scan_forbidden.py
python -m unittest discover -s scripts -p 'test_*.py' -v
lake env lean Audit.lean
lake env lean ApiCheck.lean
```

`lake-manifest.json` pins the dependency graph. Avoid `lake update` when reproducing the exact recorded revision. On a fresh clone, `lake exe cache get` is an optional way to fetch the pinned Mathlib cache before building.

The axiom audit covers the 28 declarations listed in `Audit.lean`. `scripts/verify.py` compares the declarations requested by `Audit.lean` with the declarations actually reported by Lean and requires each reported axiom set to be a subset of `propext`, `Classical.choice`, and `Quot.sound`; empty and partial standard-axiom sets are accepted, while any allowlist-external axiom is rejected. Missing, duplicate, unexpected, or unparseable audit records still fail closed.

A separate Lean-environment coverage check discovers public theorem constants in the formal project modules and compares them with the declarations requested by `Audit.lean`. Exact-name exclusions for structure projections and definitional helper equations are recorded with reasons in `scripts/audit_exclusions.json`. The current environment contains 33 public theorem constants: 28 are audited and 5 are explicitly excluded. A newly added unaudited theorem, a deleted or renamed theorem with a stale audit entry, or a stale exclusion makes verification fail.

The forbidden-proof scanner discovers project-owned Lean files dynamically, excludes dependency/build directories and the auxiliary `audit_evidence/` directory, masks comments, non-interpolated string literals, character literals, and raw strings, and scans the whole masked source so multi-line options are not missed. Character literals are recognized only at token boundaries with a valid body, so identifier primes cannot hide later code. Guillemet-quoted names are skipped lexically but scanned because they can alias proof escapes such as `«sorryAx»`; every brace-containing string is scanned conservatively regardless of its prefix because it may be an interpolation. It checks for, among other tokens, `sorry`, `admit`, `axiom`, `sorryAx`, `native_decide`, `unsafe`, `opaque`, `implemented_by`, `run_cmd`, `run_tac`, `run_meta`, `run_elab`, `macro`, `macro_rules`, `elab`, `elab_rules`, `command_elab`, `term_elab`, `mkSorry`, `admitGoal`, `addDecl`, `addDeclCore`, `addAndCompile`, `axiomDecl`, `thmDecl`, `trustCompiler`, `ofReduceBool`, `lcProof`, `unsafeCast`, `bv_decide`, `meta`, `syntax`, `partial`, `extern`, keyed tactic/elaborator attributes, `initialize`, `builtin_initialize`, `init`, `IO`, `#eval`, `#exit`, `decide +native`, and `debug.skipKernelTC` including guillemet-quoted option components with or without whitespace. It is a lexical guard, not a complete proof-escape analyzer; regression tests cover the lexer-bypass cases found during review.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes to `main`, pull requests targeting `main`, and manual dispatches. It uses `leanprover/lean-action@v1.7.1` with `auto-config: false`, `build: false`, and `use-mathlib-cache: true` to install the pinned toolchain and fetch Mathlib, then runs `python3 scripts/verify.py` so the same driver performs the build and every gate against fresh CI output. The `mk_all-check` option is intentionally disabled because the current `Main` library naming and aggregate import order are not compatible with `mk_all`.

The recorded outputs are in `docs/verification_logs/`. See `docs/Verification_Report.md` for the exact results and scope of the checks.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

## Scope and future work

Possible extensions include a non-complete-space example, additional nonsymmetric stability instances, and a comparison with Mathlib's full Lax--Milgram development. None of these are claimed as completed here.
