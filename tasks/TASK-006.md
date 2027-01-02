# TASK-006 — Personal-data neutralisation in tracked docs and probes

Lane: `docs` · Difficulty: `normal` · Owner review required: `yes` · Label: `lane/docs`

## Goal

Neutralise identifying material that is already tracked — the real mailbox in a
historical diff and machine paths such as `C:\Users\<user>\...` — so it is not
copied into new documentation or commits.

## Files allowed

- `README.md`
- `REUSE.md`, `THIRD-PARTY-NOTICES.md`
- `docs/archive/`
- `docs/decisions.md`, `docs/desktop_automation.md`
- `docs_recovery/`
- `scripts/mvp_*probe*.py` (path setup and data-dir defaults only)

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `ui/`, `integrations/`
- `docs/ai_engineering_log.md` (append-only; a leak there needs an owner decision)
- `.github/`, `scripts/verify.ps1`

## Acceptance commands (run yourself)

```
python -m pytest -q tests/test_governance_docs.py
grep -rnE 'musteducation\.tn|DELL' README.md REUSE.md THIRD-PARTY-NOTICES.md \
  docs/ scripts/mvp_*probe*.py --exclude=ai_engineering_log.md   # expect no output
ruff check .
ruff format --check .
```

Paste the real lines in the pull request.

## Work

- Replace the owner's `C:\Users\<user>\...` / `C:/Users/<user>/...` /
  `/c/Users/<user>/...` machine paths with neutral placeholders (`<once-repo>`,
  `<local-app-data>`, `<temp>`, `<once-lane-b>`, `<once-desktop-checkout>`).
- In `docs/archive/8266c03.diff`, replace the `Author:` line with a neutral
  placeholder so a later `git apply` or `diff` cannot leak the real mailbox.
- In the `scripts/mvp_*probe*.py` files, stop hard-coding the owner's clone and
  data directory: derive the repo root from `__file__` and the data directory
  from `LOCALAPPDATA`.
- Do not touch `docs/ai_engineering_log.md`. It still has older entries with
  machine paths; the append-only rule forbids editing them, so they are recorded
  as a known gap instead.

## Out of scope

Anything outside documentation and the named probe scripts, and any governance
file not listed above.
