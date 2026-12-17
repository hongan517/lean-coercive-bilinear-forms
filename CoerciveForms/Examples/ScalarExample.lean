/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Theory.Uniqueness
import Mathlib.Analysis.Normed.Operator.Mul
import Mathlib.Tactic.NormNum

/-! # Scalar example

Real multiplication as a coercive continuous bilinear form, with the identity
right-hand side and the concrete weak solution `u = 1`.
-/

namespace CoerciveForms

noncomputable section

/-- Multiplication on the real line as a continuous bilinear form. -/
def scalarForm : ContinuousBilinearForm ℝ := ContinuousLinearMap.mul ℝ ℝ

@[simp]
theorem scalarForm_apply (x y : ℝ) : scalarForm x y = x * y := rfl

/-- Real multiplication is coercive with constant `1`. -/
theorem scalarForm_isCoercive : IsCoercive scalarForm 1 := by
  constructor
  · norm_num
  · intro x
    simp [scalarForm, pow_two]

/-- One is a concrete weak solution for the identity right-hand side. -/
theorem one_scalar_weakSolution :
    IsWeakSolution scalarForm (ContinuousLinearMap.id ℝ ℝ) 1 := by
  intro v
  simp [scalarForm]

/-- The abstract uniqueness theorem applies to real multiplication. -/
theorem scalar_weakSolution_unique {F : ℝ →L[ℝ] ℝ} {u₁ u₂ : ℝ}
    (h₁ : IsWeakSolution scalarForm F u₁) (h₂ : IsWeakSolution scalarForm F u₂) :
    u₁ = u₂ :=
  weakSolution_unique scalarForm_isCoercive h₁ h₂

/-- A weak solution for the identity functional on `ℝ` must equal `1`. -/
theorem scalar_weakSolution_eq_one {u : ℝ}
    (hu : IsWeakSolution scalarForm (ContinuousLinearMap.id ℝ ℝ) u) : u = 1 :=
  scalar_weakSolution_unique hu one_scalar_weakSolution

end

end CoerciveForms
