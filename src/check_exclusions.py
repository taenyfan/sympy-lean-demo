"""Generate and optionally run a Lean check for the solver's exclusions."""

import argparse
import json
import re
import shutil
import subprocess
from os import environ
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def original_denominators(original: dict) -> list[str]:
    domain = original.get("domain")
    if not isinstance(domain, str) or domain.casefold() not in {
        "real", "reals", "real numbers", "the real numbers", "ℝ",
    }:
        raise SystemExit("This checker supports equations over the real numbers.")

    variable = original.get("variable")
    if not isinstance(variable, str) or not variable:
        raise SystemExit("JSON A must contain the original variable.")

    if "denominators" in original:
        if original.get("denominator") is not None:
            raise SystemExit("Use either denominator or denominators in JSON A.")
        denominators = original["denominators"]
    else:
        # Older records stored a single denominator as text.
        denominator = original.get("denominator")
        denominators = [denominator] if denominator is not None else None
    if not isinstance(denominators, list):
        raise SystemExit("JSON A must report a denominator list or a single denominator.")

    return [to_lean_denominator(value, variable) for value in denominators]


def to_lean_denominator(value: object, variable: str) -> str:
    """Translate a supported denominator without copying raw text into Lean."""
    if not isinstance(value, str):
        raise SystemExit("Each original denominator must be text.")

    text = value.strip()
    if re.fullmatch(r"-?[0-9]+", text):
        return f"({int(text)} : ℝ)"

    match = re.fullmatch(rf"{re.escape(variable)}\s*-\s*(-?[0-9]+)", text)
    if match:
        return f"x - ({int(match.group(1))} : ℝ)"

    raise SystemExit("This checker supports integer constants and x - integer denominators.")


def reported_exclusions(answer: dict) -> list[int]:
    values = answer.get("excluded_values")
    if values is None:
        raise SystemExit("JSON B contains no reported exclusion list to check.")
    if not isinstance(values, list):
        raise SystemExit("JSON B must report exclusions as a list.")

    exclusions = []
    for value in values:
        if not isinstance(value, str) or re.fullmatch(r"-?[0-9]+", value) is None:
            raise SystemExit("This checker supports integer exclusions written as strings.")
        exclusions.append(int(value))
    return exclusions


def make_lean_check(denominators: list[str], exclusions: list[int]) -> str:
    if not exclusions:
        # An empty list claims every original denominator is always nonzero.
        # With no denominators, there is nothing that can be zero.
        all_nonzero = " ∧ ".join(f"{term} ≠ 0" for term in denominators) or "True"
        return f"""import Mathlib

-- JSON B reports no exclusions.
theorem exclusions_check (x : ℝ) : {all_nonzero} := by
  norm_num [sub_eq_zero]
"""

    # If there are no denominators, none can be zero.
    any_zero = " ∨ ".join(f"{term} = 0" for term in denominators) or "False"
    any_excluded = " ∨ ".join(f"x = ({value} : ℝ)" for value in exclusions)
    return f"""import Mathlib

-- The left side comes from JSON A. The right side comes from JSON B.
theorem exclusions_check (x : ℝ) :
    ({any_zero}) ↔
    ({any_excluded}) := by
  norm_num [sub_eq_zero, or_assoc, or_left_comm, or_comm]
"""


def write_lean_check(folder: Path) -> Path:
    original = json.loads((folder / "equation.json").read_text(encoding="utf-8"))
    answer = json.loads((folder / "sympy_answer.json").read_text(encoding="utf-8"))
    lean_code = make_lean_check(original_denominators(original), reported_exclusions(answer))

    proof_path = folder / "CheckExclusions.lean"
    proof_path.write_text(lean_code, encoding="utf-8")
    return proof_path


def verify_lean_check(proof_path: Path) -> None:
    lake = shutil.which("lake") or Path.home() / ".elan" / "bin" / "lake"
    try:
        result = subprocess.run(
            [str(lake), "env", "lean", str(proof_path.resolve())],
            cwd=PROJECT_ROOT,
            env={**environ, "ELAN_NO_OVERRIDE_NOTICE": "1"},
        )
    except FileNotFoundError:
        raise SystemExit("Lean check could not run. Install Lean and Mathlib using the README.") from None

    if result.returncode != 0:
        raise SystemExit("Lean check failed. See the Lean output above for details.")
    print("Lean verified the reported denominator exclusions.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the Lean exclusion check.")
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--verify", action="store_true", help="Run Lean on the generated file.")
    args = parser.parse_args()

    proof_path = write_lean_check(args.run_folder)
    print(f"Generated {proof_path}", flush=True)
    if args.verify:
        verify_lean_check(proof_path)


if __name__ == "__main__":
    main()
