import Frontier.Core

/-! The dense union-of-holes algorithm, at the level of sets. A table bit is
indexed by a residual set `Y` and a lane `T ⊆ P`. Neither the number of free
coordinates nor the representation of the table as words matters here. -/
namespace Frontier.Holes

variable {α : Type}

def hole (r : Row α) : Row α := fun j => ¬ r j
def union (X Y : Row α) : Row α := fun j => X j ∨ Y j
def residual (P H : Row α) : Row α := Meet H (hole P)

theorem hole_hole (X : Row α) : hole (hole X) = X := by
  funext j
  exact propext Classical.not_not

/-- Choose a sublist of generators, possibly empty, and take its union. -/
def IsUnion (gs : List (Row α)) (X : Row α) : Prop :=
  ∃ ss, List.Sublist ss gs ∧ ∀ j, X j ↔ ∃ H ∈ ss, H j

/-- The union of *all* generators that fit inside `X`. -/
def covered (gs : List (Row α)) (X : Row α) : Row α :=
  fun j => ∃ H ∈ gs, H j ∧ Sub H X

theorem union_iff_covered (gs : List (Row α)) (X : Row α) :
    IsUnion gs X ↔ Sub X (covered gs X) := by
  constructor
  · rintro ⟨ss, hs, he⟩ j hj
    obtain ⟨H, hH, hjH⟩ := (he j).mp hj
    exact ⟨H, hs.subset hH, hjH, fun k hk => (he k).mpr ⟨H, hH, hk⟩⟩
  · classical
    intro hc
    refine ⟨gs.filter (fun H => decide (Sub H X)), List.filter_sublist, ?_⟩
    intro j
    simp only [List.mem_filter, decide_eq_true_eq]
    constructor
    · intro hj
      obtain ⟨H, hH, hjH, hs⟩ := hc j hj
      exact ⟨H, ⟨hH, hs⟩, hjH⟩
    · rintro ⟨H, ⟨_, hs⟩, hjH⟩
      exact hs j hjH

/-- A missing attribute has to be omitted by some row containing `B`. -/
theorem union_iff_closed (rs : List (Row α)) (B : Row α) :
    IsUnion (rs.map hole) (hole B) ↔ Closed rs B := by
  rw [union_iff_covered]
  constructor
  · intro hc
    apply sub_antisymm _ (extensive rs B)
    intro j hj
    apply Classical.byContradiction
    intro hn
    obtain ⟨H, hH, hjH, hs⟩ := hc j hn
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hH
    exact hjH (hj r hr fun k hk => Classical.byContradiction fun h => hs k h hk)
  · intro hb j hj
    apply Classical.byContradiction
    intro hn
    apply hj
    rw [← show Close rs B = B from hb]
    intro r hr hbr
    exact Classical.byContradiction fun h =>
      hn ⟨hole r, List.mem_map.mpr ⟨r, hr, rfl⟩, h, fun k hk hbk => hk (hbr k hbk)⟩

/-- Bit `T` of the enable mask for generator `H`. -/
def Enabled (P T H : Row α) : Prop := Sub (Meet H P) T

/-- Keep the old bit, or move an enabled bit from a source cell `Z`. -/
def step (P H : Row α) (D : Row α → Row α → Prop) (Y T : Row α) : Prop :=
  D Y T ∨ (Enabled P T H ∧ ∃ Z, D Z T ∧ Y = union Z (residual P H))

/-- A newly reached destination already contains the residual, so reading it
again during an in-place update cannot add another bit. -/
theorem step_idem (P H : Row α) (D : Row α → Row α → Prop) :
    step P H (step P H D) = step P H D := by
  funext Y T
  apply propext
  refine ⟨?_, Or.inl⟩
  rintro (old | ⟨he, Z, hz, rfl⟩)
  · exact old
  rcases hz with hz | ⟨_, W, hw, rfl⟩
  · exact .inr ⟨he, Z, hz, rfl⟩
  · refine .inr ⟨he, W, hw, ?_⟩
    funext j
    simp [union]

/-- `Lane P gs Y T` is bit `T` of `D[Y]`. The head is the last generator
processed; the initial cell is empty and has every valid lane set. -/
def Lane (P : Row α) : List (Row α) → Row α → Row α → Prop
  | [] => fun Y T => Sub T P ∧ Y = Empty
  | H :: gs => step P H (Lane P gs)

/-- Only residual bits need witnesses: the lane already supplies `T`. Each
witness must fit in the *whole* target, not just its residual projection. -/
theorem lane_iff_covered (P : Row α) (gs : List (Row α)) (Y T : Row α) :
    Lane P gs Y T ↔ Sub T P ∧ Sub Y (hole P) ∧ Sub Y (covered gs (union Y T)) := by
  induction gs generalizing Y with
  | nil =>
    rw [Lane]
    constructor
    · rintro ⟨ht, rfl⟩
      exact ⟨ht, fun _ h => False.elim h, fun _ h => False.elim h⟩
    · rintro ⟨ht, _, hc⟩
      refine ⟨ht, sub_antisymm ?_ (fun _ h => False.elim h)⟩
      intro j hj
      obtain ⟨_, h, _⟩ := hc j hj
      cases h
  | cons H gs ih =>
    rw [Lane]
    constructor
    · rintro (old | ⟨he, Z, hz, rfl⟩)
      · obtain ⟨ht, hd, hc⟩ := (ih Y).mp old
        refine ⟨ht, hd, ?_⟩
        intro j hj
        obtain ⟨G, hg, hjg, hs⟩ := hc j hj
        exact ⟨G, .tail _ hg, hjg, hs⟩
      · obtain ⟨ht, hd, hc⟩ := (ih Z).mp hz
        refine ⟨ht, fun j hj => hj.elim (hd j) (fun h => h.2), ?_⟩
        intro j hj
        rcases hj with hj | hj
        · obtain ⟨G, hg, hjg, hs⟩ := hc j hj
          exact ⟨G, .tail _ hg, hjg, fun k hk => (hs k hk).imp_left Or.inl⟩
        · refine ⟨H, .head _, hj.1, ?_⟩
          intro k hk
          by_cases hp : P k
          · exact .inr (he k ⟨hk, hp⟩)
          · exact .inl (.inr ⟨hk, hp⟩)
    · rintro ⟨ht, hd, hc⟩
      by_cases hs : Sub H (union Y T)
      · -- Keep all old witnesses that fit, including overlaps with H.
        let Z := Meet Y (covered gs (union Y T))
        right
        refine ⟨fun j hj => (hs j hj.1).resolve_left (fun h => hd j h hj.2), Z, ?_, ?_⟩
        · apply (ih Z).mpr
          refine ⟨ht, fun j hj => hd j hj.1, ?_⟩
          intro j hj
          obtain ⟨G, hg, hjg, hsub⟩ := hj.2
          exact ⟨G, hg, hjg, fun k hk => (hsub k hk).imp_left fun hy =>
            ⟨hy, G, hg, hk, hsub⟩⟩
        · apply sub_antisymm
          · intro j hj
            obtain ⟨G, hg, hjg, hsub⟩ := hc j hj
            rcases List.mem_cons.mp hg with rfl | hg
            · exact .inr ⟨hjg, hd j hj⟩
            · exact .inl ⟨hj, G, hg, hjg, hsub⟩
          · intro j hj
            rcases hj with hj | hj
            · exact hj.1
            · exact (hs j hj.1).resolve_right fun h => hj.2 (ht j h)
      · -- No witness can be H, so this cell was already set.
        left
        apply (ih Y).mpr
        refine ⟨ht, hd, ?_⟩
        intro j hj
        obtain ⟨G, hg, hjg, hsub⟩ := hc j hj
        exact ⟨G, (List.mem_cons.mp hg).resolve_left (fun e => hs (e ▸ hsub)), hjg, hsub⟩

/-- Subset form of the invariant. The fixed seed `T` can always be included
in a witnessing union since the target already contains it. -/
theorem lane_iff_union (P : Row α) (gs : List (Row α)) (Y T : Row α) :
    Lane P gs Y T ↔ Sub T P ∧ Sub Y (hole P) ∧ IsUnion (T :: gs) (union Y T) := by
  rw [lane_iff_covered, union_iff_covered]
  refine and_congr_right fun ht => and_congr_right fun hd => ?_
  constructor
  · intro hc j hj
    rcases hj with hj | hj
    · obtain ⟨G, hg, hjg, hs⟩ := hc j hj
      exact ⟨G, .tail _ hg, hjg, hs⟩
    · exact ⟨T, .head _, hj, fun _ h => .inr h⟩
  · intro hc j hj
    obtain ⟨G, hg, hjg, hs⟩ := hc j (.inl hj)
    have hne : G ≠ T := fun e => hd j hj (ht j (e ▸ hjg))
    exact ⟨G, (List.mem_cons.mp hg).resolve_left hne, hjg, hs⟩

/-- Each free coordinate has an actual singleton row hole. -/
def Free (rs : List (Row α)) (P : Row α) : Prop :=
  ∀ j, P j → (fun i => i = j) ∈ rs.map hole

/-- Reordering and deduplication are allowed. Pure-P holes may be omitted,
but every other hole (including every deferred singleton) must occur. -/
def Schedule (rs : List (Row α)) (P : Row α) (gs : List (Row α)) : Prop :=
  (∀ H ∈ gs, H ∈ rs.map hole) ∧ (∀ H ∈ rs.map hole, ¬ Sub H P → H ∈ gs)

variable {rs gs : List (Row α)} {P : Row α}

/-- Exact characterization of every bit of the final table. -/
theorem lane_iff_closed (hf : Free rs P) (hs : Schedule rs P gs) (Y T : Row α) :
    Lane P gs Y T ↔ Sub T P ∧ Sub Y (hole P) ∧ Closed rs (hole (union Y T)) := by
  rw [lane_iff_covered, ← union_iff_closed, hole_hole, union_iff_covered]
  refine and_congr_right fun ht => and_congr_right fun hd => ?_
  constructor
  · intro hc j hj
    rcases hj with hj | hj
    · obtain ⟨G, hg, hjg, hsub⟩ := hc j hj
      exact ⟨G, hs.1 G hg, hjg, hsub⟩
    · exact ⟨_, hf j (ht j hj), rfl, fun k hk => .inr (hk.symm ▸ hj)⟩
  · intro hc j hj
    obtain ⟨G, hg, hjg, hsub⟩ := hc j (.inl hj)
    exact ⟨G, hs.2 G hg (fun h => hd j hj (h j hjg)), hjg, hsub⟩

/-- A closed intent occurs at exactly its canonical cell and lane. This is
uniqueness of the table index, not of the sublist of generators. -/
theorem decode_iff (hf : Free rs P) (hs : Schedule rs P gs) (Y T B : Row α) :
    Lane P gs Y T ∧ hole (union Y T) = B ↔
      Closed rs B ∧ Y = residual P (hole B) ∧ T = Meet (hole B) P := by
  rw [lane_iff_closed hf hs]
  constructor
  · rintro ⟨⟨ht, hd, hc⟩, rfl⟩
    rw [hole_hole]
    refine ⟨hc, sub_antisymm ?_ ?_, sub_antisymm ?_ ?_⟩
    · exact fun j hj => ⟨.inl hj, hd j hj⟩
    · exact fun j hj => hj.1.resolve_right fun h => hj.2 (ht j h)
    · exact fun j hj => ⟨.inr hj, ht j hj⟩
    · exact fun j hj => hj.1.resolve_left fun h => hd j h hj.2
  · rintro ⟨hb, rfl, rfl⟩
    have split : union (residual P (hole B)) (Meet (hole B) P) = hole B := by
      apply sub_antisymm
      · exact fun _ h => h.elim And.left And.left
      · intro j hj
        by_cases hp : P j
        · exact .inr ⟨hj, hp⟩
        · exact .inl ⟨hj, hp⟩
    rw [split, hole_hole]
    exact ⟨⟨fun _ h => h.2, fun _ h => h.2, hb⟩, rfl⟩

/-- Membership in the decoded output, independent of enumeration order. -/
def Emits (P : Row α) (gs : List (Row α)) (B : Row α) : Prop :=
  ∃ Y T, Lane P gs Y T ∧ hole (union Y T) = B

theorem emits_iff_closed_of_schedule (hf : Free rs P) (hs : Schedule rs P gs) (B : Row α) :
    Emits P gs B ↔ Closed rs B := by
  unfold Emits
  simp only [decode_iff hf hs]
  constructor
  · rintro ⟨_, _, hb, _⟩
    exact hb
  · exact fun hb => ⟨_, _, hb, rfl, rfl⟩

/-- The full row-hole list needs only the free singleton hypothesis. -/
theorem emits_iff_closed (hf : Free rs P) (B : Row α) :
    Emits P (rs.map hole) B ↔ Closed rs B :=
  emits_iff_closed_of_schedule hf ⟨fun _ h => h, fun _ h _ => h⟩ B

end Frontier.Holes
