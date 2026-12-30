import Mathlib

-- JSON B reports no exclusions.
theorem exclusions_check (x : ℝ) : x - (1 : ℝ) ≠ 0 := by
  norm_num [sub_eq_zero]
