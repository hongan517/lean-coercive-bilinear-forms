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

Mathlib already defines root-level `IsCoercive B` as `∃ C, 0 < C ∧ ∀ u, C * ‖u‖ * ‖u‖ ≤ B u u`. The project keeps a namespaced wrapper with an explicit constant so that stability estimates can mention the same `α`. The bridge theorems `CoerciveForms.IsCoercive.to_mathlib` and `CoerciveForms.IsCoercive.of_mathlib` prove equivalence with Mathlib's existential formulation.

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
- `norm_nonneg`, `norm_eq_zero`, and real norm/absolute-value simplifications;
- ordered-field lemmas for cancelling a positive factor.

No project-defined axiom or opaque proof shortcut is used.

## 6. Fidelity checks

The independent review checks the following items against the mathematical specification:

- weak solutions quantify over **every** test vector `v`;
- the order of the two bilinear variables is consistent in definitions, proofs, and examples;
- the nonsymmetric positive witness holds in the intended order and the swapped equation is proved to fail;
- the stability estimate uses the operator norm of `F₁ - F₂` in `V →L[ℝ] ℝ`;
- no symmetry, completeness, inner-product, or finite-dimensionality assumption is introduced implicitly;
- the scalar and nonsymmetric forms satisfy coercivity with the claimed constants;
- the scalar identity example is non-vacuous;
- the counterexample proves two distinct weak solutions for the same zero right-hand side;
- `#print axioms` output is separated into standard Lean/Mathlib axioms and any project-defined axioms.

## 7. Status

Implementation and verification are tracked in `README.md` and `docs/Verification_Report.md`. This document describes the design; the Lean source and verification logs are the authoritative evidence for completed results.
