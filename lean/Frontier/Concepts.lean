import Frontier.Order

/-! Relate the intent-indexed graph to formal concepts with positional objects. -/
namespace Frontier
variable {α : Type} {rs : List (Row α)} {a b : Row α}

def Extent (rs : List (Row α)) (b : Row α) : Row (Fin rs.length) :=
  fun i => Sub b (rs.get i)

def Intent (rs : List (Row α)) (e : Row (Fin rs.length)) : Row α :=
  fun j => ∀ i, e i → rs.get i j

def Concept (rs : List (Row α)) (e : Row (Fin rs.length)) (b : Row α) : Prop :=
  e = Extent rs b ∧ Intent rs e = b

theorem double_derivation (rs : List (Row α)) (b : Row α) :
    Intent rs (Extent rs b) = Close rs b := by
  funext j
  apply propext
  constructor
  · intro h r hr sub
    obtain ⟨i, rfl⟩ := List.mem_iff_get.mp hr
    exact h i sub
  · exact fun h i hi => h _ (List.get_mem rs i) hi

theorem concept_iff {e : Row (Fin rs.length)} :
    Concept rs e b ↔ e = Extent rs b ∧ Closed rs b := by
  unfold Concept Closed
  constructor <;> rintro ⟨rfl, h⟩ <;> exact ⟨rfl, by simpa only [double_derivation] using h⟩

theorem reverse_order (hb : Closed rs b) :
    Sub a b ↔ Sub (Extent rs b) (Extent rs a) := by
  constructor
  · exact fun h _ hi => sub_trans h hi
  · intro h j hj
    have h' : Intent rs (Extent rs b) j := fun i hi => h i hi j hj
    rw [double_derivation, show Close rs b = b from hb] at h'
    exact h'

theorem reverse_proper (ha : Closed rs a) (hb : Closed rs b) :
    Proper a b ↔ Proper (Extent rs b) (Extent rs a) := by
  constructor
  · rintro ⟨h,ne⟩
    refine ⟨(reverse_order hb).mp h,fun eq => ne (sub_antisymm h ((reverse_order ha).mpr ?_))⟩
    rw [eq]
    exact sub_refl _
  · rintro ⟨h,ne⟩
    refine ⟨(reverse_order hb).mpr h,fun eq => ne ?_⟩
    rw [eq]

/-- The positional concept graph, oriented from larger extent to smaller. -/
def ConceptEdge (rs : List (Row α)) (a b : Row α) : Prop :=
  Concept rs (Extent rs a) a ∧ Concept rs (Extent rs b) b ∧
  Proper (Extent rs b) (Extent rs a) ∧
  ¬ ∃ e d, Concept rs e d ∧ Proper (Extent rs b) e ∧ Proper e (Extent rs a)

theorem cover_concept_edge : Cover rs a b ↔ ConceptEdge rs a b := by
  constructor
  · rintro ⟨ha,hb,hp,hmax⟩
    refine ⟨concept_iff.mpr ⟨rfl,ha⟩,concept_iff.mpr ⟨rfl,hb⟩,(reverse_proper ha hb).mp hp,?_⟩
    rintro ⟨e,d,hd,h1,h2⟩
    obtain ⟨rfl,hc⟩ := concept_iff.mp hd
    exact hmax ⟨d,hc,(reverse_proper ha hc).mpr h2,(reverse_proper hc hb).mpr h1⟩
  · rintro ⟨ca,cb,hp,hmax⟩
    have ha := (concept_iff.mp ca).2
    have hb := (concept_iff.mp cb).2
    refine ⟨ha,hb,(reverse_proper ha hb).mpr hp,?_⟩
    rintro ⟨d,hd,h1,h2⟩
    exact hmax ⟨_,d,concept_iff.mpr ⟨rfl,hd⟩,(reverse_proper hd hb).mp h2,
      (reverse_proper ha hd).mp h1⟩

/-- A context over `Fin m` needs no assumption about labels, ranks, incidence
    or density. The standard order contains all attributes exactly once. -/
theorem finite_correct {m : Nat} (rows : List (Row (Fin m))) :
    let g := lattice rows (List.finRange m)
    g.1.Nodup ∧ g.2.Nodup ∧
    (∀ e b, (b ∈ g.1 ∧ e = Extent rows b) ↔ Concept rows e b) ∧
    (∀ a b, (a,b) ∈ g.2 ↔ ConceptEdge rows a b) := by
  obtain ⟨hn,mem,he,edge⟩ := lattice_correct rows (List.finRange m)
    (List.nodup_finRange m) List.mem_finRange
  refine ⟨hn,he,?_,fun a b => (edge a b).trans cover_concept_edge⟩
  intro e b
  exact (and_congr (mem b) Iff.rfl).trans (and_comm.trans concept_iff.symm)

end Frontier
