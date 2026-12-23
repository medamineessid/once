# Record the README demo GIF

Status: current
Last verified: 2026-12-23 · base `pilot/integration` `92f016c`
Owner: owner

The README demo GIF is **not recorded yet**. `assets/readme/demo-placeholder.svg` marks
where it goes. A person must record the real run on a real Windows desktop; no automation
was driven to make a demo recording. **Evidence level for the demo: not verified until a
person records it and checks the result.**

## What the demo shows

One short loop, 10-20 seconds, **app window only**:

1. Once **Home** → **Record**.
2. Perform the task once, slowly: open Notepad, type `Hello Once`, wait two seconds.
3. **Stop recording**. The review page lists the recorded steps in plain English.
4. **Approve draft and edit**. The saved automation opens; nothing runs yet.
5. **My automations** → **Run**. Confirm the approval panel (and tick any destructive-step
   confirmation it shows), then press the approve button.
6. The run finishes **Succeeded**. **Activity** shows the run and its per-step results.

Keep the result honest. If a step is refused or fails on the screen, do not edit the GIF to
hide it. A stopped run that names the failed step is a valid story, but update the caption
and the sentence under the GIF to match what was recorded.

## Known snag on base `92f016c`

On `pilot/integration` `92f016c`, a recorded `Close Notepad` step is classified
`DESTRUCTIVE` and the deterministic replay path refuses it without a confirmation. For
the cleanest first GIF, stop recording after typing (leave Notepad open, then close it by
hand after the run), or record on a build that includes the destructive-step confirmation
change once it is merged. Do not hide this snag in the GIF caption.

## Steps

### 1. Prepare

- Use a Windows 10/11 machine at 100% display scale, with Once at its default 1280×820
  window size.
- Close extra Notepad windows and any app with personal notifications visible.
- Use a fresh Once data folder for the demo so no personal automations or history show:
  `.\.venv\Scripts\python.exe app.py --data-dir tmp\demo-data` (replace `tmp\demo-data`
  with any empty folder outside `%LOCALAPPDATA%\Once`).
- Close every app you do not need. Capture the Once window only, never the full desktop.

### 2. Choose one recorder

Pick one tool and use it for the whole GIF. Each option captures a window or a region on
your own machine; nothing is uploaded by Once.

- **Xbox Game Bar** (built into Windows): press `Win+G`, record the Once window, stop from
  the Game Bar. Simple, no install.
- **ScreenToGif** (free, portable): capture the Once window region, trim frames, and export
  a palette-optimised GIF in one app.
- **ShareX** (free): capture a window region to GIF, then trim the result.

State the tool and version in the pull request or record that adds the GIF.

### 3. Record

1. Start Once with `.\.venv\Scripts\python.exe app.py --data-dir tmp\demo-data` (or use a
   normal profile with no personal data).
2. Start the recorder on the Once window.
3. Perform the six beats in **What the demo shows** above, slowly enough to read each
   screen.
4. Stop the recorder and trim dead frames at the start and end.

### 4. Export and check

- Save as `assets/readme/demo.gif`.
- Target 1280 px wide (or 960 px if the file is too large), 10-12 fps, 10-20 seconds.
- Keep it as small as possible. The project rule for app-window captures is **under
  300 KB each**. If the GIF cannot stay under 300 KB, ask the owner before committing it;
  reduce length, width or frame rate first.
- Watch the GIF once from start to finish. Check that:
  - only the Once window (and the Notepad window it drives) is visible;
  - no personal paths, account names, notifications or files appear;
  - the steps and the final status match what the app showed;
  - the text is readable at README width.
- If you include a real failure or refusal, say so in the sentence under the GIF.

### 5. Put the GIF in the README

1. In `README.md`, replace the demo placeholder image:
   - change `src="assets/readme/demo-placeholder.svg"` to `src="assets/readme/demo.gif"`;
   - change the `alt` text to describe what the GIF shows;
   - replace the sentence "The demo GIF is not recorded yet..." with one or two plain
     sentences naming the task, the date and the evidence level (for example, "Recorded on
     a real Windows 11 desktop on 2026-12-23; this is a demo, not gate evidence.").
2. Remove the old placeholder file only if nothing else links to it, and update every
   reference found by `grep -rn "demo-placeholder" .`.
3. Render the README in light and dark mode and look at the GIF area in both. Confirm the
   image loads and no text is clipped.
4. Run the docs checks:
   `.\.venv\Scripts\python.exe -m pytest -q tests/test_docs_index.py tests/test_docs_truth.py tests/test_governance_docs.py tests/test_team_plan_docs.py`
5. Show the diff and the rendered screenshots in the pull request.

## What this demo is not

- It is not G2, G3, G4 or G5 evidence.
- It is not proof of smart replay in an external application.
- A GIF made from a scripted or fake run is not a demo. Do not commit one.
