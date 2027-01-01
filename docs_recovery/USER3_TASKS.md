# User 3 tasks — recorder, review, repair, history

> **Coding agents — read this first (2026-12-28).** Owner policy: from 2026-12-28, until the
> owner says stop, User 2 and User 3 review each other's work for **everything** they do (not
> only the owner queue), and the daily load is higher to meet the release deadline. Your daily
> minimum: (1) two verdict comments on your owner-queue items (safety first) until the 7 items
> are done; (2) one cross-review verdict on any new User 2 work pushed that day; (3) advance the
> G3 re-run and the issue #143 clean-PC check; (4) the daily line on PR #112 by 18:00. A missed
> daily minimum is a blocker. Never write a verdict for your own user's work. Details:
> `docs_recovery/REVIEW_QUEUE_2026-12-26.md` and `tasks/TASK-043.md`.
>
> **Owner policy (2026-12-28, TASK-044):** the owner stops writing product code and normal docs
> and keeps the gate role. You do not need the owner to start your lane work: order of work,
> branches, your own task briefs, gate runs and verdicts are yours to decide. The owner-only
> list (gate rows, `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`, merges into
> `pilot/integration`, the release, `AGENTS.md`) waits for the owner window: one 60-minute
> window each working day at 17:00 (same clock as the 18:00 daily line). Do not wait for the
> owner unless your item is on the owner-only list. Guardrails: gates first (no new code push
> while a gate run is in flight), the fix author never runs or reviews that gate, one fix round
> per gate. Details: `docs_recovery/REVIEW_QUEUE_2026-12-26.md` and `tasks/TASK-044.md`.
>
> **Owner attention rule (2026-12-29, TASK-045):** the owner keeps all ownership and wants
> only the major items. Routine work — a new task brief, `qa/` and `tests/`, routine docs,
> sync lines in `STATE.md`/`PLAN.md`, an append to the log — needs no owner step: one
> cross-review `APPROVE` from User 2 plus green `CI` and `pr-guards` is enough, and the
> author or the reviewer merges it into `pilot/integration` (never `main`). Major items
> (any PR to `main`; product code; `.github/`, guard and verification scripts; dependencies;
> `AGENTS.md`, run sheets, `EVIDENCE.md`, `GATE_FREEZE.md`, the gate table, gate rows;
> deadline and daily minimum) wait for the owner window. The full lists and the PR #156
> ruling are in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`.
>
> **Document-every-step rule (2026-12-29, TASK-047):** write down every step in
> the same session: what you did, why, the exact command or action, the real
> result, and the next step. This includes failed attempts, reviews, gate runs,
> PRs and merges, and every GitHub issue you open, comment on or close (reason,
> evidence, link in the issue and in the repo record). An undocumented step is
> not finished. Append-only logs keep their old lines.

## Current assignment — balanced remaining lanes (2026-12-26)

**Read this first.** The frozen code head is `ad54891`
(`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`); it superseded
`421070b` and `6585635` for G2 on 2026-12-26. **G2 is not called; G3 Passed 2026-12-22 on
`421070b` only; G4 withdrawn; G5 DEFER; release DEFER.** The balanced plan is
`docs_recovery/BALANCE_PLAN_2026-12-26.md`; the task brief is `tasks/TASK-041.md`. Freeze:
`docs_recovery/GATE_FREEZE.md`.

> **2027-01-01 status addendum (User 3; routine docs, no gate row moved).** The numbered
> items below are the 2026-12-26 assignment and are kept as history. Completed since then:
> G3 re-run record on `ad54891` (`8094645958`), read by the owner as **G3 Passed
> 2026-12-29**; owner-queue R1–R7 verdicts (7 `APPROVE`, 2026-12-26, including the
> `c87bdf4` peer review); PR #154 (`9aec6d7`) and PR #155 (`bbec926`) merged 2026-12-30;
> issue #143 clean-PC start-path cross-check on `ad54891` (`8094064776`, `--smoke-test`
> exit 0, interactive window opened; #143 stays open for User 2's half); PR #157
> cross-review `REQUEST CHANGES` for process only (`8283075601`); 2027-01-01 daily line
> on PR #112 (`8283087843`). Current open items in this lane: routine PR #158
> (daily-log record, awaits User 2 cross-review and CI), standing cross-review of new
> User 2 work, and daily line on PR #112 by 18:00. G5 P3–P4 remains blocked by the
> owner's 2026-12-29 observer ruling (`8194756928`); U3-11 post-merge live session with
> User 1 remains not verified.

1. **G3 re-run on `ad54891` — required before a release from this head (yours).**
   - Sheet: `docs/RUN_SHEET_G3.md`; brief: `tasks/TASK-026.md`. Your 2026-12-22 pass stays on
     `421070b`; this is a new record on `ad54891`.
   - Reason: after the 2026-12-22 pass the repair approval path changed (`ce86190`/`61ad55f`:
     destructive-step confirmation in `ui/pages/repair.py`, `ui/components/approval_panel.py`,
     `ui/pages/editor.py`, step pacing and the failed-step name), plus the modal cleanup
     (`9c62d49`) and the status-enum fix (`c87bdf4`). The `421070b` record does not cover that
     repair panel and approval flow. All of those changes are owner-authored, and you did not
     author the repair panel or the retry backend, so the existing independence basis holds.
   - `git fetch origin && git switch --detach ad54891`; read the sheet and brief from
     `origin/pilot/integration`; paste `git log -1 --oneline` into the record; post the sheet
     template **verbatim** on PR #112 and tag `@medamineessid`. If the re-run fails, record
     the exact message and stop; the owner takes the one fix round and you re-run.

2. **Issue #143 start-path cross-check on a clean Windows PC.** On your own Windows PC (the one
   used for G3), create a fresh `.venv-g2` from `ad54891` (`py -3.12 -m venv .venv-g2`, install
   `requirements-dev.txt` with `.venv-g2\Scripts\python.exe`), then run
   `.venv-g2\Scripts\python.exe app.py --smoke-test` and `app.py` in an interactive desktop
   session. Post the exit code and the `once.log` tail on issue #143. This separates "User 2's
   machine" from "the head `ad54891`". It is not gate evidence and does not call G2.

3. **PR #154 rework and peer review.**
   - Rebase PR #154 onto `pilot/integration`, remove the `tasks/TASK-039.md` collision with the
     current owner brief (put the history-grouping brief under its own TASK id), and answer
     User 2's review. Keep the six captures under `shots/u3-history/` consistent with `ad54891`.
   - Review `c87bdf4` (owner's 4-file status-enum fix in `ui/pages/activity.py`, `home.py`,
     `my_automations.py`, `ui/shell.py`): check the 7 comparisons read `WorkflowStatus`/
     `StepStatus` values, no visible text changed, and the named tests pass. Post one verdict
     comment per `docs/REVIEW_PROMPT.md` (APPROVE / REQUEST CHANGES / ESCALATE). You own the
     UI, so this review is yours. A peer review is not a gate record.

4. **Human review of the owner's work (7 items; queue `docs_recovery/REVIEW_QUEUE_2026-12-26.md`).**
   Review the owner-authored changes since 2026-12-17: R1 TASK-032 noise filter (`dc29469`);
   R2 TASK-033 recording service and launcher (`e85e5da`); R3 TASK-034 typing-chunk merge
   (`86c5399`); R4 **safety first** TASK-035 UI destructive checkboxes, plain-word details and
   failed-step banner (`ce86190`); R5 TASK-037 modal cleanup (`9c62d49`); R6 TASK-040 status
   enums (`c87bdf4`, same as item 3); R7 TASK-041 balance-plan docs (`afce981`). For each item
   read the diff, run the named tests, and post one verdict comment on PR #112 (APPROVE /
   REQUEST CHANGES / ESCALATE) per `docs/REVIEW_PROMPT.md`. The log's `Human review:` lines
   stay blank because the log is append-only; the queue is the record. A verdict is not a gate
   record. Item 3 (the `c87bdf4` review) and R6 are the same review; count it once.

5. **G5 participants (P3–P4), sessions after the G2 record is read.** Recruit at least two
   people who wrote no code **now**; once the owner reads G2, run 35-minute sessions on a flow
   you did not write (if the flow includes your code, User 2 observes); record rows `P3` and
   `P4` per `docs_recovery/G5_DECISION_PACK.md`; app-window captures only. G5 is blocked until
   then.

6. **G4 is withdrawn (owner decision 2026-12-21).** Do not run `docs/RUN_SHEET_G4.md`. Keep
   PR #112 ready for the owner decision; post your daily line.

7. **Standing cross-review and increased daily load (owner policy 2026-12-28; brief
   `tasks/TASK-043.md`).** Until the owner says stop, you review **every** item User 2
   (`@AzerNaouai`) produces — PR, commit, brief, doc change, gate record, review verdict — not
   only `c87bdf4`. Post one verdict per item on the PR (or PR #112 for a commit or record) per
   `docs/REVIEW_PROMPT.md` (APPROVE / REQUEST CHANGES / ESCALATE) within one working day. Raise
   your daily target: two queue verdicts per working day (safety item first) until your 7
   queue items are done; one cross-review verdict on new User 2 work; one step on the G3
   re-run and #143; your daily line on PR #112 by 18:00. A missed daily minimum is a blocker. A
   cross-review verdict is not a gate record.

8. **Freedom, fixed owner window and guardrails (owner policy 2026-12-28; brief
   `tasks/TASK-044.md`).** The owner stops writing product code and normal docs and keeps the
   gate role. Decide alone: order of work, branches, your own task briefs, gate runs and
   verdicts, one fix round if the fix is in your lane. Waits for the owner's one 60-minute
   window each working day at 17:00: gate rows, `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`,
   merges into `pilot/integration`, the release, `AGENTS.md`, the freeze, the deadline. Gates
   first: no new code push to `pilot/integration` while a gate run is in flight. The author of
   a fix never runs or reviews that gate; if one user fixes a failed gate, the other user runs
   it; a fix in the other lane goes to the other user, else it waits for the owner window. A
   second gate failure stops that gate and waits for the owner window.

> **Historical:** this file was the two-week plan (2026-11-29) superseded by the closed gate
> sprint `docs_recovery/GATE_SPRINT_PLAN.md` and the 5-day handover plan
> `docs_recovery/NEXT_WINDOW_PLAN.md`; its role and ownership sections still apply.

Status: proposed, 2026-11-29. Owner: **User 3 / `@Hedi-Choukeni`** (mapping agreed 2026-11-30).
Read `PILOT_PLAN.md` §5 (interface contract) and `GUIDELINES.md` before starting.
Baseline commit: `adb385c438307a725b7072cbbbf95a32e7b21847`.

## Role

You own everything a person sees and everything the recorder captures:

- the event model and the recording store;
- mouse-button identity, double-click, scroll, expanded keys, and focus capture;
- plain-language draft descriptions;
- the review page, the pick hotkey, the repair panel, the history page, and the consent dialog.

You do **not** own the engine policy, the storage migrations, the resolver, or the acceptance
scripts. You consume the engine's helpers and review User 2's data shapes.

**Load:** 10 days. **Branch prefix:** `pilot/u3-`. **Daily target:** `pilot/integration`.

## Before D1: look at the current UI

```text
./.venv/Scripts/python.exe -m pytest -q tests/test_b3_review_wiring.py tests/test_approvals.py tests/test_editor_page.py tests/test_activity_page.py
./.venv/Scripts/python.exe app.py --screenshot shots/tmp/before-review.png --page review
QT_SCALE_FACTOR=1.5 ./.venv/Scripts/python.exe app.py --screenshot shots/tmp/before-review-150.png --page review
```

View both images. Note clipped text, enum names, and layout problems in the daily log. This is the
"before" baseline for the pilot's UI work.

---

## D1 — U3-1 (0.5 day): contract and baseline

**Goal:** agree on the event and step shapes before writing code.

**Do:**

- [ ] Read `PILOT_PLAN.md` §5.1–§5.7.
- [ ] Create `pilot/u3-recorder` from `pilot/integration`.
- [ ] Run the baseline tests and capture the "before" screenshots above.
- [ ] Confirm the event fields, the five new step kinds, the target JSON, and the plain-language
      rules.
- [ ] Raise any disagreement before G0.

**Acceptance:** G0 checklist complete; the baseline screenshots are viewed and noted.

## D1 — U3-2 (0.5 day): event model and recording schema v2

**Goal:** the recorder can describe the F1 actions without breaking old recordings.

**Files:** `recorder/models.py`, `recorder/storage.py`, `tests/test_recorder_storage.py`.

**Do:**

- [ ] Add `MouseButton` and `ScrollDirection` enums.
- [ ] Add the defaulted fields from `PILOT_PLAN.md` §5.1 to `RecordedEvent`.
- [ ] Add `SCROLL` to `RecordedEventKind`. Keep `MOUSE_CLICK` and `KEY_PRESS`.
- [ ] Add `schema_version: int = 2` to `Recording`.
- [ ] The store reads v1 (missing fields use defaults) and writes v2. A v2 file read by a v1 reader
      is refused with a clear message, not partially loaded.
- [ ] Tests:
  - `test_v1_recording_loads_with_defaulted_fields`
  - `test_v2_fields_round_trip`
  - `test_a_newer_recording_schema_is_refused`
  - `test_a_corrupt_recording_is_refused_without_partial_load`

**Acceptance:** old fixtures load; new fields survive save/load; the newer-schema refusal is plain.

## D2 — U3-3 (1 day): mouse capture

**Goal:** left, right, middle, double-click, and scroll are captured with enough detail to replay.

**Files:** `integrations/recorder.py`, `tests/test_recorder.py`.

**Do:**

- [ ] `_on_click` records the button (`LEFT`, `RIGHT`, `MIDDLE`) instead of ignoring it.
- [ ] Double-click coalescing:
  - buffer the first press for the system double-click time (use `GetDoubleClickTime()` on Windows;
    inject `double_click_seconds` for tests, default 0.5 s);
  - a second press within the window and within 4 px emits one `MOUSE_CLICK` with `click_count=2`;
  - a slow second press flushes the first click and starts a new pair;
  - `stop()` flushes a pending click.
  - Do not emit the first click immediately; that would make a double-click two separate steps.
- [ ] `on_scroll`:
  - capture `(x, y, dx, dy)` and the element under the pointer;
  - convert to notches: `max(1, round(abs(delta) / 120))`, capped at 10;
  - direction from the sign; emit `SCROLL`;
  - flush pending text before the scroll, as a click does.
- [ ] Ignore Once's own window, as the current code does.
- [ ] Password fields: skip the click and clear the text buffer; do not emit coordinates that could
      reveal a password field's contents.
- [ ] Tests with a fake listener and a fake clock:
  - `test_left_click_records_left_button`
  - `test_right_click_records_right_button`
  - `test_middle_click_is_recorded_as_middle`
  - `test_two_fast_clicks_become_one_double_click`
  - `test_two_slow_clicks_stay_two_clicks`
  - `test_stop_flushes_a_pending_click`
  - `test_scroll_down_three_notches`
  - `test_scroll_is_capped_at_ten_notches`
  - `test_password_click_is_skipped`

**Acceptance:** the tests pass; a manual recording in Notepad shows one double-click event, not two
clicks, in the saved JSON.

**Evidence:** test output; the saved JSON excerpt.

## D3 — U3-4 (1 day): keyboard and focus capture

**Goal:** the expanded key set and window switches are recorded without polluting text.

**Files:** `integrations/recorder.py`, `tests/test_recorder.py`.

**Do:**

- [ ] Track `ctrl`, `alt`, and `shift` down/up. `shift` alone does not make a shortcut; it changes
      the text case.
- [ ] Capture named keys: `enter`, `escape`, `tab`, `space`, `backspace`, `delete`, `insert`,
      `home`, `end`, `pageup`, `pagedown`, `arrowup`, `arrowdown`, `arrowleft`, `arrowright`,
      `f1`–`f12`.
- [ ] Capture combos: `ctrl`/`alt` + a letter or digit, `ctrl+shift` + a letter, up to three
      modifiers. Normalize to lowercase, modifiers in `ctrl+alt+shift` order.
- [ ] Do not capture `win` combos; emit a `KEY_PRESS` with `key=None` and a note, or skip with a
      logged reason. Do not replay them.
- [ ] Flush the text buffer before a combo or a named key, so "abc" + Ctrl+S becomes text then
      shortcut.
- [ ] Do not append the combo key to the text buffer.
- [ ] Focus: extend `WindowEventMonitor` to diff the foreground `(process, title)` and emit
      `WINDOW_FOCUS` when it changes, ignoring Once's own window. Bound the poll to 250 ms.
- [ ] Tests:
  - `test_ctrl_end_is_recorded_as_a_combo`
  - `test_alt_f_is_recorded_as_a_combo`
  - `test_f5_is_recorded_as_a_named_key`
  - `test_arrow_keys_are_recorded`
  - `test_shift_letter_stays_text`
  - `test_ctrl_letter_is_not_appended_to_text`
  - `test_win_combo_is_not_recorded_as_replayable`
  - `test_focus_change_emits_a_window_focus_event`
  - `test_once_own_window_is_ignored`
  - `test_password_field_clears_the_buffer_and_skips_the_key`
  - `test_arbitrary_click_key_scroll_order_is_preserved` (the emitted events keep the performed order)

**Acceptance:** the tests pass; a manual Notepad recording with Ctrl+End and F5 shows the right
events; the text buffer does not contain the shortcut letters.

## D4 — U3-5 (1 day): draft descriptions and step mapping

**Goal:** every recorded F1 action becomes a reviewable, validated step with a plain sentence.

**Files:** `recorder/drafts.py`, `ai/provider.py`, `tests/test_recording_provider.py`.

**Do:**

- [x] Add the new fields to `RawDraftAction`.
- [x] `_describe` for:
  - double-click: `Double-click the 'Save' button in Document - Notepad.`
  - right-click: `Right-click the 'report.txt' file in Documents.`
  - scroll: `Scroll down 3 notches over the file list in Documents.`
  - keys: `Press Ctrl+End in Document - Notepad.`
  - focus: `Switch to the 'Calculator' window.`
- [x] `_step_for_action`:
  - `MOUSE_CLICK` + `click_count == 2` → `DOUBLE_CLICK_UI_ELEMENT`
  - `MOUSE_CLICK` + `button == RIGHT` → `RIGHT_CLICK_UI_ELEMENT`
  - `MOUSE_CLICK` + `button == MIDDLE` → `REPORT` ("Once recorded this middle-click but cannot
    repeat it yet.")
  - `SCROLL` → `SCROLL_UI_ELEMENT`
  - `KEY_PRESS` + key in `ALLOWED_SHORTCUTS` → `PRESS_SHORTCUT`
  - `KEY_PRESS` + valid expanded combo → `PRESS_KEYS`
  - `KEY_PRESS` + unsupported → `REPORT` with a plain sentence
  - `WINDOW_FOCUS` → `FOCUS_WINDOW` when the window is not already the current target; otherwise
    skip to avoid noise.
- [x] Attach `descriptor=descriptor_from_event(action)` to every click, type, and shortcut step.
      If it returns `None`, keep the step and mark it in the review model as "identified by position
      only."
- [x] Set `safety=classify_safety(...)` from User 2's `engine/safety.py`. If the helper is not ready,
      use the existing default and leave a note with the task ID; do not invent a second classifier.
- [x] Build the target JSON exactly as in `PILOT_PLAN.md` §5.3.
- [x] Tests:
  - `test_double_click_becomes_a_double_click_step`
  - `test_right_click_becomes_a_right_click_step`
  - `test_middle_click_becomes_observation_only`
  - `test_scroll_becomes_a_bounded_scroll_step`
  - `test_ctrl_end_becomes_press_keys`
  - `test_f5_becomes_press_keys`
  - `test_unsupported_combo_becomes_observation_only`
  - `test_focus_becomes_focus_window`
  - `test_every_step_has_a_human_sentence`
  - `test_click_step_carries_a_descriptor_when_identity_exists`
  - `test_password_field_never_becomes_a_step`

**Acceptance:** a scripted recording of six F1 actions produces the six expected step kinds; the
workflow passes `WorkflowRunner.validate`; no step contains an enum name in its message.

**Coordination:** User 2 supplies `descriptor_from_event` and `classify_safety`. You own
`ai/provider.py`; do not let User 2 edit it. Ask for the helper signature, not a patch.

**Status:** merged via PR #85 (`a7f6d75`). The mapping, descriptors and safety classes are in
`ai/provider.py`; the named tests landed under equivalent names in
`tests/test_u3_step_mapping.py` (mouse variants, bounded scroll, key combinations, focus
de-duplication, refused combinations) and `tests/test_recording_provider.py` (semantic
click/type/shortcut, password never becomes a step). Replay of the five provider methods has no
live Windows desktop acceptance yet.

## D5 — U3-6 (1 day): review page for the new actions

**Goal:** a person can read and approve the new steps without knowing what an enum is.

**Files:** `ui/pages/review.py`, `ui/components/formatting.py` (if needed),
`tests/test_review_page.py` (new; the existing `tests/test_review_ui.py` covers the agent-proposal
panel, not the recorded-draft review).

**Do:**

- [x] Show every F1 step kind with a plain sentence and a short "what will happen" line.
- [x] Mark a step with no descriptor: "Once will find this control by its position. It may not
      survive a layout change." Do not hide it.
- [x] Mark an observation-only step: "Once recorded this but cannot repeat it."
- [x] Allow disabling a step before approval; a disabled step is not sent to the executor.
- [x] Do not show automation ids, enum names, JSON, or step IDs in the main text. Put them behind a
      "Details" expander if they are needed for support.
- [x] Keep the existing approve/edit/run flow working.
- [x] Tests:
  - `test_new_step_kinds_have_plain_sentences`
  - `test_position_only_step_is_marked`
  - `test_observation_only_step_is_marked`
  - `test_no_enum_names_in_visible_text`
  - `test_disabling_a_step_removes_it_from_the_approved_workflow`
- [x] Screenshots at 100% and 150%; view them; check clipping, contrast, and scrollbars at 960 and
      1600 px.

**Status:** implemented; verified on the Linux offscreen suite and the Windows CI full suite
(`scripts/verify.ps1`). Live #44 Windows desktop acceptance remains pending. A "Details" expander
was not added because the main text needs none of the hidden fields.

**Acceptance:** the page reads like a task, not a log; the tests and screenshots pass the checklist
in `GUIDELINES.md` §7.

## D6 — U3-7 (1 day): pick hotkey

**Goal:** a person can point at the right control without clicking it and without a mid-run dialog.

**Files:** new `integrations/pick_mode.py`, new `controller/pick.py` (or a method on the service),
`tests/test_pick_mode.py`.

**Do:**

- [x] A global hotkey `Ctrl+Alt+P`, designed like `integrations/kill_switch.py`:
  - register only while the repair panel is open;
  - on press, read the cursor position and call `UIAElementProvider.inspect_point(x, y)`;
  - return a `PickedElement` with `UIElementInfo`, window title, process name, and position;
  - do not click, type, or change focus.
- [x] Refuse:
  - a password field: "This is a password field. Once will not record it."
  - an element with no identity clue: "Once cannot identify this control by name or id. Try a
    different control."
  - Once's own window.
- [x] The controller converts the picked element with
      `integrations.uia_adapter.descriptor_from_element`.
- [x] Tests with a fake listener and a fake element provider:
  - `test_pick_returns_a_descriptor_without_clicking`
  - `test_password_field_is_refused`
  - `test_element_without_identity_is_refused`
  - `test_once_own_window_is_refused`
  - `test_hotkey_is_registered_only_while_the_panel_is_open`

**Acceptance:** the tests pass; a manual pick over a File Explorer file returns its name and id and
does not select or open it.

**Status:** implemented on `pilot/integration` (`integrations/pick_mode.py`, `controller/pick.py`);
`tests/test_pick_mode.py` passes. The manual real-desktop pick over a File Explorer file was
not performed here.

## D7 — U3-8 (1 day): repair panel

**Goal:** the failed run explains itself and the retry is one deliberate action.

**Files:** new `ui/pages/repair.py`, `ui/shell.py`, `ui/workers.py`, `tests/test_repair_ui.py`.

**Do:**

- [ ] When a run fails on a target step, show the repair panel:
  - which step failed, in the recorded sentence;
  - why: "I could not find the 'report.txt' file" or "More than one control matches";
  - the alternatives the resolver saw, if any, with plain labels;
  - a "Point at the control" button that arms `Ctrl+Alt+P`;
  - the picked element: "The 'report-2026.txt' file";
  - "Retry from this step" and "Cancel".
- [ ] The retry button:
  - shows the new target and asks for confirmation;
  - calls `WorkflowService.retry_from_step` with a fresh approval;
  - runs on a worker; disables the panel while running;
  - shows the retry result and the link to the failed run.
- [ ] If the picked element has no descriptor, keep the button disabled and explain why.
- [ ] Do not offer "skip and continue." A skipped step would make the rest of the run a lie.
- [ ] Tests:
  - `test_repair_panel_shows_the_failed_step_and_reason`
  - `test_repair_panel_shows_alternatives_without_ids`
  - `test_retry_button_is_disabled_until_a_target_is_picked`
  - `test_retry_calls_the_controller_with_a_fresh_approval`
  - `test_retry_does_not_offer_skip_and_continue`
  - `test_retry_result_links_to_the_failed_run`
- [ ] Screenshots at 100% and 150%; view them.

**Acceptance:** the panel is understandable without a developer; the retry cannot run without a
picked target and a confirmation.

## D8 — U3-9 (1 day): history and evidence page

**Goal:** a person can see what happened, what was repaired, and what was retried.

**Files:** `ui/pages/activity.py`, `ui/components/formatting.py`, `tests/test_activity_page.py`.

**Do:**

- [ ] Show the failed run, the repair, and the retry as one group:
  - failed at step N, reason;
  - repaired on date, old target → new target;
  - retried from step N, result;
  - a link to each run's steps.
- [ ] Show the step resolution evidence in plain language: "found by name and role," "the name
      changed," "you chose this target."
- [ ] Do not show run IDs, step IDs, enum names, or JSON in the main text. A "Details" expander may
      show them.
- [ ] Keep the existing delete/clear actions working and honest.
- [ ] Tests:
  - `test_history_groups_failed_repair_and_retry`
  - `test_repair_shows_old_and_new_target`
  - `test_no_internal_ids_in_visible_text`
  - `test_retry_steps_show_not_repeated_for_prior_steps`
- [ ] Screenshots at 100% and 150%; view them.

**Acceptance:** the three runs read as one story, and a prior step is never shown as if it ran again.

## D9 — U3-10 (0.5 day): consent dialog and shell wiring

**Goal:** the default is local, and cloud analysis needs a deliberate choice every time.

**Files:** new `ui/dialogs/cloud_consent.py`, `ui/shell.py`, `tests/test_consent_ui.py`.

**Do:**

- [x] Show the dialog only when a provider key is configured. If no key, call the service with
      `allow_cloud=False` and show a one-line note: "Cloud analysis is not configured; Once used the
      local draft."
- [x] The dialog says:
  - the provider and endpoint;
  - what is sent: the redacted action list, process names, and window titles;
  - what is not sent: screenshots, typed text, clipboard, credentials;
  - "Keep it local" (default) and "Send this recording for analysis."
- [x] Do not persist the choice.
- [x] Call `WorkflowService.analyze_recording(request, allow_cloud=...)`, not the module directly.
- [x] Tests:
  - `test_no_key_uses_local_without_a_dialog`
  - `test_dialog_default_is_local`
  - `test_local_choice_calls_the_service_with_false`
  - `test_consent_choice_calls_the_service_with_true`
  - `test_choice_is_not_persisted`
- [x] Screenshot the dialog at 100% and 150%; view it.

**Acceptance:** a recording with no key never opens a dialog and never calls the network; a
recording with a key asks, and the default is local.

**Status:** implemented on `pilot/integration` (`ui/dialogs/cloud_consent.py`, shell wiring);
`tests/test_consent_ui.py` passes. The dialog was captured at 100% and 150% in
`shots/u3-evidence/` and viewed.

## D9 — U3-11 (0.5 day): real-desktop UI integration

**Do:**

- [ ] Run the full GUI flow with User 1: record → review → approve → replay → break → repair →
      retry → history.
- [ ] Fix UI issues found in the run; do not change the engine to hide a UI problem.
- [ ] Capture the scenario screenshots under `shots/scenarios/<scenario>/NN-step.png`.
- [ ] Check the 960 px and 1600 px widths; no horizontal scrollbar.

**Acceptance:** the flow completes through the GUI; the screenshots are viewed; the top three
usability issues are fixed or written in `KNOWN_LIMITS.md`.

## D10 — U3-12 (1 day): screenshots, suite, handoff

**Do:**

- [ ] `python app.py --diagnose`; check fonts and icon sizes.
- [ ] Screenshots at 100% and 150% for review, repair, activity, and the consent dialog.
- [ ] Contrast check on the new text; add `tests/test_ui_text.py::test_no_internal_tokens_in_visible_text`
      and run it.
- [ ] Full suite: `./.venv/Scripts/python.exe -m pytest -q`.
- [ ] Write `docs_recovery/evidence/u3-summary.md`: each task, test, screenshot, result, level.
- [ ] Handoff note: what is not done, which P1 items were cut, and the UI boundary.

**Acceptance:** the suite is green; every screenshot is viewed and under 300 KB; the summary is
complete.

---

## PR sequence

| PR | Branch | Contents | Gate |
| --- | --- | --- | --- |
| 1 | `pilot/u3-events` | event model + schema v2 | G1 |
| 2 | `pilot/u3-mouse` | button, double-click, scroll | G2 |
| 3 | `pilot/u3-keys` | expanded keys + focus | G2 |
| 4 | `pilot/u3-drafts` | descriptions + mapping + descriptors | G2 |
| 5 | `pilot/u3-review` | review page | G2 |
| 6 | `pilot/u3-pick` | pick hotkey | G3 |
| 7 | `pilot/u3-repair-ui` | repair panel + retry | G3 |
| 8 | `pilot/u3-history` | history grouping | G3 |
| 9 | `pilot/u3-consent` | consent dialog | G4 |
| 10 | `pilot/u3-integration` | fixes from the real runs | G4 |

Each PR: one logical change, green suite, screenshots viewed, and a second reviewer.

## Definition of done

- [ ] The recorder captures every F1 action without breaking old recordings.
- [ ] Every step has a plain sentence; unsupported actions are marked, not dropped.
- [ ] The review page shows what will happen and marks position-only targets.
- [ ] The pick hotkey reads without clicking and refuses password/identity-less controls.
- [ ] The repair panel shows the reason and retries only with a fresh approval.
- [ ] History groups the failed run, the repair, and the retry.
- [ ] The consent dialog defaults to local and is not persisted.
- [ ] All screenshots are viewed at 100% and 150%.
- [ ] The full suite is green and `docs_recovery/evidence/u3-summary.md` is complete.
