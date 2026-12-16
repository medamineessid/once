# Demo run evidence — <date>

Status: template — never filled in
Last verified: not run
Owner: the person who runs the demo

Copy the real output and the real run ids. Do not fill this in from memory, and
do not upgrade an evidence level you did not earn. One sentence per step is
enough; verbatim failure text is more useful than a summary.

## Run context

| Field | Value |
| --- | --- |
| Date | |
| Machine | `<machine>` |
| Windows build | |
| Display scaling | 100% / 150% |
| Head under test | `git log -1 --oneline` |
| App command | `.venv\Scripts\python.exe app.py` |
| Smart replay setting | off / on |
| Operator | initials only |

## Track A — headless scenario lab

Command:

```powershell
.venv\Scripts\python.exe -m pytest -q tests/test_scenarios_lab.py
```

Paste the last lines, including `passed` and the final summary:

```text

```

- [ ] I read every `PASS` / `FAIL` line and can explain it.
- [ ] The summary says `WRONG actions: 0`.
- [ ] PR #120's `qt-chrome-tabs-push-plus` and `web-result-below-ads` were
      present / **not verified** because the PR had not landed.

If the two new cases were not present, say so here. Do not describe them as
tested on this run.

## Track B — app demo

| Beat | What I did | What I saw (verbatim if it failed) | Run id | Pass? |
| --- | --- | --- | --- | --- |
| Record | Home → Start with a recording → Start recording; typed `Hello Once`; closed Notepad without saving; Stop recording | | n/a | |
| Review | Counted replayable and observation-only steps; approved the application once | | n/a | |
| Approve | Approve draft and edit | | n/a | |
| Run in place | My automations → Run → Approve for this run | | | |
| Change screen | Moved/resized Notepad or opened a second window | | n/a | |
| Replay after change | Ran the saved automation again | | | |
| Wrong click | Checked that nothing outside the recorded target was touched | | | |
| Stop / kill switch | Started a run, pressed Stop or Ctrl+Alt+Q | | | |
| Persistence | Restarted Once and checked Activity | | n/a | |

Paste the first line of any failure message verbatim:

```text

```

Safety checks:

- [ ] No Notepad window was left open by Once.
- [ ] No file was written by a run that only typed.
- [ ] No click landed on a window that was not the recorded target.
- [ ] I did not touch the mouse or keyboard while a run was live.

## Evidence level

Choose one, and only one:

- [ ] **tests only** — Track A ran; no app run.
- [ ] **tests + own real screen** — Track A ran and I looked at app-window
      captures from the real `app.py` path.
- [ ] **real desktop** — every Track B beat ran on my own Windows desktop and
      the failure text (if any) is pasted above.
- [ ] **not verified** — I did not run it. This is the default.

Do not tick `real desktop` because the script exists. The author of a change
cannot be its independent reviewer, and a gate is called only from reviewed
real-desktop evidence.

## Captures

| Path | One sentence: what it shows and what I checked |
| --- | --- |
| `shots/demo/` | |

App-window captures only, each under 300 KB. Never a full-desktop image.

## What remains unproven

Write the claims this run did **not** cover, for example:

- G2 external-application tour.
- G3 repair loop.
- A5 Chrome/DevTools path.
- A pick-one dialog in the app path (B6 is sample-fed; PR #119).
- The 150% display-scaling pass.

## Sign-off

- Ran by:
- Date:
- Reviewed by (independent reviewer):
- Gate called: none / name

`none` is the normal answer unless a reviewed run explicitly calls a gate.
