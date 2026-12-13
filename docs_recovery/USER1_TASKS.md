# User 1 tasks — product, acceptance, safety verification, docs, demand

> **Superseded for the gate sprint (2026-12-14 → 2026-12-23).** Follow
> `docs_recovery/GATE_PLAN_10_DAYS.md`. This file is the historical two-week plan;
> its role and ownership sections still apply.

Status: proposed, 2026-11-29. You are the owner. This file is your exact checklist for the two-week
pilot. Read `PURPOSE.md`, `PILOT_REQUIREMENTS.md`, `PILOT_PLAN.md`, and `GUIDELINES.md` first.

**Your load:** 8.5 days of tasks. The remaining 1.5 days are the daily 30-minute owner review,
interruptions, and buffer. You do **not** implement the engine, recorder, or UI. The one exception is
`app.py --data-dir` if it is missing (see D5); User 2 reviews it.

**Your branch:** `pilot/u1-acceptance`. **Daily target:** `pilot/integration`.

**Dependency rule:** you cannot accept a feature before its gate. The schedule below puts your
acceptance runs after the implementation gates, not before them.

---

## D1 — U1-1 (0.5 day): kickoff and freeze

**Goal:** everyone leaves the kickoff with the same one-sentence promise and the same shapes.

**Do:**

- [ ] Read `PURPOSE.md` aloud. If you cannot say it in one breath, rewrite it before the pilot.
- [ ] Confirm the P0 list in `PILOT_REQUIREMENTS.md` §3. Remove nothing without writing why.
- [ ] Confirm the interface contract in `PILOT_PLAN.md` §5 with User 2 and User 3.
- [ ] Confirm the roles and the 8.5 / 10 / 10 split.
- [ ] Create `pilot/integration` and `pilot/u1-acceptance`.
- [ ] Create `docs_recovery/DAILY_LOG.md` with the D1 entry.
- [ ] Create `docs_recovery/EVIDENCE.md` with one empty row per P0.
- [ ] Create `docs_recovery/DECISIONS_PILOT.md` with the D-S1–D-S8 decisions from `SAFETY_NOTE.md`.
- [ ] Create `docs_recovery/evidence/` for logs and app-window screenshots.
- [ ] Write the falsification rules from `PILOT_PLAN.md` §10 in your own words in the log. This is
      the most important half hour of the pilot.

**Acceptance (G0):**

- [ ] The purpose is one sentence.
- [ ] The P0 list is frozen.
- [ ] The contract is agreed and written.
- [ ] Each person can name their D1 task and its acceptance test.
- [ ] The falsification rules are written down.

**Do not:** start a feature discussion. The contract is the meeting.

## D1 — U1-2 (0.5 day): safety probe scripts

**Goal:** write the two probes you will run on D2, so G1 is an observation, not a scramble.

**Files:** new `scripts/probe_policy_bypass.py`, new `scripts/probe_consent.py`, or adapt
`docs_recovery/probe_run_path.py`.

**Do:**

- [ ] `probe_policy_bypass.py`:
  - build a `TYPE_TEXT` workflow;
  - call `WorkflowService.run_workflow`;
  - expect a refusal, not a run;
  - build a read-only `REPORT` workflow and expect it to run;
  - print `REFUSED` or `BYPASS STILL OPEN` and exit 0/1.
- [ ] `probe_consent.py`:
  - build a recording with a fake poster that raises if called;
  - call `analyze_recording` with `allow_cloud=False`;
  - expect the local draft and zero poster calls;
  - call with `allow_cloud=True` and a fake key/poster;
  - expect one call;
  - print `0 network calls` / `1 network call` and exit 0/1.
  - if `allow_cloud` is not accepted yet, print `CONSENT GATE MISSING` and exit 1; do not treat a
    `TypeError` as a pass.
- [ ] Run both against the current code and save the failing baseline to
      `docs_recovery/evidence/safety-probe-baseline.log`. Do not claim G1 from this run.
- [ ] Run them again on D2 after User 2's D1/D2 PRs merge.

**Acceptance:** both scripts exist, run, and print a clear verdict; the baseline output is saved.
G1 is accepted on D2, not here.

## D2 — U1-3 (0.5 day): independent safety review

**Goal:** you do not take the implementer's word for the gate.

**Do:**

- [ ] Read `controller/service.py` `run_workflow` and `ui/workers.py` after the fix.
- [ ] Run:
      `./.venv/Scripts/python.exe -m pytest -q tests/test_run_path_policy.py tests/test_consent.py tests/test_workers.py tests/test_safety_class.py`
      (the safety-class test lands on D2; if it is not merged yet, run the other three and return
      to it on D3 morning)
- [ ] Run `probe_policy_bypass.py` and `probe_consent.py`; both must exit 0.
- [ ] Try to break it:
  - a workflow with `CLICK_UI_ELEMENT` on the fallback path;
  - a workflow with `TYPE_TEXT` and a `REPORT`;
  - a cloud request with no key;
  - a cloud request with an unknown provider;
  - a click on a button labelled "Delete" through the resolver.
- [ ] Write the results in `EVIDENCE.md` under P0-03, P0-08, and P0-09.
- [ ] If a bypass remains, stop feature work. Do not "note it for later."

**Acceptance (G1):**

- [ ] `probe_policy_bypass.py` prints `REFUSED` and exits 0.
- [ ] `probe_consent.py` prints `0 network calls` for no consent and exits 0.
- [ ] You read the diff of both fixes and can explain them in one paragraph.
- [ ] The adversarial cases refuse; the evidence is linked.

## D2 — U1-4 (0.5 day): acceptance harness

**Goal:** the real-desktop runs are repeatable and produce evidence, not anecdotes.

**Files:** new `scripts/accept_notepad.py`, `scripts/accept_f1.py`, `scripts/accept_repair.py`,
`scripts/accept_second_app.py`.

**Do:**

- [ ] Each script:
  - creates a scratch folder under `tmp/` or `%TEMP%`;
  - uses `WorkflowService.for_app_data(tmp_path)`;
  - builds or loads a workflow, runs it, and prints a JSON report with each step's status and
    message;
  - exits 0 on success, 1 on failure;
  - never touches a real document.
- [ ] `accept_f1.py` covers: left click, double-click, right-click, scroll, expanded keys, focus,
      type, close.
- [ ] `accept_repair.py` covers: record a click on a scratch file, rename it, replay, stop, pick,
      retry.
- [ ] `accept_second_app.py` covers: Calculator 7 + 8 = 15, close.
- [ ] Run each once offscreen or with a fake adapter to prove the script logic, then schedule the
      real runs.

**Acceptance:** each script runs and prints a report; a failure is a clear message, not a traceback.

## D3 — U1-5 (0.5 day): Notepad F0 baseline

**Goal:** prove the existing path still works before the new actions land.

**Do:**

- [ ] Open Notepad from the app, not from the Start menu.
- [ ] Record: type a sentence, Ctrl+S to a scratch file, close.
- [ ] Review the steps. Every step must have a plain sentence.
- [ ] Approve and run. Watch it. Do not touch the mouse or keyboard during the run.
- [ ] Run it a second time from history.
- [ ] Capture the run JSON, the Activity page screenshot, and the log tail.
- [ ] This is the F0 control. If it fails, stop and report; the pilot's base is broken.

**Acceptance:** both runs `SUCCEEDED`; the steps match what you did; the evidence is in
`docs_recovery/evidence/notepad-f0-*`.

## D4 — U1-6 (0.5 day): F1 acceptance preparation

**Goal:** be ready to run the F1 acceptance the moment G2 passes.

**Do:**

- [ ] Read the review page with a sample workflow containing the new step kinds. Check the plain
      sentences and the "position only" marker.
- [ ] Prepare the Notepad F1 script: type, Ctrl+A, Ctrl+C, Ctrl+V, Ctrl+End, Ctrl+S, close; add a
      scroll and a double-click if the build has them.
- [ ] Prepare a long scratch text for the scroll step.
- [ ] Prepare a scratch folder for the double-click and right-click steps.
- [ ] Confirm the evidence paths: `docs_recovery/evidence/notepad-f1-*`.
- [ ] Do not run the acceptance until G2 is called. A failure before the gate is noise.

**Acceptance:** the script and the scratch inputs are ready; the review page has no internal IDs.

## D5 — U1-7 (1 day): early build check and docs

**Goal:** catch packaging problems before the last day, and keep the docs honest as you go.

**Do:**

- [ ] Check `--data-dir`:
      `./.venv/Scripts/python.exe app.py --smoke-test --data-dir tmp/once-data`
- [ ] If `--data-dir` does not exist, add it to `app.py` (your one code exception), with a test in
      `tests/test_app_entry.py::test_data_dir_flag_isolates_the_database`. Ask User 2 to review.
- [ ] Confirm `tmp/once-data/once.db` is created and the real
      `%LOCALAPPDATA%\Once\once.db` mtime is unchanged.
- [ ] Build early: `./.venv/Scripts/pyinstaller.exe once.spec --noconfirm`.
- [ ] Run: `dist/Once/Once.exe --smoke-test --data-dir tmp/once-built-data`; expect exit 0.
- [ ] Fix hidden-import failures with User 2; do not add a new dependency.
- [ ] Update `docs_recovery/EVIDENCE.md` with the safety and F0 results so far.
- [ ] Write `docs_recovery/KNOWN_LIMITS.md` with the boundaries you have already seen.

**Acceptance:** the build exits 0 and the data folder is isolated. If it fails, the failure is
written with the exact missing module, and User 2 has it before D7.

## D6 — U1-8 (0.5 day): repair acceptance preparation

**Goal:** be ready to run the pilot's thesis the moment G3 passes.

**Do:**

- [ ] Read the repair panel with a sample failed run. Check the reason, the alternatives, the pick
      button, and the retry confirmation.
- [ ] Prepare a scratch folder with `report.txt`.
- [ ] Prepare the rename step and the exact evidence paths.
- [ ] Confirm the pick hotkey is `Ctrl+Alt+P` and that it does not click.
- [ ] Do not run the acceptance until G3 is called.

**Acceptance:** the scratch file and the script are ready; the panel has no internal IDs.

**D6 afternoon is buffer.** If User 2 and User 3 call G2 early, start U1-9 the same day. If not, use
the half day to re-read the F1 diff, pre-fill `EVIDENCE.md`, and write `docs_recovery/DEMO.md` with
the exact steps and the expected result at each step.

## D7 — U1-9 (1 day): Notepad F1 acceptance (L3, after G2)

**Goal:** a real task, recorded by you, replays through the real app with the F1 actions.

**Do:**

- [ ] Wait for User 2 and User 3 to call G2 (F1 actions merged and unit-tested).
- [ ] Record the F1 script from D4 through the GUI.
- [ ] Review every step. Approve.
- [ ] Run it. Watch it. Do not touch the mouse or keyboard.
- [ ] Run it a second time from history.
- [ ] Check: no wrong click, no missing step, no internal ID in the UI, the run report matches what
      happened.
- [ ] Capture:
  - the run JSON;
  - the Activity page screenshot;
  - the review page screenshot at 100% and 150%;
  - the log tail.
- [ ] Write the result in `EVIDENCE.md` under P0-01, P0-02, P0-04, P0-05.

**Acceptance (L3, confirms G2):**

- [ ] Both runs `SUCCEEDED`.
- [ ] Each F1 action in the script has a step and a real result.
- [ ] A moved control is found by identity or stops honestly (Calculator check is D10).
- [ ] The evidence is linked.

**If it fails:** write the exact step, the message, and the screen state. Do not retry blindly. Give
it to User 2 or User 3 with the run ID. A failed G2 delays D8–D10, not the safety work.

## D8 — U1-10 (0.5 day): G3 evidence pre-check

**Goal:** review the scripted repair run before your independent acceptance, so D9 tests the product,
not a missing link.

**Do:**

- [ ] Read the scripted repair run report from User 2 and User 3. Confirm the failed run, the repair,
      and the retry are linked.
- [ ] Open the repair panel with that run. Check the reason, the alternatives, the pick button, and
      the retry confirmation; there must be no internal IDs.
- [ ] Confirm the pick hotkey is `Ctrl+Alt+P` and that it does not click.
- [ ] Prepare the scratch folder and `report.txt` for D9; do not rename it yet.
- [ ] Record a single left click on `report.txt` in File Explorer and run it once to prove the
      baseline. A single click selects; it must not open the file.
- [ ] If a link or a message is missing, give it back to the owner now. Do not run the acceptance on
      incomplete evidence.

**Acceptance:** the scripted evidence is complete and readable; the D9 scratch inputs are ready.

## D8 — U1-11 (0.5 day): demand interviews, part 1

**Goal:** start the demand evidence while the engine integration finishes.

**Do:**

- [ ] Schedule all five interviews by D6. People with repetitive desktop work, not friends who will
      be nice.
- [ ] Hold the first three, 20 minutes each.
- [ ] Ask:
  1. What is the last repetitive thing you did on your computer?
  2. Walk me through it, step by step.
  3. How long did it take? How often do you do it?
  4. What breaks when the screen changes?
  5. If you could show it to an app once and have it repeat, what would you record?
  6. What would make you not trust it?
- [ ] Do not pitch. Do not explain the product until the end. Write verbatim notes in
      `docs_recovery/DEMAND.md`.
- [ ] Do not draw the conclusion yet. Two interviews are still missing.

**Acceptance:** three conversations held; verbatim notes written; no invented quotes.

## D9 — U1-12 (0.5 day): moved-control repair acceptance (L3, after G3)

**Goal:** the pilot's thesis, proven by you, on a real desktop.

**Dependency:** G3 is called at the end of D8. Run this on D9 morning, not before.

**Do:**

- [ ] Open the baseline workflow from D8. Rename `report.txt` to `report-2026.txt` outside Once.
- [ ] Run again. Once must stop and say it cannot find the file. It must not click the wrong file.
- [ ] Hover over `report-2026.txt`, press `Ctrl+Alt+P`. The pick must not select or open the file.
- [ ] Confirm the new target and click "Retry from this step."
- [ ] Check the history: failed run → repair → retry, linked.
- [ ] Capture the three run reports and the repair panel screenshot.
- [ ] Write the result in `EVIDENCE.md` under P0-06, P0-07, P0-10.

**Acceptance (L3, confirms G3):**

- [ ] The failed run stops with a plain reason.
- [ ] The pick returns the renamed file.
- [ ] The retry starts at the failed step; earlier steps show "Not repeated."
- [ ] The history links all three.
- [ ] No file was opened or modified by the test.

**If it fails:** invoke the falsification rule. Write what failed and stop feature work. Do not ask
for a workaround that guesses.

## D9 — U1-13 (0.5 day): demand interviews, part 2 and decision

**Goal:** finish the demand evidence and decide whether widening is justified.

**Do:**

- [ ] Hold the last two interviews, same questions, same no-pitch rule.
- [ ] Finish `docs_recovery/DEMAND.md`: who, what task, frequency, current workaround, trust concern,
      and whether they would try it. Anonymize names.
- [ ] Decide: at least three recognise the pain and can name a task → continue. Otherwise, do not
      widen; write why.
- [ ] No invented quotes, numbers, or frequencies.

**Acceptance:** five real conversations, anonymized notes, a written demand decision.

## D10 — U1-14 (0.5 day): second app acceptance (L3, after G4)

**Goal:** the mechanism generalises without app-specific code.

**Dependency:** G4 is called at the end of D9. Run this on D10 morning, not before.

**Do:**

- [ ] Calculator: open, click 7, +, 8, =, read 15, close. Use the GUI, not a script.
- [ ] Record it, review it, approve it, run it twice.
- [ ] Moved-control check: record a click on `7` in Standard mode; switch to Scientific mode; replay.
      The button moves. Once must find it by identity or stop honestly.
- [ ] Search the diff for app-name branches (`calculator`, `notepad`, `explorer`) in the engine and
      resolver. There must be none. App names are allowed only in test fixtures and docs.
- [ ] If Calculator fails on a control, document the exact control and use Character Map as the
      fallback. Do not add app-specific code.

**Acceptance (L3, confirms G4):**

- [ ] The Calculator task passes twice.
- [ ] The moved button is found or the run stops with a plain reason.
- [ ] No app-specific branch exists in production code.
- [ ] The evidence is linked under P0-04/P0-05.

## D10 — U1-15 (0.5 day): demo, final build, go/no-go

**Goal:** end with a decision, not a feeling.

**Do:**

- [ ] Final build: `dist/Once/Once.exe --smoke-test --data-dir tmp/once-final-data`; screenshot and
      view it.
- [ ] Run `docs_recovery/DEMO.md` twice, timed. The demo: record a task, run it, break it, repair it,
      retry, show history.
- [ ] Demo to three people. Collect: what they understood, what they doubted, what they would
      record.
- [ ] Score the gates G0–G5 in `docs_recovery/PILOT_REVIEW.md`.
- [ ] Confirm the tracked docs match `EVIDENCE.md`; fix or mark historical any claim that does not.
- [ ] Decide: continue, narrow, or stop. Write the reason and the next three actions.
- [ ] Retrospective, 30 minutes: what worked, what was overestimated, what to change next.
- [ ] Archive the evidence; do not delete the failed runs.

**Acceptance (G5):**

- [ ] The demo runs in under ten minutes without a developer.
- [ ] The final build launches with isolated data.
- [ ] The decision is written and dated.
- [ ] The next step is clear.

---

## Documentation duty (ongoing, inside the 30-minute review)

- When a merged PR makes `docs/STATE.md`, `docs/PLAN.md`, `docs/known_limits.md`,
  `docs/decisions.md`, or `docs/ai_engineering_log.md` false, fix it in that PR or open a docs task
  the same day.
- Every claim in tracked `docs/` names its proof level, or it is marked historical.
- At D10, the tracked docs must match `EVIDENCE.md`. A claim without evidence is deleted or marked
  historical, not softened.

## Your daily 30-minute owner review

At 17:00, for each open PR:

- [ ] Run the named acceptance test yourself. Do not read the author's output only.
- [ ] Look at the screenshot at 100% and 150%. Check clipping, contrast, and enum names.
- [ ] Ask: does it fail closed? Is the refusal path tested?
- [ ] Ask: does it touch a policy, approval, or consent path? Is there a probe?
- [ ] Ask: does it add an action kind? Are all six pieces present?
- [ ] Merge only if the suite is green and the evidence is at the claimed level.
- [ ] Write one line in `DAILY_LOG.md`: merged, rejected, or blocked, and why.

## What you must not do

- Do not write engine, recorder, or UI code. The one exception is `app.py --data-dir` if User 2 is
  blocked, and even then User 2 reviews it.
- Do not add an app to a supported list. The boundary is UI Automation, not names.
- Do not claim full fidelity. The pilot is F1.
- Do not skip the real-desktop run because the unit tests are green.
- Do not let a red suite merge "just this once."
- Do not tick a P0 because the code exists. Tick it when the evidence is linked.
- Do not interview only people who will say yes.
- Do not widen the scope to drag, clipboard, menus, or a third app before G3.

## Your definition of done

- [ ] G0–G5 are scored in `PILOT_REVIEW.md`.
- [ ] P0-01 to P0-13 have evidence at the stated level.
- [ ] One task you recorded yourself replays.
- [ ] One breakage is repaired and retried.
- [ ] The second app passes or the boundary is written.
- [ ] The build launches with an isolated data folder.
- [ ] The docs no longer claim more than the evidence.
- [ ] Five interviews and three demos are written up.
- [ ] The go/no-go is dated and signed.
