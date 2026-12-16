# Repository Guidelines

## Project Structure

This teaching repository ports the Go harness in `../agent-harness` to Python. Keep the model request, response and local execution visible in the trace. Start changes on the earliest affected stage and carry them forward. Compare adjacent stages with commands such as `git diff 02-conversation 03-tools`.

| Branch | Where to work |
| --- | --- |
| `01-prompt` | `src/harness/cli.py` sends one prompt and prints text blocks, stop reason and token counts. |
| `02-conversation` | `agent.py` owns the conversation history. `cli.py` adds interactive input, `trace.py` prints exchanges, and `session.py` writes `session-log-<id>.md`. |
| `03-tools` | `Agent.run` drives the tool loop. `tools.py` registers `read_file` and `list_dir`. |
| `04-harness`, `main` | The registry adds `bash`. The CLI supplies the approval hook and the agent enforces the turn limit. |

## Development Commands

Use Python 3.12 and run these commands from the repository root.

- `uv sync --locked` installs dependencies from `uv.lock`. The Anthropic SDK is the only runtime dependency.
- `uv run harness --help` shows the flags available on the current branch.
- `uv run harness "Explain token usage"` sends a live request. Let `anthropic.Anthropic()` obtain credentials from `ANTHROPIC_API_KEY` or an `ant auth login` profile. Keep secrets out of source code and CLI flags.
- From stage 2, `uv run harness` starts a conversation and `-v` prints request and response JSON. In stage 4, `--ask` prompts before each tool call.
- `uv build` creates a wheel and source distribution in `dist/`.

## Agent Loop (Stages 3 and 4)

Keep the loop readable in `Agent.run`. On every request, send the full message history and tool definitions. Append the complete assistant content, including thinking blocks, before executing tools. Read each tool’s parsed `block.input` and pair its result with the original `tool_use_id`. Return all results for a turn in one user message. Report tool failures and approval denials with `is_error: True` so the model can recover. In stage 4, honor `max_turns` even if the model keeps requesting tools.

Add a tool in `default_tools()` with its name, description, JSON schema and handler. Keep the registry independent of the agent and use `truncate` to bound output that re-enters the conversation.

The demo uses `claude-opus-5-5` without a date suffix. Use automatic tool choice and preserve thinking blocks. To tune thinking depth, use `output_config.effort` (default `medium`). This model rejects disabled thinking, `budget_tokens` and forced tool choice. Keep the hand-written loop visible. Streaming, prompt caching, context compaction, subagents, refusal fallbacks and the SDK tool runner are outside the demo’s scope.

## Coding Style and Tests

Use four-space indentation, snake_case Python names and type annotations. Spell CLI flags in kebab-case, such as `--max-tokens`. The project has no configured formatter, linter or coverage threshold.

Run `uv run pytest`. Name files `tests/test_*.py` and functions `test_*`. For CLI tests, replace the Anthropic client and use `capsys` to check stdout and stderr. From stage 2, `tests/conftest.py` provides a local fake Messages API. Supply one response per expected turn and assert on the captured request bodies. For example, `uv run pytest tests/test_agent.py -k parallel` checks tool-result grouping from stage 3 onward.

## Commits and Pull Requests

Use a short German stage subject such as `Stufe 1: ein Prompt, eine Antwort`. Identify the stage and observable change in the pull request. List the checks you ran and include a sample invocation and output when CLI behavior changes.
