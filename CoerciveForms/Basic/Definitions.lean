/-
Copyright (c) 2026 hongan517. All rights reserved.
No license has been selected.
Authors: hongan517
-/

import Mathlib.Analysis.Normed.Group.Real
import Mathlib.Analysis.Normed.Operator.Basic

/-! # Core definitions

Continuous real bilinear forms, coercivity with an explicit constant, and the
weak-solution predicate in solution-first/test-second order.
-/

noncomputable section

namespace CoerciveForms

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]

/-- A continuous real bilinear form, curried in the order `B x y`. -/
abbrev ContinuousBilinearForm (V : Type*) [NormedAddCommGroup V] [NormedSpace ℝ V] :=
  V →L[ℝ] V →L[ℝ] ℝ

/-- Coercivity of a continuous bilinear form with constant `α`. -/
structure IsCoercive (B : ContinuousBilinearForm V) (α : ℝ) : Prop where
  alpha_pos : 0 < α
  bound : ∀ x : V, α * ‖x‖ ^ 2 ≤ B x x

/-- `u` is a weak solution of `B u v = F v` for every test vector `v`. -/
def IsWeakSolution (B : ContinuousBilinearForm V) (F : V →L[ℝ] ℝ) (u : V) : Prop :=
  ∀ v : V, B u v = F v

end CoerciveForms
