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

The right-hand side of the stability estimate is the operator norm of `F₁ - F₂` in `V →L[ℝ] ℝ`.

## Examples and counterexample

- **Real multiplication:** `B(x,y) = x*y` is coercive with constant `1`. For the identity functional `F(y) = y`, `u = 1` is a concrete weak solution and every weak solution equals `1`.
- **Nonsymmetric form:** on `ℝ × ℝ` with the product max norm,
  `B(x,y) = x₁y₁ + x₂y₂ + x₁y₂` is coercive with constant `1/2` and is not symmetric. For `F(v) = v₁ + v₂`, the vector `u = (1,0)` is a weak solution, while the swapped equation `B(v,u) = F(v)` fails at `v = (0,1)`; this discriminates the solution/test order.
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
scripts/scan_forbidden.py
docs/
  Mathematical_Background.md
  Formalization_Design.md
  Verification_Report.md
  verification_logs/
```

## Reproduce the verification

From the repository root:

```bash
lake exe cache get
lake build
python scripts/scan_forbidden.py
lake env lean Audit.lean
lake env lean ApiCheck.lean
```

`lake-manifest.json` pins the dependency graph. Avoid `lake update` when reproducing the exact recorded revision. On Windows, use `py` instead of `python` if that is the available launcher.

To check each project-owned Lean file individually:

```bash
for f in \
  CoerciveForms/Basic/Definitions.lean \
  CoerciveForms/Theory/Coercivity.lean \
  CoerciveForms/Theory/Injectivity.lean \
  CoerciveForms/Theory/Uniqueness.lean \
  CoerciveForms/Theory/Stability.lean \
  CoerciveForms/Examples/ScalarExample.lean \
  CoerciveForms/Examples/Counterexample.lean \
  CoerciveForms/Examples/NonSymmetricExample.lean \
  CoerciveForms.lean Main.lean Audit.lean ApiCheck.lean
do
  lake env lean "$f" || exit 1
done
```

The recorded outputs are in `docs/verification_logs/`. See `docs/Verification_Report.md` for the exact results and scope of the checks.

## Scope and future work

Possible extensions include a non-complete-space example, additional nonsymmetric stability instances, and a comparison with Mathlib's full Lax--Milgram development. None of these are claimed as completed here.
