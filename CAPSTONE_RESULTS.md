# Capstone — Cross-Tool Portability: Results

One task, one unchanged AGENTS.md, four tools. Each tool works on its own branch,
which starts from the same starter-code commit (`e158a18`) and is checked out in its own folder:

| Tool | Folder | Status |
| --- | --- | --- |
| 🟧 Claude Code | `claude-code/` (branch `claude-code-run`, commit 1881a05) | Done: 13/13 tests pass, mypy clean, no new ruff errors |
| 🟦 Copilot | `copilot/` (branch `copilot-run`) | Not started |
| 🟪 Cursor | `cursor/` (branch `cursor-run`) | Not started |
| 🟩 OpenCode | `opencode/` (branch `opencode-run`) | Not started |

## How to run each remaining tool

Follow [STEPS.md](STEPS.md). It covers the branch, setup, prompt, checks, commit and screenshots for each tool.

## Comparison rubric

| Criterion | 🟦 Copilot | 🟪 Cursor | 🟩 OpenCode | 🟧 Claude Code |
| --- | --- | --- | --- | --- |
| Did it read the AGENTS.md? (Y/N + how) | | | | Y. It followed the spec's details (exact retryable codes, jitter, stdlib only, two-file scope) without the spec being restated. *Confirm from your session: was it loaded automatically?* |
| Modes used (inline / chat / agent / plan) | | | | Agent (autonomous) in the VS Code extension. *Add plan mode if you used it.* |
| MCP / integrations used | | | | None needed for the code. It ran pytest / ruff / mypy through the terminal. |
| Output quality vs the others (1–5 + note) | | | | *Score after the others are done.* Small composable functions (`is_retryable`, `compute_backoff_delay`, `retry_with_backoff`), an injectable `sleep` for testing, docstrings that explain why, and 8 new test functions (4 required + timeout, configurable attempts, jitter bounds, invalid config). |
| Friction / surprises | | | | Left the 2 ruff errors already in the starter test. Treats 500 as non-retryable, which matches the spec literally but is debatable. *Add anything from your session.* |
| "Would I reach for this tool when ___" | | | | |
| Time to first working output | | | | *From your session* |
| Context window / repo-awareness | | | | Edited only the two in-scope files and matched the existing import style. |
| Explainability of changes (why, not just what) | | | | High in the code: each docstring explains the reason (thundering herd, why 4xx isn't retried). *Did it give a reviewer handoff summary?* |
| Handling of ambiguity (clarifying question vs. guess) | | | | *From your session: did it ask, or decide on its own (e.g., excluding 500)?* |
| Learning curve / setup friction | | | | Separate CLI / extension install plus sign-in. |

## Task Definition of Done (checked on `claude-code/`)

- [x] `retry_with_backoff` exists, is applied to `fetch_json`, and can be unit-tested on its own
- [x] All 4 required test cases pass (plus 4 extra)
- [x] Existing tests still pass
- [x] Retries and failures are logged (WARNING on each retry, ERROR on give-up / fail-fast)
- [x] Follows AGENTS.md conventions (type hints, docstrings that explain why, stdlib only, two-file scope)

## Reflection: onboarding a 5th tool

*(One paragraph, written after all four runs. Some prompts: Which parts of
AGENTS.md did every tool follow, and which needed a nudge? What would you check
first in a new tool: whether it auto-loads AGENTS.md, whether it can run
tests/lint itself, and how it handles a guardrail like "no new dependencies"?
How long did it take you to get productive in each tool, and why?)*
