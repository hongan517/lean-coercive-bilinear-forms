import Mathlib.Analysis.Normed.Group.Real
import Mathlib.Analysis.Normed.Operator.Basic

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
