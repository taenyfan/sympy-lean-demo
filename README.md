# Checking SymPy’s denominator exclusions with Lean

Solve `(x^2 - 1)/(x - 1) = 2` over the real numbers. Cancelling gives `x + 1 = 2`, so the candidate is `x = 1`. The original denominator is zero at `1`, so the equation has no real solutions. This demo shows how Lean can verify the agent’s list of excluded values and catch a missing exclusion.

## Your first Lean check

You can do this walkthrough in your browser without installing Lean or using an API key.

1. Open [Lean 4 Web](https://live.lean-lang.org/) and select a Mathlib environment.
2. Paste the [correct exclusion proof](examples/correct-exclusion/CheckExclusions.lean). The statement says `x - 1 = 0` if and only if `x = 1`. Put your cursor at the end of the proof. **No goals** means Lean accepted it.
3. Replace it with the [missing exclusion proof](examples/missing-exclusion/CheckExclusions.lean). This time the exclusion list is empty, so the proof would have to show `x - 1 ≠ 0` for every real `x`. Lean reports **unsolved goals**. Try substituting `x = 1` by hand to see why the claim is false.
4. Compare [JSON A](examples/correct-exclusion/equation.json), which records the same denominator in both cases, with the [correct JSON B](examples/correct-exclusion/sympy_answer.json) and the [deliberately wrong JSON B](examples/missing-exclusion/sympy_answer.json). Changing `excluded_values` changes the statement that Lean has to prove.

| Example | Original denominators (JSON A) | Reported exclusions (JSON B) | Expected Lean result |
| --- | --- | --- | --- |
| [Correct exclusion](examples/correct-exclusion/CheckExclusions.lean) | `x - 1` | `["1"]` | `No goals` |
| [Missing exclusion](examples/missing-exclusion/CheckExclusions.lean) | `x - 1` | `[]` | Unsolved goal because `x = 1` makes the denominator zero |
| [Two denominators](examples/two-denominators/CheckExclusions.lean) | `x - 1`, `x - 2` | `["1", "2"]` | `No goals` |

The first example comes from a solver run. The other two examples are constructed to exercise the checker. [GitHub Actions](.github/workflows/lean-exclusions.yml) runs all three examples on pushes and pull requests. A passing run includes Lean reporting an unsolved goal for the deliberately wrong list.

To regenerate a Lean file from its saved JSON pair, run this from the repository root with Python 3.10 or later.

```sh
python3 check_exclusions.py examples/correct-exclusion
```

## How the workflow works

1. The user enters the original question in natural language.
2. OpenAI Structured Outputs extracts both sides of the original equation and lists the denominators from both sides before simplification. It saves the result as **JSON A** (`equation.json`).
3. The agent receives the original question and uses the K-Dense SymPy skill to solve it. Structured Outputs saves the explanation and the reported exclusions as **JSON B** (`sympy_answer.json`). The terminal displays the explanation.
4. `check_exclusions.py` generates a Lean theorem using only JSON A and JSON B. `run_question.py` runs Lean locally to check the proof.

If the exclusion list is **empty**, the theorem says every original denominator is nonzero for every real `x`. When JSON A has no denominators either, this condition is automatically true.

If the exclusion list **has values**, the theorem says that, for every real `x`,

```text
(denominator 1 = 0 OR denominator 2 = 0 OR …)
  if and only if
(x = exclusion 1 OR x = exclusion 2 OR …)
```

The prototype checks denominator exclusions over the reals. Specify the real domain in the question when generating a record for Lean. The checker supports integer constants and denominators of the form `x - integer`. Its theorem covers the reported exclusion set. Verifying the full solution set would require a separate theorem.

## Set up local Lean once

Install [Lean with Elan](https://lean-lang.org/install/manual/). From the repository root, download Mathlib and its prebuilt files for the pinned Lean version. If `lake` is missing from your terminal after installation, run `source "$HOME/.elan/env"` first.

```sh
lake update
lake exe cache get
```

Try the local checker with a saved example before using the API.

```sh
python3 check_exclusions.py examples/correct-exclusion --verify
```

## Run the agent live

You’ll need [`uv`](https://docs.astral.sh/uv/), `OPENAI_API_KEY` set in your terminal, API access to the model named in `solve_equation.py`, and the [K-Dense SymPy skill](https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/sympy) installed at `~/.agents/skills/sympy/`.

```sh
uv run run_question.py 'Solve (x^2 - 1)/(x - 1) = 2 for x over the real numbers.'
```

The command prints the agent’s answer, saves both JSON files and `CheckExclusions.lean`, and runs Lean automatically. It reports success only when Lean accepts the proof. If Lean reports an error, the command exits with an error and keeps the saved files.

## Acknowledgments

The solver uses the K-Dense SymPy skill. Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, and Aubrey M. Brueckner (2026). [Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents](https://arxiv.org/abs/2609.00065).
