# Current UI defects — V1 to V10

Status: current
Last verified: 2026-12-08 · `pilot/u1-row-overflow` (stacked on `pilot/u1-v2-v4-approval` `9e1276f`)
Owner: lane B (app experience)


Checked against `603a326` on 2026-11-26 and refreshed on 2026-12-08.
`docs/archive/UX_AUDIT.md` is historical; do not use its D1–D10 numbers for new
work. V1, V5 and V8 are fixed (PR #29 and PR #27); V2/V3/V4/V6/V7/V9 and the
new V11 are fixed (V2/V4 on PR #104, the rest on this branch); V10 could not be
reproduced. Reference captures are in
`docs/ui-reference/defects/` (app window only, never a full desktop; generated
by `scripts/capture_ui_defects.py` from synthetic fixtures at 960x600 and
1920x1020, and not yet reviewed by a person — see that folder's README).

## Blocking the app

### V1 — Delete confirmation buttons are unreadable — **FIXED** (PR #29)
Was: a plain `QMessageBox` whose buttons the platform style painted, so Delete
rendered white on near-white and Cancel was faint. Now `DeleteConfirmDialog`
(`ui/components/delete_confirm.py:58`) subclasses `ConfirmDialog`
(`ui/components/dialog.py:112`): Delete is a filled danger button with white
text, Cancel is an outlined navy button, both have a focus state, and Cancel is
the default. Pinned by `tests/test_confirm_dialog.py`; evidence level **tests
only** — no person has reviewed the after capture yet. Before capture:
`docs/ui-reference/defects/delete-dialog-960x600.png`.

### V2 — Permission panel overlaps and cuts off actions — **FIXED** (2026-12-08)
Was: the panel stacked paragraph, action list, footnote and both buttons in one
`QVBoxLayout`, was added below the automation list, and the unbounded step list
pushed "Approve for this run" and "Do not run" off the page. Now the panel sits
directly under the banner at the top of the page (`ui/pages/my_automations.py`),
its step list is bounded to 96–140 px (`ui/components/approval_panel.py`) so a
long automation scrolls inside the list, and the page scrolls the panel into
view when approval opens. Pinned by
`tests/test_b2_approval_panel.py::test_a_long_approval_list_keeps_both_buttons_inside_the_panel`.
After captures: `my-automations-approval-after-960x600.png` and
`my-automations-approval-after-1920x1020.png` in `docs/ui-reference/`,
both viewed; evidence level **tests + own screen**, no person sign-off yet.
Before capture: `docs/ui-reference/defects/my-automations-960x600.png`.

### V4 — Rows say "Running..." while waiting for approval — **FIXED** (2026-12-08)
Was: the approval-pending branch called `_set_running(True)`, so every row's
button said "Running…" before any worker existed. Now
`AutomationRow.set_running(..., label_running=False)` blocks the row but keeps
the "Run" label, the page shows
"Waiting for your approval before this run starts." (`MY_APPROVAL_WAITING`), and
a one-step automation keeps one readable row instead of 96px of empty tan area;
a multi-step list still stops at 140px so both buttons stay visible.
"Running…" is only set by `_start_run` once the worker thread exists. Pinned by
`tests/test_b2_approval_panel.py::test_unapproved_mutating_automation_cannot_run`
(details text and every row's button label are asserted).

## Layout

### V3 — Preview / Clear drafts floats over a row — **FIXED** (2026-12-08)
Was: `ui/pages/my_automations.py` added the list first and the two controls after
it, so at a narrow height the controls floated over a row. The two controls now
live in their own `myAutomationsToolbar` row above `workflowList`, and the row
hides itself while nothing is saved (Preview and Clear drafts only produced a
hint banner on an empty page). Pinned by `tests/test_my_automations_layout.py`
and `tests/test_my_automations_page.py::test_the_toolbar_hides_while_nothing_is_saved`.
After capture: `docs/ui-reference/my-automations-rows-after-960x600.png`,
viewed. Before capture: `docs/ui-reference/defects/my-automations-960x600.png`.

### V5 — Hover/press animation escapes the button rectangle — **FIXED** (PR #27)
Was: the button painted itself scaled about its centre, so the border left the
widget rectangle, and `HOVER_SCALE`/`PRESS_SCALE` lived in the styles module.
Now `ui/components/buttons.py` has no `paintEvent` override and no scale
(grep, 2026-11-26): hover changes colour and border, the arrow shifts 4px, press
moves 1px inward, and everything stays inside the rectangle. Pinned by
`tests/test_layout_geometry.py` (edge midpoints stay opaque at rest, hover and
press) and `tests/test_design_v4.py`; evidence level **tests only**. Before
capture: `docs/ui-reference/defects/settings-960x600.png`.

### V8 — Sidebar widths and focus outline disagree — **FIXED** (PR #27)
Was: rows had inconsistent widths and focus painted a second pill. Now rows
expand to the rail (`QSizePolicy.Expanding`, `ui/components/sidebar_item.py:91`),
the pill spans the full row, and `_keyboard_focus` is set only for Tab, Backtab
and Shortcut focus reasons (`:123`), so keyboard focus is an outline and a click
is not. Verified by `tests/test_layout_geometry.py`; evidence level **tests
only**. Before capture: `docs/ui-reference/defects/home-960x600.png`.

## Polish

### V6 — Home hero spacing and alignment — **FIXED** (2026-12-08)
Was: at 960x600 the page did not have the height the hero needs, so Qt squeezed
the layout and the 128px display lines painted over the subtitle and over both
actions; the one-line subtitle was also wider than the panel and was cut
mid-word. Now the hero holds its real minimum height, Home scrolls inside a
`ScrollPage` instead of compressing it, the display line box is never shorter
than Anton's cap height (the 0.85 box was 109px against a 110px cap, so the two
lines touched at 150%), the micro label sits 12px above the title, and the
subtitle elides with a tooltip instead of clipping. Pinned by
`tests/test_row_overflow.py::test_home_page_scrolls_instead_of_squeezing_the_hero`
and `::test_hero_holds_enough_height_for_both_display_lines`.
After captures: `docs/ui-reference/home-hero-after-960x600.png`,
`home-hero-after-1920x1020.png` and `home-hero-after-960x600-scale1-5.png`, all
viewed. Before: `docs/ui-reference/defects/home-960x600.png`.

### V7 — Page header band gaps are 8px — **FIXED** (2026-12-08)
Was: `ui/components/band.py` used `SPACING_XS` between micro, title and
subtitle, so the micro label looked glued to the 72px title. The column now uses
one 12px rhythm (`SPACING_MD`), measured from the laid-out widgets by
`tests/test_row_overflow.py::test_page_band_uses_one_twelve_pixel_rhythm`.
Seen in the after captures above and in
`docs/ui-reference/my-automations-rows-after-960x600.png`.

### V9 — "Files need attention" has no detail — **FIXED** (2026-12-08)
Was: the banner showed one generic sentence, so the user knew a file was broken
but not which one or why. `WorkflowService.unreadable_workflows()` now returns
the file name and the validator's plain reason for each unreadable file
(absolute paths removed, invalid JSON named as such), and the banner lists up to
four of them, then `…and N more.`. Pinned by
`tests/test_my_automations_page.py::test_the_unreadable_banner_names_each_file_and_its_reason`.
After: `docs/ui-reference/my-automations-rows-after-960x600.png` (viewed) —
`broken-notes.json: the file is not valid JSON.` and
`vscode-session.json: A workflow step has unknown or missing fields.`
The banner still offers no Reveal action; that remains future work.

### V10 — Step-card chip overlaps the title — **NOT REPRODUCED** (2026-12-08)
At 960x600, 1920x1020 and 150% the kind chip and the editable title keep their
own space in `ui/pages/review.py`; the chip is left of the title column and
there is no overlap in `docs/ui-reference/defects/details-960x600.png` or the
fresh regeneration of it. No code changed. If it reappears, capture the window
state that shows it on issue #18 before touching the layout.

### V11 — Long row titles push chips and actions off-screen — **FIXED** (2026-12-08)
Was: in Home's recent runs, Activity's run rows and My automations' rows, the
title was a plain `QLabel`. A `QLabel` reports its whole text as its minimum
width, so one long automation name (or the saved/last-run caption under it) made
the row wider than the page: at 960x600 the status chip was cut at the right
edge and Activity/My automations lost the Rerun and Run/Open/Delete buttons
entirely, which made the run actions unreachable. Now `ui/components/labels.py`
provides `ElidedLabel`, which keeps the full text for data and tooltips, paints
it elided with `…`, reports a zero minimum width, and takes the row's leftover
width; the caption line uses it too. Pinned by `tests/test_row_overflow.py`
(automation row, activity row, elided label, and the blank-name regression the
first version caused).
After captures: `docs/ui-reference/my-automations-rows-after-960x600.png`
and `docs/ui-reference/my-automations-rows-after-1920x1020.png`, both viewed.
Before:
`docs/ui-reference/defects/my-automations-960x600.png` (chip cut at the edge,
buttons absent).

### V12 — Activity list leaves a tall empty box under its runs — **FIXED** (2026-12-08)
Was: `ui/pages/activity.py` sized the history list as
`12 + runs * (ROW_HEIGHT + 12)` while a one-line caption row is shorter than
`ROW_HEIGHT`, so three runs left about 150px of empty list box and pushed the
details card to the bottom of the page. The list now sums its measured
`sizeHintForRow` values, floored at one `ROW_HEIGHT` and capped at 520px.
Pinned by `tests/test_activity_page.py::test_the_run_list_is_as_tall_as_the_rows_it_holds`.
After captures: `docs/ui-reference/activity-runs-after-960x600.png` and
`docs/ui-reference/activity-runs-after-1920x1020.png`, both viewed.

## Old D1–D10 status (code inspection, not a visual check)

| old item | status | evidence |
| --- | --- | --- |
| D1 failed runs hidden on Home | FIXED | `ui/pages/home.py:181-192` reads all history statuses |
| D2 raw ids on Home | FIXED | `ui/pages/home.py:186` uses `friendly_run_name` |
| D3 centred 260px actions column | FIXED | `ui/pages/home.py:66-73`, `ui/components/hero.py:123-159` |
| D4 modal Run confirmation | FIXED | `ui/pages/my_automations.py:136-146` uses `InlineConfirm` |
| D5 raw validation error text | FIXED (2026-12-08) | the details line no longer prefixes `Error:`; it shows the plain sentence (`_show_page_error`, `_on_run_failed`, delete failure). Pinned by `tests/test_my_automations_page.py::test_a_failed_run_shows_the_plain_message_not_an_error_prefix` |
| D6 Activity not refreshed after run | FIXED (2026-12-08) | My automations now emits `run_recorded` when a run is written to history and the shell refreshes Activity and Home from it. Pinned by `tests/test_my_automations_page.py::test_a_finished_run_announces_that_history_changed` and `tests/test_shell.py::test_a_run_from_my_automations_refreshes_activity_and_home` |
| D7 raw ids on Activity | FIXED | `ui/pages/activity.py:184-187` |
| D8 no timestamps / empty state | FIXED | `ui/pages/activity.py:171-177,187` |
| D9 Create dead-end modal | FIXED | `ui/pages/create_automation.py:64-65`, `ui/shell.py:540-543` |
| D10 modal information/exec in Settings | FIXED | `ui/pages/settings.py:79,137,149` use `Banner`; no `QMessageBox`/`exec` in current Settings (grep) |

D5 and D6 are fixed on this branch (2026-12-08); see their rows above.
