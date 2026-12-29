import Frontier.Core

/-! Proof of the singleton-gap sieve and maximal residual projection rule.
The computational test `Drop b j` in the node index is expressed as closedness;
the enumeration theorem supplies precisely that equivalence. -/
namespace Frontier
open Classical
variable {α : Type} {rs : List (Row α)} {a b d : Row α} {j : α}

def Fixed (rs : List (Row α)) (b : Row α) : Row α :=
  fun i => b i ∧ Closed rs (Drop b i)

def UnitGap (rs : List (Row α)) (a b : Row α) : Prop :=
  ∃ j, Fixed rs b j ∧ a = Drop b j

-- Only rows witnessing all the known singleton deletions need inspection.
def Projection (rs : List (Row α)) (b a : Row α) : Prop :=
  Proper a b ∧ ∃ r ∈ rs, Sub (Fixed rs b) r ∧ a = Meet b r

def Residual (rs : List (Row α)) (a b : Row α) : Prop :=
  Projection rs b a ∧ ¬ ∃ d, Projection rs b d ∧ Proper a d

def Sieve (rs : List (Row α)) (a b : Row α) : Prop :=
  UnitGap rs a b ∨ Residual rs a b

theorem row_closed {r : Row α} (h : r ∈ rs) : Closed rs r :=
  sub_antisymm (fun _ hi => hi r h (sub_refl _)) (extensive _ _)

theorem meet_closed (ha : Closed rs a) (hb : Closed rs b) : Closed rs (Meet a b) := by
  have x : Sub (Close rs (Meet a b)) a := least (fun _ h => h.1) ha
  have y : Sub (Close rs (Meet a b)) b := least (fun _ h => h.2) hb
  exact sub_antisymm (fun i hi => ⟨x i hi,y i hi⟩) (extensive _ _)

theorem projection_closed (hb : Closed rs b) (h : Projection rs b a) : Closed rs a := by
  obtain ⟨_,r,hr,_,rfl⟩ := h
  exact meet_closed hb (row_closed hr)

theorem contains_fixed (h : Projection rs b a) : Sub (Fixed rs b) a := by
  obtain ⟨_,r,_,hf,rfl⟩ := h
  exact fun i hi => ⟨hi.1,hf i hi⟩

-- A strict closed subset of b has a row above it which does not contain b.
theorem separating_row (ha : Closed rs a) (lt : Proper a b) :
    ∃ r ∈ rs, Sub a r ∧ ¬ Sub b r := by
  apply Classical.byContradiction
  intro h
  have rev : Sub b (Close rs a) := by
    intro i hi r hr har
    have hbr : Sub b r := Classical.byContradiction fun hn => h ⟨r,hr,har,hn⟩
    exact hbr i hi
  unfold Closed at ha
  rw [ha] at rev
  exact lt.2 (sub_antisymm lt.1 rev)

theorem above_projection (ha : Closed rs a) (lt : Proper a b) (hf : Sub (Fixed rs b) a) :
    ∃ d, Projection rs b d ∧ Sub a d := by
  obtain ⟨r,hr,har,hn⟩ := separating_row ha lt
  refine ⟨Meet b r, ⟨⟨fun _ hi => hi.1, ?_⟩, r, hr, sub_trans hf har, rfl⟩,
    fun i hi => ⟨lt.1 i hi, har i hi⟩⟩
  intro eq
  apply hn
  intro i hi
  have h : Meet b r i := eq.symm ▸ hi
  exact h.2

theorem drop_proper (h : b j) : Proper (Drop b j) b := by
  refine ⟨fun _ hi => hi.1, ?_⟩
  intro he
  have bad : Drop b j j := he.symm ▸ h
  exact bad.2 rfl

theorem below_drop (h : Sub a b) (hj : ¬ a j) : Sub a (Drop b j) :=
  fun i hi => ⟨h i hi,fun eq => hj (eq ▸ hi)⟩

theorem unit_cover (hb : Closed rs b) (h : UnitGap rs a b) : Cover rs a b := by
  obtain ⟨i,⟨hi,hc⟩,rfl⟩ := h
  refine ⟨hc,hb,drop_proper hi,?_⟩
  rintro ⟨d,_,had,hdb⟩
  by_cases present : d i
  · apply hdb.2
    apply sub_antisymm hdb.1
    intro k hk
    by_cases eq : k = i
    · exact eq.symm ▸ present
    · exact had.1 k ⟨hk,eq⟩
  · exact had.2 (sub_antisymm had.1 (below_drop hdb.1 present))

theorem cover_max (h : Cover rs a b) (hc : Closed rs d) (hle : Sub a d)
    (hlt : Proper d b) : a = d :=
  Classical.byContradiction fun ne => h.2.2.2 ⟨d,hc,⟨hle,ne⟩,hlt⟩

theorem fixed_if_not_unit (h : Cover rs a b) (hn : ¬ UnitGap rs a b) : Sub (Fixed rs b) a := by
  intro i hi
  apply Classical.byContradiction
  intro missing
  exact hn ⟨i,hi,cover_max h hi.2 (below_drop h.2.2.1.1 missing) (drop_proper hi.1)⟩

-- If a residual candidate were not a cover, a separating row above an
-- intermediate closed set would provide a strictly larger allowed projection.
theorem residual_cover (hb : Closed rs b) (h : Residual rs a b) : Cover rs a b := by
  refine ⟨projection_closed hb h.1, hb, h.1.1, ?_⟩
  rintro ⟨d,hd,had,hdb⟩
  obtain ⟨p,hp,hdp⟩ := above_projection hd hdb (sub_trans (contains_fixed h.1) had.1)
  apply h.2
  refine ⟨p,hp,sub_trans had.1 hdp,?_⟩
  intro eq
  subst p
  exact had.2 (sub_antisymm had.1 hdp)

theorem sieve_correct (hb : Closed rs b) : Sieve rs a b ↔ Cover rs a b := by
  constructor
  · intro h
    exact h.elim (unit_cover hb) (residual_cover hb)
  · intro h
    by_cases unit : UnitGap rs a b
    · exact .inl unit
    obtain ⟨p,hp,hap⟩ := above_projection h.1 h.2.2.1 (fixed_if_not_unit h unit)
    have eq := cover_max h (projection_closed hb hp) hap hp.1
    subst p
    refine .inr ⟨hp,?_⟩
    rintro ⟨d,hd,had⟩
    exact h.2.2.2 ⟨d,projection_closed hb hd,had,hd.1⟩

end Frontier
