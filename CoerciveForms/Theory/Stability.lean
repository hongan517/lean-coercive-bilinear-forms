/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Theory.Uniqueness
import Mathlib.Tactic.Ring

/-! # Stability of weak solutions

Operator-norm stability estimates for two right-hand sides, including the
divided form with constant `1 / α`.
-/

namespace CoerciveForms

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
variable {B : ContinuousBilinearForm V} {α : ℝ}

/-- Coercivity gives stability with respect to the continuous right-hand side. -/
theorem weakSolution_stability (hB : IsCoercive B α) {F₁ F₂ : V →L[ℝ] ℝ} {u₁ u₂ : V}
    (h₁ : IsWeakSolution B F₁ u₁) (h₂ : IsWeakSolution B F₂ u₂) :
    α * ‖u₁ - u₂‖ ≤ ‖F₁ - F₂‖ := by
  let w := u₁ - u₂
  let G := F₁ - F₂
  have hw : IsWeakSolution B G w := h₁.sub h₂
  have hcoerc : α * ‖w‖ ^ 2 ≤ B w w := hB.bound w
  have hdiag : B w w = G w := hw w
  have hop : ‖G w‖ ≤ ‖G‖ * ‖w‖ := G.le_opNorm w
  have hreal : G w ≤ ‖G w‖ := by
    rw [Real.norm_eq_abs]
    exact le_abs_self _
  change α * ‖w‖ ≤ ‖G‖
  by_cases hwzero : w = 0
  · simp [hwzero]
  · have hnpos : 0 < ‖w‖ := norm_pos_iff.mpr hwzero
    apply le_of_mul_le_mul_right (a := ‖w‖) ?_ hnpos
    calc
      (α * ‖w‖) * ‖w‖ = α * ‖w‖ ^ 2 := by ring
      _ ≤ B w w := hcoerc
      _ = G w := hdiag
      _ ≤ ‖G w‖ := hreal
      _ ≤ ‖G‖ * ‖w‖ := hop

/-- Divided form of the stability estimate. -/
theorem weakSolution_stability_div (hB : IsCoercive B α) {F₁ F₂ : V →L[ℝ] ℝ} {u₁ u₂ : V}
    (h₁ : IsWeakSolution B F₁ u₁) (h₂ : IsWeakSolution B F₂ u₂) :
    ‖u₁ - u₂‖ ≤ (1 / α) * ‖F₁ - F₂‖ := by
  have h := weakSolution_stability hB h₁ h₂
  rw [div_mul_eq_mul_div, one_mul, le_div_iff₀ hB.alpha_pos]
  simpa [mul_comm] using h

end CoerciveForms
