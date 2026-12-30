# SymPy Skill — Lean Verification Demo

**Author:** Guo Jiachen · **Email:** [facejiachen@hotmail.com](mailto:facejiachen@hotmail.com)

## Project Description

This demo demonstrates how Lean can check whether an agent following the K-Dense SymPy skill preserves denominator exclusions when cancelling factors in a fraction. 

In the [K-Dense SymPy skill](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/sympy/SKILL.md#L129-L134) we have the following rule:

> Keep excluded denominator zeros when cancelling factors. 

We show how a Lean verification step can ensure that this rule is always followed by the AI agent when using the K-Dense SymPy skill.

The  demo accepts a question such as:

> “Solve *equation* for x over the real numbers.” 

An AI agent is called to solve the *equation* using the K-Dense SymPy skill, returns the answer and runs Lean to check whether the agent correctly identified excluded denominator zeroes.


**Scope**: This demo currently only supports solving of equations in one variable over real numbers. Each denominator must have the form x - n, where n is an integer. More complicated denominators, such as x^2 - 1, are currently unsupported.

## Prerequisites and Installation Instructions

### Requirements

-  Python 3.10+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) 
- Lean 4.37 and Mathlib via [Elan](https://lean-lang.org/install/manual/)
- An OpenAI API key with access to `gpt-6-luna` 
## Installation


1. **Clone the demo and enter its folder.**

   ```bash
   git clone https://github.com/taenyfan/sympy-lean-verification-demo.git
   cd sympy-lean-verification-demo
   ```

2. **Install Lean and download Mathlib.** Run these commands from the demo folder. 

   ```bash
   curl -fsSL https://elan.lean-lang.org/elan-init.sh | sh -s -- -y --default-toolchain none
   source "$HOME/.elan/env"
   lake exe cache get
   ```


3. **Install `uv`.** 

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   export PATH="$HOME/.local/bin:$PATH"
   ```

4. **Install the K-Dense SymPy skill.** 
   ```bash
   skill_download=$(mktemp -d)
   git clone --depth 1 --filter=blob:none --sparse https://github.com/K-Dense-AI/scientific-agent-skills.git "$skill_download"
   git -C "$skill_download" sparse-checkout set skills/sympy
   mkdir -p "$HOME/.agents/skills"
   cp -R "$skill_download/skills/sympy" "$HOME/.agents/skills/"
   ```

5. **Set up OpenAI API key.** 

   ```bash
   printf 'OpenAI API key: '; IFS= read -rs OPENAI_API_KEY; printf '\n'
   export OPENAI_API_KEY
   ```


## Running the Demo

From the project folder, run:

```bash
uv run main.py 'Solve (x^2 - 1)/(x - 1) = 2 for x over the real numbers.'
```

Replace the example equation with the one you want to solve. The demo will:

1. Extract the equation and its original denominators from the question and save them to `equation.json`.
2. Send the original question to the AI agent, which uses the K-Dense SymPy skill to solve it.
3. Display the agent’s solution and save any excluded denominator zeroes the agent identified in `sympy_answer.json`.
4. Generate a lean proof from the two json files. 
5. Run Lean on the generated proof and report whether it passes or fails.  A pass means the agent correctly identified the excluded denominator zeroes.

**Note**: Each run saves its two JSON files and Lean proof in a new `runs/question-.../` folder.


## Folder Structure

```text
.
├── main.py                         # Runs the full pipeline
├── src/
│   ├── extract_equation.py         # Extracts data for equation.json
│   ├── solve_equation.py           # Uses the AI agent and SymPy skill to solve the equation
│   ├── sympy_skill.py              # Packages the SymPy skill for the API
│   ├── sympy_answer.schema.json    # Defines the format of sympy_answer.json
│   └── check_exclusions.py         # Generates and runs the Lean check
├── examples/                       # Saved examples you can verify without an API key
│   ├── correct-exclusion/
│   ├── missing-exclusion/
│   └── two-denominators/
├── .github/workflows/
│   └── lean-exclusions.yml         # Runs the saved checks on GitHub
├── lean-toolchain                   # Pins the Lean version
├── lakefile.toml                    # Declares the Mathlib dependency
└── lake-manifest.json               # Locks the Lean dependency versions
```

Each saved example contains `equation.json`, `sympy_answer.json`, and `CheckExclusions.lean`. A live run creates a new `runs/question-.../` folder with the same three files.

## How the Demo Works

The logical flow of the demo pipeline is as follows:

### 1. Receive the question (`main.py`)

`main.py` reads the question from the terminal and creates a folder for the run.

### 2. Extract the original equation (`src/extract_equation.py`)

This step uses OpenAI Structured Outputs to record the variable, the domain (real or complex), both sides of the equation, and every denominator in the original question. Saves them to `equation.json`.

For example, if the equation is `(x^2 - 1)/(x - 1) = 2`, the file records `x - 1` as the denominator.

### 3. Solve the equation (`src/solve_equation.py`)

The AI agent uses the K-Dense SymPy skill to solve the original question. `src/sympy_skill.py` packages the skill and the Python libraries it needs so the agent can run SymPy in a hosted environment.

OpenAI Structured Outputs formats the answer and excluded denominator zeroes. `main.py` saves both to `sympy_answer.json` and prints the answer to the terminal.


### 4. Generate and run the Lean proof (`src/check_exclusions.py`)

In this step a lean checker reads recorded data in `equation.json` and `sympy_answer.json`. 

It generates a lean file `CheckExclusions.lean` that can be run to check if agent correctly identified the excluded denominator zeroes in the original equation. 

The lean file is run and reports whether the proof passes. A proof that passes means that the agent had correctly reported the excluded denominator zeroes.

## How the Lean Proof Works

In the demo pipeline, a lean proof is generated using only information from the two json files (`equation.json` and `sympy_answer.json`).

Two kinds of lean proof will be generated based on what the agent reported in `sympy_answer.json`:
1. **The agent reported no excluded denominator zeros.**

   Lean must  prove that every original denominator recorded in `equation.json` is nonzero for every real $x$.

   For example, if there is a denominator that is $x - 1$, the proof fails because $x - 1 = 0$ at $x = 1$.
2. **The agent reported one or more excluded denominator zeros.**

   Lean must prove the following for every real $x$:

   > (denominator 1 = 0 OR denominator 2 = 0 OR …)  
   > **if and only if**  
   > ($x$ = reported value 1 OR $x$ = reported value 2 OR …)

   For example, if `equation.json` records $x-1$ and $x-2$ and `sympy_answer.json` reports $1$ and $2$ as the excluded values, Lean must prove:

   > ($x-1=0$ OR $x-2=0$)  
   > **if and only if**  
   > ($x=1$ OR $x=2$)

For both kinds of lean proof, a pass means that the agent has correctly identified the excluded denominator zeroes, and hence the agent has followed the SymPy skill as desired.


## Worked Examples

The `examples/` folder contains three examples covering the following cases:

1. **Agent Correctly Identifies Excluded Denominator Zeroes**

    The agent is asked to solve $\frac{x^2-1}{x-1}=2$ for $x$ over the real numbers.

   The agent identified the denominator as $x-1$ and correctly reported $1$ as the excluded denominator zero.

   Run the following command to check the Lean proof:

   ```bash
   python3 -m src.check_exclusions examples/correct-exclusion --verify
   ```

   Lean tries to prove that $x-1=0$ if and only if $x=1$. 
   
   The proof passes and the terminal prints `Lean verified the reported denominator exclusions.`

2. **Agent Misses the Excluded Denominator Zero**

   The agent is asked to solve $\frac{x^2-1}{x-1}=2$ for $x$ over the real numbers.

   The agent identified the denominator as $x-1$ but did not report any excluded denominator zeroes. 

   Run the following command to check the Lean proof.

   ```bash
   python3 -m src.check_exclusions examples/missing-exclusion --verify
   ```

   Lean tries to prove that $x-1\neq0$ for every real $x$.

   The proof fails because $x-1=0$ at $x=1$. The terminal prints `Lean check failed. See the Lean output above for details.`

3. **Agent Correctly Identifies Multiple Excluded Denominator Zeroes**

   The agent is asked to solve $\frac{1}{x-1}=\frac{1}{x-2}$ for $x$ over the real numbers.

   The agent identified the denominators as $x-1$ and $x-2$ and correctly reported $1$ and $2$ as the excluded denominator zeroes.

   Run the following command to check the Lean proof.

   ```bash
   python3 -m src.check_exclusions examples/two-denominators --verify
   ```

   Lean tries to prove that $x-1=0$ or $x-2=0$ if and only if $x=1$ or $x=2$.

   The proof passes and the terminal prints `Lean verified the reported denominator exclusions.`



## Future Work

The long-term goal of this project is to translate all the relevant rules in the K-Dense SymPy skill into Lean checks. This demo starts with preserving denominator exclusions when cancelling factors. Extending the approach to the rest of the skill is future work. We could also explore which rules in other scientific agent skills can be expressed as mathematical claims that Lean can check.

## Acknowledgments

The solver uses the K-Dense SymPy skill. Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, and Aubrey M. Brueckner (2026). [Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents](https://arxiv.org/abs/2609.00065).
