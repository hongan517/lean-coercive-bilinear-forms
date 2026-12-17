/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Theory.Injectivity

/-! # Uniqueness of weak solutions

Subtraction of weak forms and uniqueness from triviality of the first-variable
kernel.
-/

namespace CoerciveForms

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
variable {B : ContinuousBilinearForm V} {α : ℝ}

/-- Subtracting two weak forms gives the weak form for the difference. -/
theorem IsWeakSolution.sub {F₁ F₂ : V →L[ℝ] ℝ} {u₁ u₂ : V}
    (h₁ : IsWeakSolution B F₁ u₁) (h₂ : IsWeakSolution B F₂ u₂) :
    IsWeakSolution B (F₁ - F₂) (u₁ - u₂) := by
  intro v
  rw [map_sub]
  simp only [sub_apply, h₁ v, h₂ v]

/-- Weak solutions for the same right-hand side are unique under coercivity. -/
theorem weakSolution_unique (hB : IsCoercive B α) {F : V →L[ℝ] ℝ} {u₁ u₂ : V}
    (h₁ : IsWeakSolution B F u₁) (h₂ : IsWeakSolution B F u₂) : u₁ = u₂ := by
  have hsub : IsWeakSolution B (F - F) (u₁ - u₂) := h₁.sub h₂
  have hz : u₁ - u₂ = 0 :=
    hB.eq_zero_of_apply_eq_zero (fun v => by simpa using hsub v)
  exact sub_eq_zero.mp hz

end CoerciveForms
