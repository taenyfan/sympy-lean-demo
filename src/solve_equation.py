# /// script
# requires-python = ">=3.10"
# dependencies = ["openai>=2.54,<3", "sympy==1.14.0", "mpmath==1.3.0"]
# ///

import argparse
import json
from os import getenv
from pathlib import Path

from openai import OpenAI
from openai.types.responses import Response

# Support both importing this module and running it as a standalone script.
if __package__:
    from .sympy_skill import sympy_shell_tool
else:
    from sympy_skill import sympy_shell_tool


MODEL = "gpt-6-luna"
ANSWER_SCHEMA = Path(__file__).with_name("sympy_answer.schema.json")
INSTRUCTIONS = """
Use the mounted sympy skill to solve the user's question. Read its SKILL.md
and run SymPy in the hosted shell. Locate python_packages.zip beside SKILL.md.
Run Python with PYTHONPATH set to the absolute path of that ZIP and use
python3 -B. Python can import SymPy and mpmath directly from the ZIP, so do not
extract it or download packages.
Write the plain-language reply in the answer field. If you cannot run SymPy,
say so in the answer and set excluded_values to null.
"""


def read_final_answer(response: Response) -> dict:
    """Read the structured final message without mixing in progress updates."""
    if response.status != "completed":
        raise SystemExit(f"The solver response ended with status {response.status}.")

    messages = [
        item for item in response.output
        if item.type == "message" and item.role == "assistant"
        and item.phase != "commentary"
    ]
    if not messages:
        raise SystemExit("The API returned no final solver message.")

    final_messages = [message for message in messages if message.phase == "final_answer"]
    final_message = (final_messages or messages)[-1]
    if final_message.status != "completed":
        raise SystemExit("The final solver message was incomplete.")

    for part in final_message.content:
        if part.type == "refusal":
            raise SystemExit(f"The solver declined the request: {part.refusal}")

    text = "".join(part.text for part in final_message.content if part.type == "output_text")
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        raise SystemExit(f"The solver did not return JSON. Final message began: {text[:240]!r}") from None

    if not isinstance(result, dict) or set(result) != {"answer", "excluded_values"}:
        raise SystemExit("The solver's JSON did not contain the expected answer and exclusions.")
    exclusions = result["excluded_values"]
    if not isinstance(result["answer"], str) or (
        exclusions is not None
        and (not isinstance(exclusions, list) or not all(isinstance(value, str) for value in exclusions))
    ):
        raise SystemExit("The solver returned invalid types for the answer or exclusions.")
    return result


def solve_equation(client: OpenAI, question: str) -> dict:
    schema = json.loads(ANSWER_SCHEMA.read_text(encoding="utf-8"))
    response = client.responses.create(
        model=MODEL,
        input=question,
        instructions=INSTRUCTIONS,
        tools=[sympy_shell_tool()],
        tool_choice="required",
        text={
            "format": {
                "type": "json_schema",
                "name": "sympy_answer",
                "schema": schema,
                "strict": True,
            }
        },
        store=False,
    )
    return read_final_answer(response)


def main() -> None:
    parser = argparse.ArgumentParser(description="Solve a question with the SymPy skill.")
    parser.add_argument("question")
    parser.add_argument("-o", "--output", type=Path, default=Path("sympy_answer.json"))
    args = parser.parse_args()

    if not getenv("OPENAI_API_KEY"):
        parser.exit(1, "Set OPENAI_API_KEY in this Terminal before running the script.\n")
    with OpenAI() as client:
        result = solve_equation(client, args.question)

    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["answer"])


if __name__ == "__main__":
    main()
