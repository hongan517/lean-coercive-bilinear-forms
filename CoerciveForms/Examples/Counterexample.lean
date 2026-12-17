/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Basic.Definitions
import Mathlib.Tactic.NormNum

/-! # Zero-form counterexample

The zero form on `ℝ` has two distinct weak solutions for the zero right-hand
side and is not coercive for any positive constant.
-/

namespace CoerciveForms

noncomputable section

/-- The zero continuous bilinear form on the real line. -/
def zeroForm : ContinuousBilinearForm ℝ := 0

/-- The zero continuous linear functional on the real line. -/
def zeroFunctional : ℝ →L[ℝ] ℝ := 0

/-- Zero is a weak solution for the zero variational equation. -/
theorem zero_weakSolution : IsWeakSolution zeroForm zeroFunctional 0 := by
  intro v
  simp [zeroForm, zeroFunctional]

/-- One is also a weak solution for the zero variational equation. -/
theorem one_weakSolution : IsWeakSolution zeroForm zeroFunctional 1 := by
  intro v
  simp [zeroForm, zeroFunctional]

/-- The zero form is not coercive with constant `1`. -/
theorem zeroForm_not_coercive_one : ¬ IsCoercive zeroForm 1 := by
  intro h
  have hb := h.bound 1
  norm_num [zeroForm] at hb

/-- The zero form is not coercive for any positive constant. -/
theorem zeroForm_not_coercive_any : ¬ ∃ α : ℝ, IsCoercive zeroForm α := by
  rintro ⟨α, hB⟩
  have hb := hB.bound 1
  norm_num [zeroForm] at hb
  exact (not_le_of_gt hB.alpha_pos) hb

/-- The two exhibited weak solutions are distinct. -/
theorem zeroForm_weakSolutions_not_unique :
    ¬ ∀ u₁ u₂ : ℝ, IsWeakSolution zeroForm zeroFunctional u₁ →
      IsWeakSolution zeroForm zeroFunctional u₂ → u₁ = u₂ := by
  intro h
  have h01 := h 0 1 zero_weakSolution one_weakSolution
  exact zero_ne_one h01

end

end CoerciveForms
