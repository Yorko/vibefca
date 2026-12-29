import Frontier.Core

/-! Terminal pooling in `sparse_frontier`, after a child has been accepted.
Pools are predicates: marking a key twice has the same effect as marking it once.
Keys list the selected rows in context order, retaining repeated occurrences.
The empty-extent intent is handled separately by the traversal. -/
namespace Frontier.Terminals

variable {α : Type} {rs es : List (Row α)} {a b u v w : Row α}

/-- The intersection of the rows named by a key. -/
def common (es : List (Row α)) : Row α := fun j => ∀ r ∈ es, r j

@[simp] theorem common_singleton (u : Row α) : common [u] = u := by
  funext j; simp [common]

@[simp] theorem common_pair (u v : Row α) : common [u, v] = Meet u v := by
  funext j; simp [common, Meet]

@[simp] theorem common_triple (u v w : Row α) : common [u, v, w] = Meet (Meet u v) w := by
  funext j; simp [common, Meet, and_assoc]

/-- Specification, independent of the terminal tests. -/
def Intersections (es : List (Row α)) (b : Row α) : Prop :=
  ∃ fs, fs.Sublist es ∧ fs ≠ [] ∧ b = common fs

/-- Intent membership after draining a pool of keys. -/
def Emits (pool : List (Row α) → Prop) (b : Row α) : Prop :=
  ∃ fs, pool fs ∧ b = common fs

def Single (u : Row α) (fs : List (Row α)) : Prop := fs = [u]

/-- Draining a pair emits its meet and flags only endpoints above that meet. -/
def Pair (u v : Row α) (fs : List (Row α)) : Prop :=
  fs = [u, v] ∨ (Meet u v ≠ u ∧ Single u fs) ∨ (Meet u v ≠ v ∧ Single v fs)

/-- The accepted triple, the effects of its queued pairs, and the direct
singleton flags for rows above the meet with neither incident pair queued. -/
def Triple (u v w : Row α) (fs : List (Row α)) : Prop :=
  let a := Meet (Meet u v) w
  fs = [u, v, w] ∨
    (Meet u v ≠ a ∧ Pair u v fs) ∨
    (Meet u w ≠ a ∧ Pair u w fs) ∨
    (Meet v w ≠ a ∧ Pair v w fs) ∨
    (u ≠ a ∧ Meet u v = a ∧ Meet u w = a ∧ Single u fs) ∨
    (v ≠ a ∧ Meet u v = a ∧ Meet v w = a ∧ Single v fs) ∨
    (w ≠ a ∧ Meet u w = a ∧ Meet v w = a ∧ Single w fs)

theorem single_iff_intersections : Emits (Single u) b ↔ Intersections [u] b := by
  simp [Emits, Single, Intersections, List.sublist_cons_iff, or_and_right, exists_or]

theorem pair_iff_intersections : Emits (Pair u v) b ↔ Intersections [u, v] b := by
  simp [Emits, Pair, Single, Intersections, List.sublist_cons_iff, or_and_right,
    and_or_left, exists_or, and_assoc]
  grind only

/-- No extent or distinctness hypothesis is needed for the local identity. -/
theorem triple_iff_intersections : Emits (Triple u v w) b ↔ Intersections [u, v, w] b := by
  -- Enumerate the seven nonempty sublists. A skipped pair coincides with the
  -- triple; each endpoint is covered by the triple, a pair, or a direct flag.
  simp [Emits, Triple, Pair, Single, Intersections, List.sublist_cons_iff,
    or_and_right, and_or_left, exists_or, and_assoc]
  grind only

/-- All supporting rows in the global context, preserving order and multiplicity. -/
noncomputable def extent (rs : List (Row α)) (a : Row α) : List (Row α) := by
  classical
  exact rs.filter fun r => decide (Sub a r)

@[simp] theorem mem_extent : u ∈ extent rs a ↔ u ∈ rs ∧ Sub a u := by
  simp [extent]

theorem extent_restrict (h : extent rs a = es) (hab : Sub a b) :
    extent rs b = extent es b := by
  subst es
  unfold extent
  rw [List.filter_filter]
  symm
  apply List.filter_congr
  intro r _
  by_cases hr : Sub b r
  · simp [hr, sub_trans hab hr]
  · simp [hr]

/-- Above a seed, every supported closed intent is the intersection of its own
extent, a nonempty sublist of the seed's extent. Conversely any such sublist
witnesses global closedness, even if it is not itself an extent. -/
theorem intersections_iff_closed (h : extent rs a = es) :
    Intersections es b ↔ Closed rs b ∧ Sub a b ∧ extent rs b ≠ [] := by
  constructor
  · rintro ⟨fs, hf, hn, rfl⟩
    have support (r) (hr : r ∈ fs) : r ∈ rs ∧ Sub a r :=
      mem_extent.mp (h.symm ▸ hf.subset hr)
    have below (r) (hr : r ∈ fs) : Sub (common fs) r := fun _ hj => hj r hr
    obtain ⟨r, hr⟩ := List.exists_mem_of_ne_nil fs hn
    refine ⟨sub_antisymm ?_ (extensive _ _), fun j hj s hs => (support s hs).2 j hj, ?_⟩
    · exact fun _ hj s hs => hj s (support s hs).1 (below s hs)
    · exact List.ne_nil_of_mem (mem_extent.mpr ⟨(support r hr).1, below r hr⟩)
  · rintro ⟨hc, hab, hn⟩
    refine ⟨extent rs b, ?_, hn, hc.symm.trans ?_⟩
    · rw [extent_restrict h hab]
      exact List.filter_sublist
    · funext j; simp [Close, common]

theorem single_iff_closed (h : extent rs a = [u]) :
    Emits (Single u) b ↔ Closed rs b ∧ Sub a b ∧ extent rs b ≠ [] :=
  single_iff_intersections.trans (intersections_iff_closed h)

theorem pair_iff_closed (h : extent rs a = [u, v]) :
    Emits (Pair u v) b ↔ Closed rs b ∧ Sub a b ∧ extent rs b ≠ [] :=
  pair_iff_intersections.trans (intersections_iff_closed h)

theorem triple_iff_closed (h : extent rs a = [u, v, w]) :
    Emits (Triple u v w) b ↔ Closed rs b ∧ Sub a b ∧ extent rs b ≠ [] :=
  triple_iff_intersections.trans (intersections_iff_closed h)

/- Intent equality alone would not justify using the selected objects as pool
keys. We now show that every key is the *entire* extent of its emitted meet. -/

theorem extent_common (h : extent rs a = es) : extent rs (common es) = es := by
  have lower : Sub a (common es) := fun j hj r hr => (mem_extent.mp (h.symm ▸ hr)).2 j hj
  rw [extent_restrict h lower]
  simp only [extent, List.filter_eq_self, decide_eq_true_eq]
  exact fun r hr _ hj => hj r hr

private theorem sub_meet : Sub a (Meet u v) ↔ Sub a u ∧ Sub a v :=
  ⟨fun h => ⟨fun j hj => (h j hj).1, fun j hj => (h j hj).2⟩,
   fun h j hj => ⟨h.1 j hj, h.2 j hj⟩⟩

private theorem meet_left (u v : Row α) : Sub (Meet u v) u := fun _ hj => hj.1
private theorem meet_right (u v : Row α) : Sub (Meet u v) v := fun _ hj => hj.2

private theorem sub_iff_eq (h : Sub a b) : Sub b a ↔ b = a :=
  ⟨fun k => sub_antisymm k h, fun e => e.symm ▸ sub_refl a⟩

/-- Each pair test excludes precisely the third object. No object outside the
triple can support the pair meet, by `extent_restrict`. -/
theorem triple_pairs (h : extent rs a = [u, v, w]) :
    let t := Meet (Meet u v) w
    (extent rs (Meet u v) = [u, v] ↔ Meet u v ≠ t) ∧
    (extent rs (Meet u w) = [u, w] ↔ Meet u w ≠ t) ∧
    (extent rs (Meet v w) = [v, w] ↔ Meet v w ≠ t) := by
  have ht := extent_common h
  rw [common_triple] at ht
  have huv := meet_left (Meet u v) w
  have huw := sub_meet.mpr ⟨sub_trans huv (meet_left u v), meet_right (Meet u v) w⟩
  have hvw := sub_meet.mpr ⟨sub_trans huv (meet_right u v), meet_right (Meet u v) w⟩
  simp only [extent_restrict ht huv, extent_restrict ht huw, extent_restrict ht hvw,
    ne_eq, ← sub_iff_eq huv, ← sub_iff_eq huw, ← sub_iff_eq hvw]
  simp [extent, List.filter_cons, sub_meet, meet_left, meet_right]

private theorem meet_eq_left : Meet u v = u ↔ Sub u v := by
  rw [eq_comm, ← sub_iff_eq (meet_left u v), sub_meet]; simp [sub_refl]

private theorem meet_eq_right : Meet u v = v ↔ Sub v u := by
  rw [eq_comm, ← sub_iff_eq (meet_right u v), sub_meet]; simp [sub_refl]

private theorem restrict_row (h : extent rs a = es) (hu : u ∈ es) :
    extent rs u = extent es u :=
  extent_restrict h (mem_extent.mp (h.symm ▸ hu)).2

theorem pair_singletons (h : extent rs a = [u, v]) :
    (extent rs u = [u] ↔ Meet u v ≠ u) ∧ (extent rs v = [v] ↔ Meet u v ≠ v) := by
  rw [restrict_row (u := u) h (by simp), restrict_row (u := v) h (by simp)]
  simp [extent, List.filter_cons, sub_refl, ne_eq, meet_eq_left, meet_eq_right]

theorem pair_exact (h : extent rs a = [u, v]) (hp : Pair u v es) :
    extent rs (common es) = es := by
  rcases hp with rfl | ⟨hu, rfl⟩ | ⟨hv, rfl⟩
  · exact extent_common h
  · rw [common_singleton]; exact (pair_singletons h).1.mpr hu
  · rw [common_singleton]; exact (pair_singletons h).2.mpr hv

private theorem triple_singletons (h : extent rs a = [u, v, w]) :
    (extent rs u = [u] ↔ Meet u v ≠ u ∧ Meet u w ≠ u) ∧
    (extent rs v = [v] ↔ Meet u v ≠ v ∧ Meet v w ≠ v) ∧
    (extent rs w = [w] ↔ Meet u w ≠ w ∧ Meet v w ≠ w) := by
  rw [restrict_row (u := u) h (by simp), restrict_row (u := v) h (by simp),
    restrict_row (u := w) h (by simp)]
  simp [extent, List.filter_cons, sub_refl, ne_eq, meet_eq_left, meet_eq_right]
  grind only

/-- Every output key, including both routes to a singleton, is recovered from
its intent by global derivation. Thus equal emitted intents have equal keys. -/
theorem triple_exact (h : extent rs a = [u, v, w]) (hp : Triple u v w es) :
    extent rs (common es) = es := by
  obtain ⟨huv, huw, hvw⟩ := triple_pairs h
  obtain ⟨hu, hv, hw⟩ := triple_singletons h
  rcases hp with rfl | ⟨hn, hp⟩ | ⟨hn, hp⟩ | ⟨hn, hp⟩ |
    ⟨hn, he, hf, rfl⟩ | ⟨hn, he, hf, rfl⟩ | ⟨hn, he, hf, rfl⟩
  · exact extent_common h
  · exact pair_exact (huv.mpr hn) hp
  · exact pair_exact (huw.mpr hn) hp
  · exact pair_exact (hvw.mpr hn) hp
  · rw [common_singleton, hu, he, hf]; exact ⟨Ne.symm hn, Ne.symm hn⟩
  · rw [common_singleton, hv, he, hf]; exact ⟨Ne.symm hn, Ne.symm hn⟩
  · rw [common_singleton, hw, he, hf]; exact ⟨Ne.symm hn, Ne.symm hn⟩

/-- The keys themselves are exactly the nonempty closed subextents, not just
some family whose intersections happen to yield the right intents. -/
theorem triple_iff_extent (h : extent rs a = [u, v, w]) :
    Triple u v w es ↔ es.Sublist [u, v, w] ∧ es ≠ [] ∧ extent rs (common es) = es := by
  constructor
  · intro hp
    have he := triple_exact h hp
    obtain ⟨_, hab, hn⟩ := (triple_iff_closed h).mp ⟨es, hp, rfl⟩
    rw [he] at hn
    refine ⟨?_, hn, he⟩
    rw [← he, extent_restrict h hab]
    exact List.filter_sublist
  · rintro ⟨hs, hn, he⟩
    obtain ⟨fs, hp, hf⟩ := triple_iff_intersections.mpr ⟨es, hs, hn, rfl⟩
    rw [← he, hf, triple_exact h hp]
    exact hp

end Frontier.Terminals
