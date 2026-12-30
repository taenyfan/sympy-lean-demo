import Mathlib

-- The left side comes from JSON A. The right side comes from JSON B.
theorem exclusions_check (x : ℝ) :
    (x - (1 : ℝ) = 0 ∨ x - (2 : ℝ) = 0) ↔
    (x = (1 : ℝ) ∨ x = (2 : ℝ)) := by
  norm_num [sub_eq_zero, or_assoc, or_left_comm, or_comm]
