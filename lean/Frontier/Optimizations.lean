import Frontier.Order

/-! Validity conditions for pruning, layout changes, and the small residual sieve. -/
namespace Frontier
variable {α β : Type} {rs : List (Row α)} {a b d : Row α} {i j : α} {t : List α}

-- A previous rejection at j supplies an earlier witness i. It may be used
-- in a descendant only while i remains absent from the current intent.
theorem inherited_rejection (h : Sub a b) (witness : Child rs a j i)
    (absent : ¬ b i) (earlier : i ∉ j :: t) : ¬ Allowed rs b j t := by
  have step : Sub (Add a j) (Add b j) := fun k hk => Or.imp_left (h k) hk
  have hit : Child rs b j i := mono step i witness
  exact fun ok => earlier ((ok.2 i hit).resolve_left absent)

-- Removing an absent column from the live suffix cannot remove a solution
-- with a nonempty extent. The empty extent is dealt with separately.
theorem live_suffix (h : Sub a b) (hj : b j) (nonempty : ∃ r ∈ rs, Sub b r) :
    ∃ r ∈ rs, Sub a r ∧ r j := by
  obtain ⟨r,hr,hb⟩ := nonempty
  exact ⟨r,hr,sub_trans h hb,hb j hj⟩

theorem empty_extent_intent (hb : Closed rs b) (none : ¬ ∃ r ∈ rs, Sub b r) :
    ∀ j, b j := by
  intro j
  have h : Close rs b j := fun r hr s => False.elim (none ⟨r,hr,s⟩)
  exact (show Close rs b = b from hb) ▸ h

-- A group meet (or meet of complements) can be computed independently for
-- every block, even when some selected blocks contain no objects.
theorem grouped_meet (groups : List (List (Row α))) (test : Row α → Prop) :
    (∀ r ∈ groups.flatten, test r) ↔ ∀ g ∈ groups, ∀ r ∈ g, test r := by
  constructor
  · exact fun h g hg r hr => h r (List.mem_flatten.mpr ⟨g,hg,hr⟩)
  · intro h r hr
    obtain ⟨g,hg,hrg⟩ := List.mem_flatten.mp hr
    exact h g hg r hrg

-- Permuting or deduplicating rows preserves derivation. Object labels must
-- still be read from the uncompressed context when reconstructing extents.
theorem repack_rows {ys : List (Row α)} (same : ∀ r, r ∈ ys ↔ r ∈ rs) (b : Row α) :
    Close ys b = Close rs b := by
  funext j
  exact propext ⟨fun h r hr => h r ((same r).mpr hr),fun h r hr => h r ((same r).mp hr)⟩

theorem rank_attributes (rs : List (Row α)) (b : Row α) (p : β → α)
    (onto : ∀ i, ∃ k, p k = i) :
    Close (rs.map fun r => r ∘ p) (b ∘ p) = (Close rs b) ∘ p := by
  funext j
  apply propext
  constructor
  · intro h r hr hbr
    exact h (r ∘ p) (List.mem_map.mpr ⟨r,hr,rfl⟩) (fun k => hbr (p k))
  · intro h r hr hbr
    obtain ⟨s,hs,rfl⟩ := List.mem_map.mp hr
    apply h s hs
    intro i hi
    obtain ⟨k,rfl⟩ := onto i
    exact hbr k hi

-- If a proper closed predecessor includes Fixed, at least two bits are
-- missing. With at most two unfixed bits it must equal Fixed itself.
theorem two_missing (ha : Closed rs a) (lt : Proper a b) (hf : Sub (Fixed rs b) a) :
    ∃ i j, i ≠ j ∧ b i ∧ ¬ a i ∧ b j ∧ ¬ a j := by
  have missing : ∃ i, b i ∧ ¬ a i := by
    apply Classical.byContradiction
    intro h
    apply lt.2
    exact sub_antisymm lt.1 (fun k hk => Classical.byContradiction fun no => h ⟨k,hk,no⟩)
  obtain ⟨k,hk,no⟩ := missing
  apply Classical.byContradiction
  intro h
  have eq : a = Drop b k := by
    apply sub_antisymm (below_drop lt.1 no)
    intro l hl
    exact Classical.byContradiction fun absent => h ⟨l,k,hl.2,hl.1,absent,hk,no⟩
  exact no (hf k ⟨hk,eq ▸ ha⟩)

def Thin (rs : List (Row α)) (b : Row α) : Prop :=
  ∀ i j k, b i → ¬ Fixed rs b i → b j → ¬ Fixed rs b j → b k → ¬ Fixed rs b k →
    i ≠ j → k = i ∨ k = j

theorem only_fixed (thin : Thin rs b) (ha : Closed rs a) (lt : Proper a b)
    (hf : Sub (Fixed rs b) a) : a = Fixed rs b := by
  obtain ⟨p,q,ne,hp,np,hq,nq⟩ := two_missing ha lt hf
  apply sub_antisymm _ hf
  intro k hk
  apply Classical.byContradiction
  intro nk
  have pair := thin p q k hp (fun h => np (hf p h)) hq (fun h => nq (hf q h))
    (lt.1 k hk) nk ne
  exact pair.elim (fun eq => np (eq ▸ hk)) (fun eq => nq (eq ▸ hk))

theorem thin_residual (thin : Thin rs b) (hb : Closed rs b) :
    Residual rs a b ↔ a = Fixed rs b ∧ Closed rs a ∧ Proper a b := by
  constructor
  · intro r
    have ha := projection_closed hb r.1
    exact ⟨only_fixed thin ha r.1.1 (contains_fixed r.1),ha,r.1.1⟩
  · rintro ⟨eq,ha,lt⟩
    have hf : Sub (Fixed rs b) a := by rw [eq]; exact sub_refl _
    obtain ⟨d,hd,_⟩ := above_projection ha lt hf
    have same := only_fixed thin (projection_closed hb hd) hd.1 (contains_fixed hd)
    refine ⟨(same.trans eq.symm) ▸ hd, ?_⟩
    rintro ⟨p,hp,ltp⟩
    exact ltp.2 (eq.trans (only_fixed thin (projection_closed hb hp) hp.1 (contains_fixed hp)).symm)

end Frontier
