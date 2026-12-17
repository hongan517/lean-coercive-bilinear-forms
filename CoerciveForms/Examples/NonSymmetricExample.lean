/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Theory.Uniqueness
import Mathlib.Analysis.Normed.Group.Constructions
import Mathlib.Tactic.GCongr
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! # Nonsymmetric example and variable order

A coercive nonsymmetric form on `ℝ × ℝ`, together with a positive weak-solution
witness and a proof that the swapped equation fails.
-/

namespace CoerciveForms

noncomputable section

/-- The first coordinate is bounded by the product max norm. -/
theorem abs_fst_le_norm (x : ℝ × ℝ) : |x.1| ≤ ‖x‖ := by
  simpa only [Prod.norm_def, Real.norm_eq_abs] using (le_max_left |x.1| |x.2|)

/-- The second coordinate is bounded by the product max norm. -/
theorem abs_snd_le_norm (x : ℝ × ℝ) : |x.2| ≤ ‖x‖ := by
  simpa only [Prod.norm_def, Real.norm_eq_abs] using (le_max_right |x.1| |x.2|)

/-- The bilinear map `x₁y₁ + x₂y₂ + x₁y₂` on `ℝ × ℝ`. -/
def nonSymmetricLinearMap : (ℝ × ℝ) →ₗ[ℝ] (ℝ × ℝ) →ₗ[ℝ] ℝ where
  toFun x :=
    { toFun := fun y => x.1 * y.1 + x.2 * y.2 + x.1 * y.2
      map_add' := by
        intro y z
        simp only [Prod.fst_add, Prod.snd_add]
        ring
      map_smul' := by
        intro c y
        simp only [Prod.smul_fst, Prod.smul_snd, smul_eq_mul, RingHom.id_apply]
        ring }
  map_add' := by
    intro x x'
    apply LinearMap.ext
    intro y
    change (x + x').1 * y.1 + (x + x').2 * y.2 + (x + x').1 * y.2 =
      (x.1 * y.1 + x.2 * y.2 + x.1 * y.2) +
        (x'.1 * y.1 + x'.2 * y.2 + x'.1 * y.2)
    simp only [Prod.fst_add, Prod.snd_add]
    ring
  map_smul' := by
    intro c x
    apply LinearMap.ext
    intro y
    change (c • x).1 * y.1 + (c • x).2 * y.2 + (c • x).1 * y.2 =
      c * (x.1 * y.1 + x.2 * y.2 + x.1 * y.2)
    simp only [Prod.smul_fst, Prod.smul_snd, smul_eq_mul]
    ring

/-- A uniform continuity estimate for the nonsymmetric bilinear map. -/
theorem nonSymmetricLinearMap_norm_bound (x y : ℝ × ℝ) :
    ‖nonSymmetricLinearMap x y‖ ≤ 3 * ‖x‖ * ‖y‖ := by
  have hx₁ := abs_fst_le_norm x
  have hx₂ := abs_snd_le_norm x
  have hy₁ := abs_fst_le_norm y
  have hy₂ := abs_snd_le_norm y
  change |x.1 * y.1 + x.2 * y.2 + x.1 * y.2| ≤ 3 * ‖x‖ * ‖y‖
  calc
    |x.1 * y.1 + x.2 * y.2 + x.1 * y.2| ≤
        |x.1 * y.1| + |x.2 * y.2| + |x.1 * y.2| := by
      have h₁ := abs_add_le (x.1 * y.1) (x.2 * y.2)
      have h₂ := abs_add_le (x.1 * y.1 + x.2 * y.2) (x.1 * y.2)
      linarith
    _ = |x.1| * |y.1| + |x.2| * |y.2| + |x.1| * |y.2| := by
      rw [abs_mul, abs_mul, abs_mul]
    _ ≤ ‖x‖ * ‖y‖ + ‖x‖ * ‖y‖ + ‖x‖ * ‖y‖ := by
      gcongr
    _ = 3 * ‖x‖ * ‖y‖ := by ring

/-- The same nonsymmetric form as a continuous bilinear map. -/
def nonSymmetricForm : ContinuousBilinearForm (ℝ × ℝ) :=
  nonSymmetricLinearMap.mkContinuous₂ 3 nonSymmetricLinearMap_norm_bound

@[simp]
theorem nonSymmetricForm_apply (x y : ℝ × ℝ) :
    nonSymmetricForm x y = x.1 * y.1 + x.2 * y.2 + x.1 * y.2 := rfl

/-- The nonsymmetric form is coercive with constant `1 / 2`. -/
theorem nonSymmetricForm_isCoercive : IsCoercive nonSymmetricForm (1 / 2) := by
  constructor
  · norm_num
  · intro x
    have hnorm_sq : ‖x‖ ^ 2 ≤ x.1 ^ 2 + x.2 ^ 2 := by
      simp only [Prod.norm_def, Real.norm_eq_abs]
      rcases le_total |x.1| |x.2| with h | h
      · rw [max_eq_right h]
        simp only [sq_abs]
        nlinarith [sq_nonneg x.1, sq_nonneg x.2]
      · rw [max_eq_left h]
        simp only [sq_abs]
        nlinarith [sq_nonneg x.1, sq_nonneg x.2]
    have hdiag : (1 / 2 : ℝ) * (x.1 ^ 2 + x.2 ^ 2) ≤ nonSymmetricForm x x := by
      simp only [nonSymmetricForm_apply]
      nlinarith [sq_nonneg (x.1 + x.2)]
    calc
      (1 / 2 : ℝ) * ‖x‖ ^ 2 ≤ (1 / 2 : ℝ) * (x.1 ^ 2 + x.2 ^ 2) := by
        gcongr
      _ ≤ nonSymmetricForm x x := hdiag

/-- The form is genuinely nonsymmetric. -/
theorem nonSymmetricForm_not_symmetric :
    nonSymmetricForm (1, 0) (0, 1) ≠ nonSymmetricForm (0, 1) (1, 0) := by
  norm_num [nonSymmetricForm_apply]

/-- This positive witness locks the weak-solution variable order: for the
right-hand side `F(v) = v₁ + v₂`, the vector `u = (1,0)` is a weak solution. -/
theorem nonSymmetricForm_variable_order :
    IsWeakSolution nonSymmetricForm (nonSymmetricForm (1, 0)) (1, 0) := by
  intro v
  simp [nonSymmetricForm_apply]

/-- The swapped equation `∀ v, B v u = F v` fails for the same right-hand side
and solution vector, so the positive witness discriminates the variable order. -/
theorem nonSymmetricForm_variable_order_swap_fails :
    ¬ (∀ v : ℝ × ℝ, nonSymmetricForm v (1, 0) = nonSymmetricForm (1, 0) v) := by
  intro h
  have hv := h (0, 1)
  norm_num [nonSymmetricForm_apply] at hv

end

end CoerciveForms
