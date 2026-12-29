import Frontier.Search
import Frontier.Sieve

/-! List-level model. The index is membership in a duplicate-free intent list.
Project only rows containing the singleton bits, then discard dominated entries.
No hypothesis about the order in which a hash table visits its keys is needed. -/
namespace Frontier
open Classical
noncomputable section
variable {α : Type} {rs ns : List (Row α)} {order : List α} {a b : Row α}

-- Mathematical finite set insertion, retaining the last representative.
def uniqueRows : List (Row α) → List (Row α)
  | [] => []
  | x :: xs => if x ∈ xs then uniqueRows xs else x :: uniqueRows xs

theorem mem_uniqueRows (x : Row α) (xs : List (Row α)) : x ∈ uniqueRows xs ↔ x ∈ xs := by
  induction xs with
  | nil => simp [uniqueRows]
  | cons y ys ih =>
    rw [uniqueRows, List.mem_cons]
    split
    next h =>
      rw [ih]
      exact ⟨Or.inr, fun p => p.elim (fun eq => eq.symm ▸ h) id⟩
    next => rw [List.mem_cons, ih]

theorem uniqueRows_nodup (xs : List (Row α)) : (uniqueRows xs).Nodup := by
  induction xs with
  | nil => simp [uniqueRows]
  | cons x xs ih =>
    rw [uniqueRows]
    split
    next => exact ih
    next h => exact List.nodup_cons.mpr ⟨fun hh => h ((mem_uniqueRows _ _).mp hh), ih⟩

def Mark (ns : List (Row α)) (b : Row α) : Row α :=
  fun j => b j ∧ Drop b j ∈ ns

def singles (order : List α) (ns : List (Row α)) (b : Row α) : List (Row α) :=
  (order.filter fun j => decide (Mark ns b j)).map (Drop b)

def projections (rs ns : List (Row α)) (b : Row α) : List (Row α) :=
  let witnesses := rs.filter fun r => decide (Sub (Mark ns b) r)
  (witnesses.map (Meet b)).filter fun x => decide (Proper x b)

def sievePred (rs : List (Row α)) (order : List α) (ns : List (Row α)) (b : Row α) :=
  let ps := projections rs ns b
  let maximal := ps.filter fun x => decide (¬ ∃ y ∈ ps, Proper x y)
  uniqueRows (singles order ns b ++ maximal)

def tinyPred (ns : List (Row α)) (b : Row α) :=
  ns.filter fun x => decide (Proper x b ∧ ¬ ∃ y ∈ ns, Proper x y ∧ Proper y b)

def preds (rs : List (Row α)) (order : List α) (ns : List (Row α)) (b : Row α) :=
  if ns.length ≤ 64 then tinyPred ns b else sievePred rs order ns b

theorem mark_eq (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z) (b : Row α) :
    Mark ns b = Fixed rs b := by
  funext j
  exact propext (and_congr_right fun _ => exactNodes _)

theorem mem_singles (complete : ∀ j, j ∈ order) (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z) :
    a ∈ singles order ns b ↔ UnitGap rs a b := by
  simp only [singles, List.mem_map, List.mem_filter, decide_eq_true_eq, mark_eq exactNodes]
  constructor
  · rintro ⟨j,⟨_,h⟩,eq⟩
    exact ⟨j,h,eq.symm⟩
  · rintro ⟨j,h,eq⟩
    exact ⟨j,⟨complete j,h⟩,eq.symm⟩

theorem mem_projections (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z) :
    a ∈ projections rs ns b ↔ Projection rs b a := by
  simp only [projections, List.mem_filter, List.mem_map, decide_eq_true_eq, mark_eq exactNodes]
  constructor
  · rintro ⟨⟨r,⟨hr,h⟩,eq⟩,lt⟩
    exact ⟨lt,r,hr,h,eq.symm⟩
  · rintro ⟨lt,r,hr,h,eq⟩
    exact ⟨⟨r,⟨hr,h⟩,eq.symm⟩,lt⟩

theorem sievePred_correct (complete : ∀ j, j ∈ order) (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z)
    (hb : Closed rs b) : a ∈ sievePred rs order ns b ↔ Cover rs a b := by
  rw [← sieve_correct hb]
  simp only [sievePred, mem_uniqueRows, List.mem_append, mem_singles complete exactNodes,
    List.mem_filter, decide_eq_true_eq, mem_projections exactNodes, Sieve, Residual]

theorem preds_correct (complete : ∀ j, j ∈ order) (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z)
    (hb : Closed rs b) : a ∈ preds rs order ns b ↔ Cover rs a b := by
  unfold preds
  split
  · simp only [tinyPred, List.mem_filter, decide_eq_true_eq, exactNodes, Cover, hb, true_and]
  · exact sievePred_correct complete exactNodes hb

theorem preds_nodup (rs : List (Row α)) (order : List α) (b : Row α) (hn : ns.Nodup) :
    (preds rs order ns b).Nodup := by
  unfold preds
  split
  · exact List.Nodup.sublist List.filter_sublist hn
  · exact uniqueRows_nodup _

abbrev Graph (α : Type) := List (Row α) × List (Row α × Row α)

def connect (pred : Row α → List (Row α)) (nodes : List (Row α)) :=
  nodes.flatMap fun y => (pred y).map fun x => (x,y)

theorem mem_connect {p : Row α → List (Row α)} :
    (a,b) ∈ connect p ns ↔ b ∈ ns ∧ a ∈ p b := by
  simp only [connect, List.mem_flatMap, List.mem_map, Prod.mk.injEq]
  constructor
  · rintro ⟨y,hy,x,hx,rfl,rfl⟩
    exact ⟨hy,hx⟩
  · rintro ⟨hy,hx⟩
    exact ⟨b,hy,a,hx,rfl,rfl⟩

theorem connect_nodup (p : Row α → List (Row α)) (hp : ∀ y, (p y).Nodup) (hn : ns.Nodup) :
    (connect p ns).Nodup := by
  induction ns with
  | nil => simp [connect]
  | cons y ys ih =>
    obtain ⟨notin,nd⟩ := List.nodup_cons.mp hn
    rw [connect, List.flatMap_cons, List.nodup_append]
    refine ⟨?_, ih nd, ?_⟩
    · apply List.pairwise_map.mpr
      exact (hp y).imp (fun ne eq => ne (congrArg Prod.fst eq))
    · intro left hl right hr eq
      obtain ⟨x,_,rfl⟩ := List.mem_map.mp hl
      subst right
      exact notin ((mem_connect (p := p) (ns := ys)).mp hr).1

def assemble (rs : List (Row α)) (order : List α) (nodes : List (Row α)) : Graph α :=
  (nodes, connect (preds rs order nodes) nodes)

def Correct (rs : List (Row α)) (g : Graph α) : Prop :=
  g.1.Nodup ∧ (∀ x, x ∈ g.1 ↔ Closed rs x) ∧
  g.2.Nodup ∧ (∀ x y, (x,y) ∈ g.2 ↔ Cover rs x y)

theorem assemble_correct (complete : ∀ j, j ∈ order) (hn : ns.Nodup)
    (exactNodes : ∀ z, z ∈ ns ↔ Closed rs z) : Correct rs (assemble rs order ns) := by
  refine ⟨hn,exactNodes,connect_nodup _ (fun b => preds_nodup rs order b hn) hn,?_⟩
  intro x y
  change (x,y) ∈ connect (preds rs order ns) ns ↔ _
  rw [mem_connect, exactNodes]
  constructor
  · rintro ⟨hy,h⟩
    exact (preds_correct complete exactNodes hy).mp h
  · intro h
    exact ⟨h.2.1,(preds_correct complete exactNodes h.2.1).mpr h⟩

def lattice (rs : List (Row α)) (order : List α) : Graph α :=
  assemble rs order (frontier rs order)

/-- The generated nodes are exactly all intents; the directed, duplicate-free
    edges are exactly covers in increasing intent inclusion. -/
theorem lattice_correct (rs : List (Row α)) (order : List α)
    (unique : order.Nodup) (complete : ∀ j, j ∈ order) : Correct rs (lattice rs order) := by
  obtain ⟨hn,hu⟩ := frontier_correct rs order unique complete
  exact assemble_correct complete hn hu

end
end Frontier
