import Std

/-! Binary incidence, double derivation, and the target Hasse relation.
A context is a list of rows. Identical rows and empty dimensions are allowed. -/
namespace Frontier

abbrev Row (α : Type) := α → Prop
variable {α : Type}

def Sub (a b : Row α) : Prop := ∀ j, a j → b j
def Proper (a b : Row α) : Prop := Sub a b ∧ a ≠ b
def Meet (a b : Row α) : Row α := fun j => a j ∧ b j
def Drop (b : Row α) (j : α) : Row α := fun i => b i ∧ i ≠ j
def Add (b : Row α) (j : α) : Row α := fun i => b i ∨ i = j
def Empty : Row α := fun _ => False

def Close (rs : List (Row α)) (b : Row α) : Row α :=
  fun j => ∀ r ∈ rs, Sub b r → r j

def Closed (rs : List (Row α)) (b : Row α) : Prop := Close rs b = b

def Cover (rs : List (Row α)) (a b : Row α) : Prop :=
  Closed rs a ∧ Closed rs b ∧ Proper a b ∧ ¬ ∃ d, Closed rs d ∧ Proper a d ∧ Proper d b

theorem sub_refl (a : Row α) : Sub a a := fun _ h => h

theorem sub_trans {a b c : Row α} (h : Sub a b) (k : Sub b c) : Sub a c :=
  fun j hj => k j (h j hj)

theorem sub_antisymm {a b : Row α} (h : Sub a b) (k : Sub b a) : a = b :=
  funext fun j => propext ⟨h j, k j⟩

theorem extensive (rs : List (Row α)) (b : Row α) : Sub b (Close rs b) :=
  fun j hj _ _ hb => hb j hj

theorem mono {rs : List (Row α)} {a b : Row α} (h : Sub a b) : Sub (Close rs a) (Close rs b) :=
  fun _ hj r hr hb => hj r hr (sub_trans h hb)

theorem close_closed (rs : List (Row α)) (a : Row α) : Closed rs (Close rs a) := by
  apply sub_antisymm _ (extensive _ _)
  exact fun j hj r hr ha => hj r hr (fun i hi => hi r hr ha)

theorem least {rs : List (Row α)} {a b : Row α} (h : Sub a b) (hb : Closed rs b) :
    Sub (Close rs a) b := by
  have t := mono (rs := rs) h
  unfold Closed at hb
  rwa [hb] at t

end Frontier
