import Frontier.Terminals
import Frontier.Optimizations
import Frontier.Holes

/-! The pooled frontier is a set-valued search, as the terminal bit tables
merge keys. Membership can reach a singleton or pair by more than one path.
The proof uses separate soundness and coverage invariants: pooled output
may include *more* than the local canonical region, but only closed intents. -/
namespace Frontier.Pooled
open Terminals
variable {α : Type} {rs : List (Row α)} {a z : Row α} {t : List α}

def branch (es : List (Row α)) (ok recurse : Prop) (z : Row α) : Prop :=
  match es with
  | [] => False
  | [u] => Emits (Single u) z
  | [u,v] => Emits (Pair u v) z
  | [u,v,w] => ok ∧ Emits (Triple u v w) z
  | _ => ok ∧ recurse

theorem branch_sound {ok recurse : Prop} (hrec : recurse → Closed rs z)
    (h : branch (extent rs a) ok recurse z) : Closed rs z := by
  unfold branch at h
  split at h
  · contradiction
  next he => exact ((single_iff_closed he).mp h).1
  next he => exact ((pair_iff_closed he).mp h).1
  next he => exact ((triple_iff_closed he).mp h.2).1
  next => exact hrec h.2

theorem branch_complete {ok recurse : Prop} (pass : ok) (recursiveHit : recurse)
    (hz : Closed rs z) (sub : Sub a z) (hne : extent rs z ≠ []) :
    branch (extent rs a) ok recurse z := by
  unfold branch
  split
  next he =>
    have h := extent_restrict he sub
    exact False.elim (hne (by simpa [extent] using h))
  next he => exact (single_iff_closed he).mpr ⟨hz,sub,hne⟩
  next he => exact (pair_iff_closed he).mpr ⟨hz,sub,hne⟩
  next he => exact ⟨pass,(triple_iff_closed he).mpr ⟨hz,sub,hne⟩⟩
  next => exact ⟨pass,recursiveHit⟩

def search (rs : List (Row α)) : List α → Row α → Row α → Prop
  | [], b, z => z = b
  | j :: todo, b, z =>
    search rs todo b z ∨ (¬ b j ∧ branch (extent rs (Child rs b j))
      (Allowed rs b j todo) (search rs todo (Child rs b j) z) z)

theorem search_sound (ha : Closed rs a) (h : search rs t a z) : Closed rs z := by
  induction t generalizing a with
  | nil => rw [search] at h; exact h.symm ▸ ha
  | cons j todo ih =>
    rw [search] at h
    rcases h with skip | ⟨_,inc⟩
    · exact ih ha skip
    · exact branch_sound (fun h => ih (close_closed _ _) h) inc

theorem search_complete (region : Region rs a t z) (hne : extent rs z ≠ []) :
    search rs t a z := by
  induction t generalizing a with
  | nil =>
    rw [search]
    exact sub_antisymm (fun i hi => (region.2.2 i hi).resolve_right List.not_mem_nil) region.2.1
  | cons j todo ih =>
    rw [search]
    rcases region_split.mp region with ⟨ok,h⟩ | skip
    · exact .inr ⟨ok.1,branch_complete ok (ih h) h.1 h.2.1 hne⟩
    · exact .inl (ih skip)

def output (rs : List (Row α)) (order : List α) (z : Row α) : Prop :=
  search rs order (Close rs Empty) z ∨ ((∀ i, z i) ∧ extent rs z = [])

theorem output_iff (complete : ∀ j, j ∈ t) : output rs t z ↔ Closed rs z := by
  constructor
  · rintro (h | ⟨full,_⟩)
    · exact search_sound (close_closed _ _) h
    · exact sub_antisymm (fun i _ => full i) (extensive _ _)
  · intro hz
    by_cases he : extent rs z = []
    · refine .inr ⟨empty_extent_intent hz ?_,he⟩
      rintro ⟨r,hr,hsub⟩
      have mem : r ∈ extent rs z := mem_extent.mpr ⟨hr,hsub⟩
      rw [he] at mem
      exact List.not_mem_nil mem
    · exact .inl (search_complete ⟨hz,least (fun _ hx => False.elim hx) hz,
        fun i _ => .inr (complete i)⟩ he)

end Frontier.Pooled

namespace Frontier
variable {α : Type} {rs gs : List (Row α)} {order : List α} {p : Row α}

/-- The three methods are extensionally interchangeable. The dense path
requires actual free coordinates and a schedule covering nontrivial holes. -/
theorem paths_agree (unique : order.Nodup) (complete : ∀ j, j ∈ order)
    (free : Holes.Free rs p) (schedule : Holes.Schedule rs p gs) (x : Row α) :
    (x ∈ frontier rs order ↔ Pooled.output rs order x) ∧
    (x ∈ frontier rs order ↔ Holes.Emits p gs x) := by
  have exactNodes := (frontier_correct rs order unique complete).2 x
  exact ⟨exactNodes.trans (Pooled.output_iff complete).symm,
    exactNodes.trans (Holes.emits_iff_closed_of_schedule free schedule x).symm⟩

end Frontier
