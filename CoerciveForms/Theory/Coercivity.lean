/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Basic.Definitions
import Mathlib.Analysis.Normed.Operator.NormedSpace

/-! # Diagonal coercivity consequences

Diagonal nonnegativity, strict positivity away from zero, the diagonal zero
characterization, and bridges to Mathlib's existential coercivity predicate.
-/

namespace CoerciveForms

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
variable {B : ContinuousBilinearForm V} {α : ℝ}

/-- Coercivity implies nonnegativity of the diagonal. -/
theorem IsCoercive.diag_nonneg (hB : IsCoercive B α) (x : V) : 0 ≤ B x x :=
  (mul_nonneg hB.alpha_pos.le (sq_nonneg ‖x‖)).trans (hB.bound x)

/-- For a nonzero vector, coercivity gives a strictly positive diagonal value. -/
theorem IsCoercive.diag_pos (hB : IsCoercive B α) {x : V} (hx : x ≠ 0) : 0 < B x x := by
  have hnorm : 0 < ‖x‖ := norm_pos_iff.mpr hx
  exact (mul_pos hB.alpha_pos (sq_pos_of_pos hnorm)).trans_le (hB.bound x)

/-- The named coercivity constant yields Mathlib's existential coercivity notion. -/
theorem IsCoercive.to_mathlib (hB : IsCoercive B α) : _root_.IsCoercive B := by
  refine ⟨α, hB.alpha_pos, ?_⟩
  intro x
  simpa [pow_two, mul_assoc] using hB.bound x

/-- Mathlib's existential coercivity notion supplies a named positive constant. -/
theorem IsCoercive.of_mathlib (hB : _root_.IsCoercive B) : ∃ α : ℝ, IsCoercive B α := by
  rcases hB with ⟨α, hα, hbound⟩
  refine ⟨α, hα, ?_⟩
  intro x
  simpa [pow_two, mul_assoc] using hbound x

/-- The diagonal of a coercive form vanishes exactly at zero. -/
theorem IsCoercive.diag_eq_zero_iff (hB : IsCoercive B α) (x : V) :
    B x x = 0 ↔ x = 0 := by
  constructor
  · intro hx
    have hle : α * ‖x‖ ^ 2 ≤ 0 := by simpa [hx] using hB.bound x
    have hnonneg : 0 ≤ α * ‖x‖ ^ 2 := mul_nonneg hB.alpha_pos.le (sq_nonneg ‖x‖)
    have hzero : α * ‖x‖ ^ 2 = 0 := le_antisymm hle hnonneg
    have hsquare : ‖x‖ ^ 2 = 0 :=
      (mul_eq_zero.mp hzero).resolve_left (ne_of_gt hB.alpha_pos)
    exact norm_eq_zero.mp (sq_eq_zero_iff.mp hsquare)
  · rintro rfl
    simp

end CoerciveForms
