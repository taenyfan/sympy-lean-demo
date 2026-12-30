# /// script
# requires-python = ">=3.10"
# dependencies = ["openai>=2.54,<3", "pydantic>=2,<3", "sympy==1.14.0", "mpmath==1.3.0"]
# ///

import argparse
import json
import sys
from os import getenv
from pathlib import Path
from tempfile import mkdtemp

from openai import OpenAI

from src.check_exclusions import verify_lean_check, write_lean_check
from src.extract_equation import extract_equation
from src.solve_equation import MODEL, solve_equation


def run_question(client: OpenAI, question: str, run_folder: Path) -> str:
    # JSON A records the problem before any calculation.
    original = extract_equation(client, question, MODEL)
    equation_path = run_folder / "equation.json"
    equation_path.write_text(original.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(f"Saved JSON A to {equation_path}", file=sys.stderr)

    # The SymPy agent receives the user's original question.
    result = solve_equation(client, question)
    answer_path = run_folder / "sympy_answer.json"
    answer_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Saved JSON B to {answer_path}", file=sys.stderr)
    return result["answer"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Solve one equation and verify its denominator exclusions.")
    parser.add_argument("question")
    args = parser.parse_args()

    if not getenv("OPENAI_API_KEY"):
        parser.exit(1, "Set OPENAI_API_KEY in this Terminal before running the script.\n")

    # A fresh folder keeps the two JSON files from different runs separate.
    runs = Path("runs")
    runs.mkdir(exist_ok=True)
    run_folder = Path(mkdtemp(prefix="question-", dir=runs))

    with OpenAI() as client:
        answer = run_question(client, args.question, run_folder)

    print(answer, flush=True)
    proof_path = write_lean_check(run_folder)
    print(f"Saved Lean proof to {proof_path}", flush=True)
    verify_lean_check(proof_path)


if __name__ == "__main__":
    main()
