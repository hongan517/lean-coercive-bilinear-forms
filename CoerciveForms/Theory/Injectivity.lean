/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import CoerciveForms.Theory.Coercivity

/-! # First-variable kernel

Coercivity makes the first-variable slice `u ↦ B(u, ·)` have trivial kernel.
-/

namespace CoerciveForms

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
variable {B : ContinuousBilinearForm V} {α : ℝ}

/-- A coercive form has trivial kernel for the first-variable slice `u ↦ B(u, ·)`. -/
theorem IsCoercive.eq_zero_of_apply_eq_zero (hB : IsCoercive B α) {u : V}
    (hu : ∀ v : V, B u v = 0) : u = 0 := by
  apply (hB.diag_eq_zero_iff u).mp
  simpa using hu u

end CoerciveForms
