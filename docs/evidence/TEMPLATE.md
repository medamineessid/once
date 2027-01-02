# Evidence run — <YYYY-MM-DD> — <short title>

Status: current
Last verified: 2026-12-15 · `6f71c22` (`pilot/integration`) — blank template; no run recorded
Owner: lane C (proof and delivery)

This is the blank form a person fills in during a real-desktop run. It is not a
result. Copy it before starting, and fill the copy:

```text
docs/evidence/run-YYYY-MM-DD-<slug>.md
```

Link the completed copy from `docs_recovery/EVIDENCE.md`. Do not record a run in
this file.

## Rules that keep the claim honest

- `real desktop` needs every step in section 3 run and observed by the person
  signing section 7, on that person's own Windows desktop.
- A test written by the author of the fix, a fake harness (`acceptance_claim:
  false`), or a screenshot of a Qt test window is not a real-desktop result.
- For G2 and G3 the author of the fix cannot be the independent reviewer.
- If a step was not run, write `not verified` and why. The claimed level stays
  at the lower rung; blank cells are not allowed.
- Quote failure and success messages verbatim instead of paraphrasing them.
- Redact account names, emails, keys, personal paths and other people's windows
  before committing captures. Full-desktop captures stay local.

## 1. Run identity

| Field | Value |
| --- | --- |
| Date (local) | `<YYYY-MM-DD>` |
| Person | `<name or handle>` |
| Machine | `<generic label, e.g. "Windows 11 x64, own PC">` |
| Windows build (`winver`) | `<build>` |
| Display scaling | `<100% / 150%>` |
| App under test | `<repo>\python.exe app.py` or the packaged build |
| Commit under test | `<git log -1 --oneline>` |
| Run sheet | `<docs/RUN_SHEET_G2.md / docs/RUN_SHEET_G3.md / docs/REAL_DESKTOP_CHECKLIST.md>` |
| Run id(s) from Activity | `<run id>` |
| Evidence level claimed | `<not verified / tests only / tests + own real screen / real desktop>` |

## 2. Preconditions

- [ ] Clean checkout at the commit above (`git status --short` is empty)
- [ ] `requirements.txt` and `requirements-dev.txt` installed in the venv
- [ ] Display scaling set before the app starts
- [ ] Unrelated applications closed; no one else's work is open
- [ ] Kill switch known: `Ctrl+Alt+Q` stops a live run
- [ ] Nothing typed or clicked by hand while a run is live

## 3. Steps

Copy one row per numbered step from the run sheet. Use `passed`, `failed` or
`not verified` in the last column — no blank cells.

| # | Step (from the run sheet) | Expected | Observed | Run? |
| --- | --- | --- | --- | --- |
| 1 | `<step>` | `<expected>` | `<what happened>` | `<passed / failed / not verified>` |

## 4. Commands and their real output

Paste the exact commands and their summary lines. A command you did not run
stays `not verified`.

```text
<command>
<summary line>
```

## 5. Captures

| Path under `docs/evidence/` | What it shows | Viewed at | Redaction checked |
| --- | --- | --- | --- |
| `<file.png>` | `<one sentence>` | `<100% / 150% / 728 px>` | `<yes / no>` |

## 6. What could not be checked

List every `not verified` item and why. Write `nothing` only if every step ran.

## 7. Attestation

- I ran the steps marked passed and wrote down what I saw: `<name>`
- Date: `<YYYY-MM-DD>`
- I did not write the fix under test (G2/G3 independent review): `<yes / no>`
- Independent reviewer, if different: `<name>`

A run is `real desktop` evidence only when section 3 has no `failed` or
`not verified` rows, section 6 says `nothing`, and section 7 is signed. Anything
less stays at a lower evidence level.
