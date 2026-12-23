# Contributing to Once

Status: current
Last verified: 2026-12-23 · base `pilot/integration` `92f016c`
Owner: owner

Once records a Windows desktop task once, shows every step in plain English, requires
approval, and replays only allowlisted steps with a clear target. Small, tested changes are
welcome.

## Before you open a pull request

1. Open an issue with the bug report or feature request template. The owner writes a task
   brief in `tasks/` for each accepted change; wait for the brief or the owner's go-ahead
   before a large change.
2. Read [`AGENTS.md`](AGENTS.md) and [`docs/COLLABORATOR.md`](docs/COLLABORATOR.md). They
   list the boundaries, the architecture layers and the hard rules.
3. Keep the change small and in scope. `scripts/check_pr_guards.py` rejects a pull request
   that deletes or weakens a test, adds an unexplained skip, changes dependencies without
   the `dependency-approved` label, or touches files outside its brief.

## Setup and checks

Requires Windows 10 or 11 (x64) and Python 3.14.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe app.py --smoke-test
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest -q
```

- Tests run offscreen and use fake providers. They never move the mouse, type into a real
  window, or touch `%LOCALAPPDATA%\Once`.
- The real-desktop test is opt-in with `ONCE_REAL_DESKTOP=1`. Do not make a test depend on
  a real desktop.
- Do not weaken, delete or skip a test to get a green run. Fix the cause. If a skip is truly
  needed, add the reason on the same line in the code and explain it in the pull request.
- Do not add a new dependency without a reason in the pull request.

## Hard rules

- Never add arbitrary or generated code execution, shell steps, or coordinate-only
  clicking.
- Every mutating run goes through the approval gate. Do not add a second execution path
  that skips approval, the kill switch, cleanup or history.
- Treat recorded events, workflow JSON, descriptors and AI drafts as untrusted data.
  Validate them, and refuse unknown keys, unknown kinds and corrupt records with a plain
  message.
- No secrets in code, logs, fixtures or commits. Credentials belong in Windows Credential
  Manager.
- Once is local-first: no silent network access, no telemetry, no auto-update, no cloud
  account.
- Never commit `.venv`, `__pycache__`, `*.db`, build output or real user data.
- Do not force-push, do not merge with admin rights, and do not merge your own pull
  request. The owner reviews and merges.
- `docs/ai_engineering_log.md` is append-only. Never edit earlier entries.
- Pull-request screenshots are app-window captures only, under 300 KB each, and must come
  from the real `app.py` window path.

## Pull request process

1. Branch from an up-to-date base and make one logical change.
2. Fill in [`.github/pull_request_template.md`](.github/pull_request_template.md): what
   changed and why, `git diff --stat`, the real `pytest` and `ruff` output tails,
   screenshots for UI changes, and what you did not verify. Keep the `Task: tasks/TASK-0NN.md`
   line from your brief so `pr-guards` can check the scope.
3. Wait for the `CI` check (Windows, Python 3.14: ruff, pytest, `scripts/verify.ps1`, QA
   profiles) and `pr-guards` to pass.
4. The owner reviews and merges.

## Reporting a bug or asking for a feature

Use the issue templates. Say what you did, what you expected, and what happened, including
the exact plain-language failure message if there is one. Attach app-window screenshots
only. Remove passwords, personal files and full-desktop captures. Do not paste secrets or
whole log files.

## License

No license file exists yet. Until the owner adds one, treat the repository as all rights
reserved and ask before reusing the code.
