# /// script
# requires-python = ">=3.10"
# dependencies = ["openai>=2,<3", "pydantic>=2,<3"]
# ///

import argparse
from os import getenv

from openai import OpenAI
from pydantic import BaseModel


class EquationExtraction(BaseModel):
    variable: str | None
    domain: str | None
    left_hand_side: str | None
    right_hand_side: str | None
    denominators: list[str] | None


EXAMPLE_QUESTION = "Solve (x^2 - 1)/(x - 1) = 2 for x over the real numbers."

EXTRACTION_INSTRUCTIONS = """
Extract one original equation from the user's question. Copy the left-hand side
and right-hand side as written. List every denominator of an explicit fraction
or division on either side, including denominators inside other fractions.
Copy each denominator as written, omitting only parentheses that enclose the
entire denominator. Use an empty list if the equation has no denominators.
Do not rewrite, simplify, cancel, calculate excluded values, or solve.
Copy the requested variable, or infer it when the equation has just one variable.
Leave the variable null if it is ambiguous and the domain null if it is unstated.
If you cannot identify a single unambiguous equation, return null for both
equation sides and denominators.
"""


def extract_equation(
    client: OpenAI, question: str, model: str
) -> EquationExtraction:
    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": EXTRACTION_INSTRUCTIONS},
            {"role": "user", "content": question},
        ],
        text_format=EquationExtraction,
        store=False,
    )
    result = response.output_parsed
    if response.status != "completed" or result is None:
        raise ValueError("The API did not return a completed equation extraction.")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract an original equation as JSON.")
    parser.add_argument("question", nargs="?", default=EXAMPLE_QUESTION)
    parser.add_argument("--model", default=getenv("OPENAI_MODEL", "gpt-6.3-astra"))
    args = parser.parse_args()

    if not getenv("OPENAI_API_KEY"):
        parser.exit(1, "Set OPENAI_API_KEY in your terminal before running this script.\n")

    with OpenAI() as client:
        extracted = extract_equation(client, args.question, args.model)

    print(extracted.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
