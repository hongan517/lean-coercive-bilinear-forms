# Mathematical Background

## 1. Setting

Let \(V\) be a real normed vector space. Completeness and an inner product are **not** assumed.

A continuous bilinear form is represented by a curried continuous linear map

\[
B : V \to_L[\mathbb R] V \to_L[\mathbb R] \mathbb R,
\]

and a continuous linear functional is an element of \(V^* = V \to_L[\mathbb R] \mathbb R\).

For \(\alpha \in \mathbb R\), say that \(B\) is **coercive with constant \(\alpha\)** when

\[
0 < \alpha
\quad\text{and}\quad
\forall x \in V,\qquad \alpha \|x\|^2 \le B(x,x).
\]

Given \(F \in V^*\), a vector \(u \in V\) is a **weak solution** of the variational equation associated with \((B,F)\) when

\[
\forall v \in V,\qquad B(u,v)=F(v).
\]

These definitions are the formalized objects. The variable order is fixed: in `B u v`, `u` is the solution vector and `v` is the test vector. No symmetry, completeness, inner-product, finite-dimensionality, or positivity assumption beyond the stated diagonal bound is added.

Mathlib also defines a root-level `IsCoercive B` meaning `∃ α > 0, ∀ x, α * ‖x‖ * ‖x‖ ≤ B x x`. That predicate is stated for seminormed spaces. This project keeps the coercivity constant explicit in the namespaced structure `CoerciveForms.IsCoercive B α`, in the normed-space setting of the main theorems. The precise bridge is `(∃ α, CoerciveForms.IsCoercive B α) ↔ _root_.IsCoercive B`; `IsCoercive.to_mathlib` and `IsCoercive.of_mathlib` prove the two directions.

## 2. Kernel triviality

### Theorem A1 (diagonal characterization)

If \(B\) is coercive with constant \(\alpha\), then for every \(u \in V\),

\[
B(u,u)=0 \iff u=0.
\]

**Proof.** The reverse implication follows from linearity. For the forward implication, coercivity gives

\[
0 \le \alpha \|u\|^2 \le B(u,u)=0.
\]

Hence \(\alpha \|u\|^2=0\). Since \(\alpha>0\), we obtain \(\|u\|^2=0\), so \(\|u\|=0\) and therefore \(u=0\). \(\square\)

### Theorem A2 (trivial first-variable kernel)

If \(B\) is coercive with constant \(\alpha\) and

\[
\forall v \in V,\qquad B(u,v)=0,
\]

then \(u=0\).

**Proof.** Specialize the hypothesis to \(v=u\) and apply Theorem A1. \(\square\)

Theorem A2 is the kernel statement for the map `u ↦ B(u, ·)`. Theorem A1 is the diagonal statement used in its proof. A1 implies A2 by specializing `v = u`; the converse is false for general nonsymmetric bilinear forms, so the two statements are not claimed to be equivalent.

## 3. Uniqueness of weak solutions

### Theorem B

Let \(B\) be coercive with constant \(\alpha\), and let \(u_1,u_2\in V\) be weak solutions for the same \(F\in V^*\). Then

\[
u_1=u_2.
\]

**Proof.** Set \(w=u_1-u_2\). For every \(v\in V\), linearity in the first variable gives

\[
B(w,v)=B(u_1,v)-B(u_2,v)=F(v)-F(v)=0.
\]

Thus \(B(w,w)=0\). By Theorem A1, \(w=0\), which is equivalent to \(u_1=u_2\). \(\square\)

The formal proof follows this route explicitly: subtract the two weak forms, test against the difference, and apply the diagonal kernel lemma.

## 4. Stability with respect to the right-hand side

### Theorem C1 (non-divided estimate)

Let \(B\) be coercive with constant \(\alpha\). Suppose \(u_1,u_2\in V\) satisfy

\[
B(u_1,v)=F_1(v),\qquad B(u_2,v)=F_2(v)
\]

for every \(v\in V\), where \(F_1,F_2\in V^*\). Then

\[
\alpha \|u_1-u_2\| \le \|F_1-F_2\|_{V^*}.
\]

**Proof.** Put \(w=u_1-u_2\) and \(G=F_1-F_2\). Subtracting the weak forms yields \(B(w,v)=G(v)\) for every \(v\). Testing at \(v=w\) gives

\[
\alpha \|w\|^2 \le B(w,w)=G(w).
\]

The operator norm estimate gives

\[
G(w) \le |G(w)| = \|G(w)\| \le \|G\|_{V^*}\|w\|.
\]

If \(\|w\|=0\), the desired inequality is immediate. Otherwise divide by the positive number \(\|w\|\) to obtain

\[
\alpha \|w\| \le \|G\|_{V^*}.
\]

\(\square\)

### Theorem C2 (divided estimate)

Under the hypotheses of Theorem C1,

\[
\|u_1-u_2\| \le \frac{1}{\alpha}\|F_1-F_2\|_{V^*}.
\]

**Proof.** Multiply Theorem C1 by \(1/\alpha>0\), or equivalently use \(\|w\|\alpha \le \|G\|_{V^*}\) and divide by \(\alpha\). \(\square\)

The norm on the right is the operator norm of the continuous linear functional \(F_1-F_2\), not a pointwise norm or an \(L^2\)-norm. Consequently, whenever the weak solutions exist, the solution depends Lipschitz-continuously on the right-hand side with constant \(1/\alpha\). This is a stability statement only; it does not assert existence of a weak solution for arbitrary \(F\).

## 5. Positive example: real multiplication

Take \(V=\mathbb R\),

\[
B(x,y)=xy,\qquad \alpha=1.
\]

The map \(B\) is the continuous bilinear map `ContinuousLinearMap.mul ℝ ℝ`. For every \(x\in\mathbb R\),

\[
1\cdot \|x\|^2 = |x|^2 = x^2 = B(x,x),
\]

so \(B\) is coercive with constant \(1\). Consequently, Theorem B applies: two weak solutions for the same continuous linear functional on \(\mathbb R\) are equal.

The scalar formalization also exhibits the concrete identity right-hand side `F(y)=y`: the vector `u=1` is a weak solution, and every weak solution for this `F` equals `1`.

## 6. Nonsymmetric example and variable-order check

Take `V = ℝ × ℝ` with the product max norm and define

```
B(x,y) = x₁y₁ + x₂y₂ + x₁y₂,    α = 1/2.
```

For `x = (x₁,x₂)`,

```
B(x,x) = 1/2 (x₁² + x₂²) + 1/2 (x₁ + x₂)²
       ≥ 1/2 (x₁² + x₂²)
       ≥ 1/2 ‖x‖²,
```

so the form is coercive. It is not symmetric:

```
B((1,0),(0,1)) = 1 ≠ 0 = B((0,1),(1,0)).
```

The same example locks the weak-solution variable order with a positive witness. Let `F(v) = v₁ + v₂`, implemented as `nonSymmetricForm (1,0)`, and take `u = (1,0)`. Then `B(u,v) = F(v)` for every `v`, so `u` is a weak solution. Under the swapped equation `B(v,u) = F(v)`, the test vector `v = (0,1)` gives `B((0,1),(1,0)) = 0` but `F(0,1) = 1`. Thus the same witness succeeds in the intended order and fails in the swapped order.

This witness should not be read as saying that transposition destroys coercivity or uniqueness. The transpose `Bᵀ(u,v) = B(v,u)` satisfies `Bᵀ(u,u) = B(u,u)`, so it has the same diagonal bound and remains coercive with the same constant. The point is only that `B(u,v) = F(v)` and `B(v,u) = F(v)` are different equations for a nonsymmetric form, so the solution/test order is part of the problem's definition.

## 7. Counterexample: the zero bilinear form

Take \(V=\mathbb R\),

\[
B(x,y)=0,\qquad F(y)=0.
\]

Both \(u=0\) and \(u=1\) are weak solutions because \(B(u,v)=0=F(v)\) for every \(v\). They are distinct, so uniqueness fails for this pair.

The zero form is not coercive for any positive constant: coercivity at `u = 1` would require `α ≤ 0`. This example shows that coercivity cannot simply be deleted from Theorem B. It does **not** show that coercivity is necessary for every possible uniqueness result.

## 8. Mathlib Lax--Milgram boundary

Mathlib `v4.33.1` contains `Mathlib/Analysis/InnerProductSpace/LaxMilgram.lean`. Its coercivity predicate is the root-level existential `IsCoercive B`. The main API requires a complete real Hilbert space:

```lean
[NormedAddCommGroup V] [InnerProductSpace ℝ V] [CompleteSpace V]
```

Representative declarations checked against the installed version are:

```lean
IsCoercive.bounded_below (coercive : IsCoercive B) :
  ∃ C, 0 < C ∧
    ∀ v : V, C * ‖v‖ ≤
      ‖(InnerProductSpace.continuousLinearMapOfBilin B) v‖

IsCoercive.ker_eq_bot (coercive : IsCoercive B) :
  (InnerProductSpace.continuousLinearMapOfBilin B).ker = ⊥

IsCoercive.range_eq_top (coercive : IsCoercive B) :
  (InnerProductSpace.continuousLinearMapOfBilin B).range = ⊤

IsCoercive.continuousLinearEquivOfBilin (coercive : IsCoercive B) :
  V ≃L[ℝ] V
```

The current project deliberately stops before this existence layer. Its abstract theorems use only a real normed space and prove kernel triviality, uniqueness, and stability; they do not assume completeness or an inner product and do not call the Hilbert-space Lax--Milgram equivalence.

## 9. Scope and limitations

This project formalizes definitions and elementary consequences of coercivity. It does **not** formalize the existence half of the Lax--Milgram theorem, PDE regularity theory, or a general Hilbert-space variational framework. Mathlib already contains a Lax--Milgram development; this project is an elementary uniqueness and stability layer that keeps the normed-space setting deliberately general. Compilation establishes Lean kernel acceptance of the stated propositions; mathematical fidelity is reviewed separately in `Formalization_Design.md` and `Verification_Report.md`.
