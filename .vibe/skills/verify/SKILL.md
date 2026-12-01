---
name: verify
description: Check changed code in Pizza Rush before a commit - read the diff, run it on a case with a known answer, report what was checked.
---

# Verify a change

1. Read the diff: `git diff` (and `git diff --staged`). Name every changed function.
2. Run all tests: `uv run pytest`. All must pass.
3. Pick one changed function and run it on a case with an answer calculated by hand
   (example: bike, 4 blocks, 1 minute per block = 4 minutes).
4. Run `ruff check --select RUF,E,F,W,B,UP,I .` - no findings allowed.
5. If the screen changed: start `uv run main.py` and look at the start, game and results screen.
6. Report: which files changed, which tests ran, the hand-checked case, anything not checked.
