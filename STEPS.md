# Steps: Run the capstone in Copilot, Cursor and OpenCode

Do the same thing in each tool so the comparison is fair: same prompt, same
checks, same screenshots.

**Repo layout:** this is one git repo. `main` holds the starter code plus these
notes, the results file and the screenshots. Each tool has its own branch, which
starts from the untouched starter code. Each branch is already checked out in
its own folder (a git worktree), so you never switch branches: just `cd` into the
tool's folder. Those folders don't contain STEPS.md or the results file, so no
tool sees another tool's results.

| Tool | Folder | Branch | Screenshot folder |
| --- | --- | --- | --- |
| 🟧 Claude Code | `claude-code/` | `claude-code-run` ✅ done | `screenshots/claude-code/` |
| 🟦 Copilot | `copilot/` | `copilot-run` (ready) | `screenshots/copilot/` |
| 🟪 Cursor | `cursor/` | `cursor-run` (ready) | `screenshots/cursor/` |
| 🟩 OpenCode | `opencode/` | `opencode-run` (ready) | `screenshots/opencode/` |

Take screenshots with **Cmd + Shift + 4**, then drag over the area. Name each
file as listed in the steps below (for example `01-setup.png`) and put it in the
tool's screenshot folder, which is in the top-level `capstone-portability/screenshots/`.

---

## The prompt (use this exact text in every tool)

```
Implement the task described in AGENTS.md: add a retry_with_backoff wrapper
to httpclient.py, apply it to fetch_json, and add tests for first-try success,
retry-then-success, exhaustion, and fail-fast on non-retryable errors.
```

Don't paste AGENTS.md into the prompt. Whether each tool finds it on its own is
one of the things you're comparing.

---

## Steps for each tool

### Step 1: Go to the tool's folder and set up Python

```bash
cd ~/capstone-portability/copilot          # or cursor / opencode
git branch --show-current                  # should print copilot-run (or cursor-run / opencode-run)
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q                        # should show: 2 passed
```

📸 **`01-setup.png`**: the terminal showing the new branch and `2 passed`.

Note the start time ⏱.

### Step 2: Open the tool and give it the prompt

**🟦 Copilot (VS Code)**
1. `code ~/capstone-portability/copilot`
2. Open Copilot Chat (**Ctrl + Cmd + I**) and switch the mode dropdown to **Agent**.
3. Paste the prompt and send it.

**🟪 Cursor**
1. `open -a Cursor ~/capstone-portability/cursor`
2. Open the chat (**Cmd + L**) and choose **Agent** mode.
3. Paste the prompt and send it.

**🟩 OpenCode (terminal)**
1. `cd ~/capstone-portability/opencode && opencode`
2. Press **Tab** to switch to **Plan** mode and paste the prompt. Read its plan.
3. Press **Tab** to switch to **Build** mode and tell it: `Go ahead with the plan.`

📸 **`02-prompt-and-mode.png`**: the prompt and the mode selector, both visible.

### Step 3: Watch it work and take notes

While it runs, write down:
- **Did it mention or use AGENTS.md** on its own? If it didn't, send:
  `Follow the instructions in AGENTS.md.` That counts as a nudge.
- **Questions it asked** you, or decisions it made without asking.
- **Dependencies it proposed** (for example `tenacity`). Decline them; the spec forbids new packages.
- **Did it run the tests / lint itself**, or did you have to?
- **Anything you had to correct.**

If it asks for permission to run commands, allow `pytest`, `ruff` and `mypy`.

📸 **`03-agents-md.png`**: the point where it reads or quotes AGENTS.md, or where you had to nudge it.
📸 **`04-questions.png`**: optional; any clarifying question or correction.

### Step 4: Its summary for a reviewer

The spec asks each tool to end with a plain-language summary for a reviewer. If
it didn't write one, ask: `Summarize what you changed and how it was tested.`

📸 **`05-summary.png`**: its final summary.

Note the end time ⏱.

### Step 5: Check the result yourself

Run these in the tool's folder:

```bash
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/mypy .
git diff --stat main...<tool>-run     # three dots; e.g. main...cursor-run
```

Use the **three-dot** form. With two dots (`main..cursor-run`) git also lists
`main`'s STEPS.md, results file and screenshots as "deleted", which makes the
tool look out of scope. Before taking the screenshot press **Cmd + K** in the
terminal to wipe old output.

What to look for:
- **Tests**: all pass. Count how many new tests it added.
- **Ruff**: the starter code already has 3 errors (I001 in `httpclient.py`, and S110 + BLE001 in the test). Only errors beyond these are new.
- **Mypy**: `Success`.
- **Files changed**: only `httpclient.py` and `test_httpclient.py`. Anything else, such as `requirements.txt`, breaks the scope rule.

📸 **`06-checks.png`**: the output of all five commands.

### Step 6: Commit on the branch and push

```bash
git add httpclient.py test_httpclient.py
git commit -m "Add retry_with_backoff to fetch_json with tests (<tool name>)"
git log --oneline
git push
```

📸 **`07-commit.png`**: the `git log` output showing the commit on the branch.

On GitHub you can now compare the tool's branch with `main`:
`https://github.com/praveenkm3/capstone-portability/compare/main...copilot-run`

### Step 7: Fill in that tool's rubric column

Open `CAPSTONE_RESULTS.md` and fill in that tool's column while the run is
still fresh.

---

## After all three runs

1. Finish the 🟧 Claude Code cells marked *"from your session"*.
2. Give each tool a 1–5 quality score, comparing them against each other.
3. Write the one-paragraph "Onboarding a 5th tool" reflection.
4. Add Claude Code screenshots to `screenshots/claude-code/` if you have them.
   Its check output is already saved in `screenshots/claude-code/verification.txt`.
5. Ask Claude to **build the PDF**. It will combine the rubric, the reflection,
   each tool's check results and all the screenshots into one report.

## Screenshot checklist

| | Copilot | Cursor | OpenCode |
| --- | --- | --- | --- |
| 01-setup | ☐ | ☐ | ☐ |
| 02-prompt-and-mode | ☐ | ☐ | ☐ |
| 03-agents-md | ☐ | ☐ | ☐ |
| 04-questions (optional) | ☐ | ☐ | ☐ |
| 05-summary | ☐ | ☐ | ☐ |
| 06-checks | ☐ | ☐ | ☐ |
| 07-commit | ☐ | ☐ | ☐ |
