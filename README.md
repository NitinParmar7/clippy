# Clippy

A small command-line AI coding agent. Give it a task in plain English and it
explores a project, reads and edits files, and runs Python scripts on its own,
looping until it has an answer.

Clippy calls an LLM through [OpenRouter](https://openrouter.ai) using the
OpenAI-compatible API. It started as a [Boot.dev](https://boot.dev) guided
project and is my starting point for building a more capable coding assistant.

```text
$ uv run main.py "fix the bug: 3 + 7 * 2 should be 17, not 20"
 - Calling function: get_files_info
 - Calling function: get_file_content
 - Calling function: write_file
 - Calling function: run_python_file
Final response:
I fixed the operator precedence in calculator/pkg/calculator.py. ...
```

## How it works

1. `main.py` sends your prompt and a system prompt to the model, along with
   JSON schemas describing the available tools.
2. If the model replies with tool calls, `call_function.py` runs them and
   appends the results to the conversation.
3. This repeats until the model replies with plain text (the final answer) or
   `MAX_AGENT_ITERATION` is reached.

### Tools available to the model

| Tool               | What it does                                           |
| ------------------ | ------------------------------------------------------ |
| `get_files_info`   | List files in a directory with sizes                   |
| `get_file_content` | Read a file (truncated at `MAX_CHARS` characters)      |
| `write_file`       | Create or overwrite a file, creating folders as needed |
| `run_python_file`  | Run a `.py` file with optional arguments (30s timeout) |

### Safety model

Every tool is confined to a single working directory (`WORKING_DIR` in
`config.py`, default `./calculator`). The path is injected by the program, so
the model cannot choose it, and paths that resolve outside it are rejected.

> **Warning:** `run_python_file` executes model-written code on your machine
> with no sandbox. Only point Clippy at projects you are happy for it to modify
> and run. See [Known limitations](#known-limitations).

## Getting started

Requirements: Python 3.13+, [uv](https://docs.astral.sh/uv/), and an
[OpenRouter API key](https://openrouter.ai/keys).

```bash
git clone https://github.com/NitinParmar7/clippy.git
cd clippy
uv sync
echo 'OPENROUTER_API_KEY=your-key-here' > .env
```

## Usage

```bash
uv run main.py "list the files in the project"
uv run main.py "explain how the calculator handles operator precedence"
uv run main.py "add a unit test for division" --verbose
```

`--verbose` prints your prompt, the arguments of each tool call, tool results
and token usage.

## Configuration

Edit `config.py`:

| Setting               | Default        | Meaning                                  |
| --------------------- | -------------- | ---------------------------------------- |
| `WORKING_DIR`         | `./calculator` | Directory the agent may read/write/run   |
| `MAX_CHARS`           | `10_000`       | Max characters returned per file read    |
| `MAX_AGENT_ITERATION` | `20`           | Max model round-trips before giving up   |

The model (`openrouter/free`) and base URL are currently hard-coded in
`main.py`.

## Project layout

```text
main.py            CLI entry point and the agent loop
call_function.py   Tool registry and dispatcher
config.py          Settings
prompts.py         System prompt
functions/         One module per tool (implementation + JSON schema)
calculator/        Sample project the agent works on (its sandbox)
test_*.py          Manual check scripts for each tool
```

## Testing the tools

The `test_*.py` files are manual scripts that print results for each tool:

```bash
uv run python test_get_files_info.py
uv run python test_get_file_content.py
uv run python test_run_python_file.py
uv run python test_write_file.py   # overwrites calculator/lorem.txt
```

The sample calculator has its own tests:

```bash
cd calculator && uv run python tests.py
```

## Known limitations

- No sandbox: executed code runs as your user with your environment variables.
- Single-shot: one prompt per run, no interactive chat or memory between runs.
- Calculator sample supports only `+ - * /` with space-separated tokens.
- Tests are print-based rather than automated assertions.

## Roadmap

- Interactive chat mode with conversation history
- Confirmation prompts and diff previews before writes and execution
- Docker sandbox for code execution
- More tools (search, git, run tests)
- Automated tests and CI

## Acknowledgements

Built from the [Boot.dev](https://boot.dev) "AI Agent" project.
