# Formalization Design

## 1. Mathematical objects and Lean representations

The implementation uses Mathlib's normed-space and continuous-linear-map structures.

| Mathematical object | Lean representation |
|---|---|
| Real normed space \(V\) | `V : Type*` with `[NormedAddCommGroup V]` and `[NormedSpace ℝ V]` |
| Continuous bilinear form \(B\) | `V →L[ℝ] V →L[ℝ] ℝ` |
| Continuous linear functional \(F\) | `V →L[ℝ] ℝ` |
| Coercivity with constant \(\alpha\) | `IsCoercive B α`, containing `0 < α` and `∀ x, α * ‖x‖ ^ 2 ≤ B x x` |
| Weak solution of \((B,F)\) | `IsWeakSolution B F u`, defined by `∀ v, B u v = F v` |

The bilinear form is curried in the order `B u v`. The outer argument `u` is the solution vector; the inner argument `v` is the test vector. The definition therefore states `B u v = F v` for every `v`, not `B v u = F v`.

## 2. Relationship to Mathlib's `IsCoercive`

Mathlib already defines root-level `IsCoercive B` as `∃ C, 0 < C ∧ ∀ u, C * ‖u‖ * ‖u‖ ≤ B u u`, using `SeminormedAddCommGroup`. The project keeps a namespaced wrapper with an explicit constant so that stability estimates can mention the same `α`, and states that wrapper in the `NormedAddCommGroup` setting of the main theorems. The precise equivalence is `(∃ α, CoerciveForms.IsCoercive B α) ↔ _root_.IsCoercive B`; the bridge theorems `CoerciveForms.IsCoercive.to_mathlib` and `CoerciveForms.IsCoercive.of_mathlib` prove the two directions. This avoids duplicating Mathlib's existential predicate while keeping the named constant available where it is used.

## 3. Deliberate non-assumptions

The theorem statements do not assume:

- completeness of \(V\);
- an inner product or Hilbert-space structure;
- symmetry of \(B\);
- finite-dimensionality of \(V\);
- positivity of \(B(x,y)\) beyond the stated diagonal bound;
- any PDE-specific function space.

The only coercivity hypothesis is positivity of \(\alpha\) together with the diagonal lower bound for every vector. Continuity and bilinearity are bundled in the type of \(B\).

## 4. Proof decomposition

The proof modules are organized to keep each mathematical step independently reviewable.

1. `Basic.Definitions` introduces the type abbreviation, coercivity structure, and weak-solution predicate.
2. `Theory.Coercivity` derives diagonal nonnegativity, strict positivity away from zero, the diagonal zero characterization, and the Mathlib bridge lemmas.
3. `Theory.Injectivity` specializes the diagonal result to the kernel of `u ↦ B(u, ·)`.
4. `Theory.Uniqueness` subtracts weak forms and applies the kernel result to the difference.
5. `Theory.Stability` subtracts weak forms for two right-hand sides, tests against the difference, and applies the continuous-linear-map operator norm bound.
6. `Examples.ScalarExample` uses `ContinuousLinearMap.mul ℝ ℝ`, proves coercivity with constant `1`, exhibits `u = 1` for the identity functional, and applies the abstract uniqueness theorem.
7. `Examples.NonSymmetricExample` defines `B(x,y) = x₁y₁ + x₂y₂ + x₁y₂` on `ℝ × ℝ`, proves coercivity with constant `1/2`, proves non-symmetry, and checks the weak-solution variable order with a positive witness plus a proof that the swapped equation fails.
8. `Examples.Counterexample` instantiates the zero form and zero functional on `ℝ`, proves that `0` and `1` are distinct weak solutions, and proves that the zero form is not coercive for any positive constant.

The scalar example calls the abstract uniqueness theorem rather than reproving uniqueness independently. The nonsymmetric example focuses on coercivity, non-symmetry, and a discriminating solution/test variable-order witness; symmetric examples alone cannot detect a swapped order.

## 5. Key Mathlib API choices

The project pins Lean `v4.33.1` and Mathlib `v4.33.1`. The exact declarations used are checked against the installed source and by `#check` before the final verification report is written. The API surface includes:

- `ContinuousLinearMap` and its curried application;
- root `IsCoercive` and its existential coercivity condition;
- `ContinuousLinearMap.mul` for multiplication on \(\mathbb R\);
- `ContinuousLinearMap.le_opNorm` for \(\|G w\| \le \|G\|\|w\|\);
- `LinearMap.mkContinuous₂` for constructing the nonsymmetric continuous bilinear form from a uniform bound;
- `Prod.norm_def` for the product max norm;
- `norm_eq_zero` and real norm/absolute-value simplifications;
- ordered-field lemmas for cancelling a positive factor.

Mathlib's `Mathlib.Analysis.InnerProductSpace.LaxMilgram` API was also inspected. It requires `[NormedAddCommGroup V] [InnerProductSpace ℝ V] [CompleteSpace V]`; its exact representative types and the boundary with this project are recorded in `Mathematical_Background.md`. The project does not import or call that existence layer.

No project-defined axiom or opaque proof shortcut is used.

## 6. Fidelity checks

The independent review checks the following items against the mathematical specification:

- weak solutions quantify over **every** test vector `v`;
- the order of the two bilinear variables is consistent in definitions, proofs, and examples;
- the nonsymmetric positive witness holds in the intended order and the swapped equation is proved to fail; the transpose has the same diagonal and remains coercive;
- the stability estimate uses the operator norm of `F₁ - F₂` in `V →L[ℝ] ℝ` and is interpreted as Lipschitz stability on the domain where solutions exist;
- no symmetry, completeness, inner-product, or finite-dimensionality assumption is introduced implicitly;
- the scalar and nonsymmetric forms satisfy coercivity with the claimed constants;
- the scalar identity example is non-vacuous;
- the counterexample proves two distinct weak solutions for the same zero right-hand side;
- `Audit.lean` covers the 28 non-excluded public theorem constants listed there; `scripts/verify.py` checks that the requested and observed declaration sets match, requires every reported axiom set to be a subset of `propext`, `Classical.choice`, and `Quot.sound`, and rejects allowlist-external axioms.
- A Lean-environment coverage check discovers public theorem constants in the formal project modules and compares them with `Audit.lean`; exact-name exclusions with reasons are stored in `scripts/audit_exclusions.json`.
- `scripts/verify.py` pins the 12 project-owned Lean files and the 54 scanner/verifier regression tests, clears ambient `LEAN_OPTIONS`, and checks existing build logs even in `--no-build` mode.

## 7. Engineering and reproducibility

- `scripts/verify.py` is the single verification entry point. It builds project modules in dependency order with one `lake build <target>` invocation at a time, then runs the aggregate build; this avoids concurrent Mathlib worker memory exhaustion. It discovers all project-owned Lean files, runs the scanner and regression tests, executes `Audit.lean` and `ApiCheck.lean`, inspects the compiled Lean environment for public theorem coverage, checks every Lean file individually, rejects Lean warnings, and writes parseable text logs under `docs/verification_logs/`. It pins 12 Lean files and 54 regression tests.
- The axiom check is fail-closed: it compares the `#print axioms` requests in `Audit.lean` with the declarations actually reported by Lean, requires each reported axiom set to be a subset of `propext`, `Classical.choice`, and `Quot.sound`, accepts empty and partial standard-axiom sets, and rejects allowlist-external axioms or unexpected output.
- The theorem-coverage check uses `scripts/audit_coverage.lean.in` to inspect `ConstantInfo` values in the compiled formal project modules. It does not regex-parse theorem statements. `scripts/audit_exclusions.json` contains exact-name exclusions with mandatory reasons; stale exclusions, missing audits, and stale audit entries all fail.
- `scripts/scan_forbidden.py` is a lexical guard. It excludes dependency/build trees and `audit_evidence/`, masks comments, non-interpolated string literals, character literals, and raw strings, and scans the whole masked source so multi-line options are not missed. Character literals require a token boundary and valid body so identifier primes cannot hide code. Guillemet-quoted names are skipped lexically but scanned because they can alias proof escapes; every brace-containing string is scanned conservatively regardless of prefix because it may be an interpolation. The denylist includes proof escapes, metaprogramming/declaration-generation tokens, trusted computation, keyed tactic/elaborator attributes, initializers and IO, `#eval`, `#exit`, `decide +native`, and `debug.skipKernelTC` including guillemet-quoted option components with or without whitespace. It does not replace the kernel-level axiom audit.
- `scripts/test_scan_forbidden.py` and `scripts/test_verify.py` provide 54 regression tests covering lexer bypasses, dynamic discovery with `audit_evidence/` exclusion, axiom-subset semantics, unexpected audit output, primed declaration names, Lean-environment coverage rendering/parsing, explicit exclusions, missing/stale theorem audits, source/test count gates, serialized build sequencing, early build failure, CI driver configuration, and the Lean-warning gate.
- `.github/workflows/ci.yml` uses `leanprover/lean-action@v1.7.1` with `auto-config: false`, `build: false`, and `use-mathlib-cache: true` for toolchain/cache setup, then runs `python3 scripts/verify.py` so the build and all gates use fresh CI output.
- `mk_all-check` is disabled. `lake exe mk_all --check` fails with `no such file or directory: Main` because the `Main` library has no `Main/` directory, while `lake exe mk_all --lib CoerciveForms --check` reports `CoerciveForms.lean` as out of date because its imports are not sorted. Enabling the check would fail for structural reasons unrelated to proof correctness.
- The eight modules under `CoerciveForms/` carry module docstrings and project headers. All project-owned Lean sources and Python scripts carry MIT license headers, and the header linter's expected license line is set to `SPDX-License-Identifier: MIT`.

## 8. Status

Implementation and verification are tracked in `README.md` and `docs/Verification_Report.md`. This document describes the design; the Lean source and verification logs are the authoritative evidence for completed results.
