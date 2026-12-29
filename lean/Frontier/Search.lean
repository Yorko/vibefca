import Frontier.Core

/-! Canonical frontier at the level of sets. `todo` is the unprocessed suffix.
The exclusion branch advances without changing b. The inclusion branch closes
b ∪ {j} and is rejected if it introduces an earlier excluded attribute. -/
namespace Frontier
open Classical
noncomputable section
variable {α : Type} {rs : List (Row α)} {b z : Row α} {t : List α} {j : α}

def Fits (b z : Row α) (t : List α) : Prop := ∀ i, z i → b i ∨ i ∈ t

def Region (rs : List (Row α)) (b : Row α) (t : List α) (z : Row α) : Prop :=
  Closed rs z ∧ Sub b z ∧ Fits b z t

def Child (rs : List (Row α)) (b : Row α) (j : α) := Close rs (Add b j)

def Allowed (rs : List (Row α)) (b : Row α) (j : α) (t : List α) : Prop :=
  ¬ b j ∧ Fits b (Child rs b j) (j :: t)

def visit (rs : List (Row α)) : List α → Row α → List (Row α)
  | [], b => [b]
  | j :: t, b =>
    if Allowed rs b j t then visit rs t (Child rs b j) ++ visit rs t b
    else visit rs t b

def frontier (rs : List (Row α)) (order : List α) := visit rs order (Close rs Empty)

theorem pivot (rs : List (Row α)) (b : Row α) (j : α) : Child rs b j j :=
  extensive rs (Add b j) j (.inr rfl)

theorem inherits (rs : List (Row α)) (b : Row α) (j : α) : Sub b (Child rs b j) :=
  fun i hi => extensive rs (Add b j) i (.inl hi)

theorem region_split : Region rs b (j :: t) z ↔
    (Allowed rs b j t ∧ Region rs (Child rs b j) t z) ∨ Region rs b t z := by
  constructor
  · rintro ⟨hz, hb, hfit⟩
    by_cases active : z j ∧ ¬ b j
    · have le : Sub (Child rs b j) z := by
        apply least _ hz
        intro i hi
        rcases hi with hi | rfl
        · exact hb i hi
        · exact active.1
      refine .inl ⟨⟨active.2, fun i hi => hfit i (le i hi)⟩, hz, le, ?_⟩
      intro i hi
      rcases hfit i hi with hin | hin
      · exact .inl (inherits rs b j i hin)
      · rcases List.mem_cons.mp hin with rfl | h
        · exact .inl (pivot _ _ _)
        · exact .inr h
    · refine .inr ⟨hz, hb, ?_⟩
      intro i hi
      rcases hfit i hi with hin | hin
      · exact .inl hin
      · rcases List.mem_cons.mp hin with rfl | h
        · exact .inl (Classical.byContradiction fun h => active ⟨hi,h⟩)
        · exact .inr h
  · rintro (⟨ha, hz, hc, h⟩ | ⟨hz, hb, h⟩)
    · refine ⟨hz, sub_trans (inherits rs b j) hc, ?_⟩
      intro i hi
      exact (h i hi).elim (ha.2 i) (fun m => .inr (List.mem_cons_of_mem _ m))
    · refine ⟨hz, hb, ?_⟩
      intro i hi
      exact (h i hi).imp_right (List.mem_cons_of_mem _)

theorem mem_visit (hb : Closed rs b) : z ∈ visit rs t b ↔ Region rs b t z := by
  induction t generalizing b with
  | nil =>
    rw [visit, List.mem_singleton]
    constructor
    · rintro rfl
      exact ⟨hb, sub_refl _, fun _ h => .inl h⟩
    · rintro ⟨_, h, k⟩
      exact sub_antisymm (fun i hi => (k i hi).resolve_right (List.not_mem_nil)) h
  | cons j t ih =>
    rw [visit, region_split]
    split
    next h =>
      have childClosed : Closed rs (Child rs b j) := close_closed _ _
      rw [List.mem_append, ih childClosed, ih hb, and_iff_right h]
    next h => simp only [ih hb, h, false_and, false_or]

theorem visit_nodup (hb : Closed rs b) (ht : t.Nodup) : (visit rs t b).Nodup := by
  induction t generalizing b with
  | nil => simp [visit]
  | cons j t ih =>
    obtain ⟨hj, hn⟩ := List.nodup_cons.mp ht
    rw [visit]
    split
    next h =>
      refine List.nodup_append.mpr ⟨ih (close_closed _ _) hn, ih hb hn, ?_⟩
      intro x hx y hy eq
      subst y
      have pos := ((mem_visit (close_closed _ _)).mp hx).2.1 j (pivot rs b j)
      exact hj ((((mem_visit hb).mp hy).2.2 j pos).resolve_left h.1)
    next => exact ih hb hn

theorem frontier_correct (rs : List (Row α)) (order : List α)
    (unique : order.Nodup) (complete : ∀ j, j ∈ order) :
    (frontier rs order).Nodup ∧ ∀ b, b ∈ frontier rs order ↔ Closed rs b := by
  refine ⟨visit_nodup (close_closed _ _) unique, ?_⟩
  intro b
  unfold frontier
  rw [mem_visit (close_closed _ _)]
  exact ⟨fun h => h.1, fun h => ⟨h, least (fun _ hx => False.elim hx) h,
    fun i _ => .inr (complete i)⟩⟩

end
end Frontier
