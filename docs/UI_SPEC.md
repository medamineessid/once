# UI spec

The machine-readable source of this page is `scripts/ui_spec.py`; a test asserts
the two never drift. `scripts/ui_audit.py` enforces every line, for each page and
state, at 100/125/150% scale and at 960x600, 1280x800 and 1920x1020.

## Required elements

Every objectName below must exist, not be hidden on purpose, have a non-zero
size and stay inside the window (or its page's scroll viewport) horizontally.
Content below a scroll fold is allowed, because scrolling is how it is reached.
Missing, hidden, zero-size or horizontally off-screen is a finding.

### Home

| objectName | element |
| --- | --- |
| `sidebarHomeButton` | sidebar row 1 |
| `sidebarAutomationsButton` | sidebar row 2 |
| `sidebarActivityButton` | sidebar row 3 |
| `sidebarSettingsButton` | sidebar row 4 |
| `heroPanel` | the blue hero panel |
| `heroMicro` | "N saved automations ready" |
| `heroLine` | display line 1, "AUTOMATE" |
| `heroLineAccent` | display line 2, "ANYTHING." |
| `heroSubtitle` | guiding line under the hero |
| `circleButton` | the Record circle |
| `heroSecondaryButton` | the Build control |
| `statNumber` | a stat tile's number |
| `activityLabel` | "YOUR RECENT RUNS" |

### My automations

| objectName | element |
| --- | --- |
| `pageBand` | the header band |
| `pageMicro` | the micro label |
| `pageTitle` | "MY AUTOMATIONS" |
| `pageSubtitle` | the one-line description |
| `workflowList` | the list of saved automations |
| `myAutomationsToolbar` | the row holding Preview and Clear unnamed drafts |

With the attention banner shown: `banner`, `bannerTitle`, `bannerBody`,
`bannerDismiss`.

### Activity

| objectName | element |
| --- | --- |
| `activitiesList` | the run list |
| `detailsContainer` | the detail area of the selected run |
| `activityDetailsLabel` | its text |

### Settings

| objectName | element |
| --- | --- |
| `settingsScroll` | the scroll area |
| `settingsWidget` | its content |

### Automation details

| objectName | element |
| --- | --- |
| `detailsScrollArea` | the scrolling body |
| `goalLabel` | the goal line |
| `stepsList` | the step list |

The permission panel is hidden until a run needs approval, so it is required in
the `permission_panel` state below, not on the details page.

### Permission panel (inside Automation details)

| objectName | element |
| --- | --- |
| `approvalPanel` | the panel |
| `approvalPanelTitle` | its title |
| `approvalStepList` | the ordered action list |
| `approvalPanelBindingNote` | the footnote |
| `primaryActionButton` | "Approve for this run" — always visible |
| `secondaryActionButton` | "Do not run" — always visible |

### Confirm-delete dialog

| objectName | element |
| --- | --- |
| `tokenDialog` | the dialog |
| `dialogTitle` | its title |
| `dialogMessage` | its message |
| `dangerFilledButton` | Delete, the filled danger action |
| `secondaryActionButton` | Cancel |
| `dialogCheckbox` | the optional "also delete runs" choice |

### Parameter dialog

| objectName | element |
| --- | --- |
| `parameterDialog` | the dialog |
| `dialogBody` | its body |
| `fieldLabel` | one label per required value |

The dialog's Ok and Cancel come from a standard `QDialogButtonBox`, so they
carry no objectName of their own.

## Structural rules

| rule | page | requirement |
| --- | --- | --- |
| `header_gaps` | every page with a band | 8–12px between micro label, title and subtitle |
| `sidebar_equal_width` | every page | the four sidebar items share one width and one left edge |
| `sidebar_focus_not_pill` | every page | keyboard focus draws an outline, never the active pill fill |
| `hero_lines_stacked` | Home | the display lines stack, and the accent line is right-hung past the host's edge |
| `hero_micro_gap` | Home | 10–14px between the micro label and the first display line |
| `record_circle_padding` | Home | circle ≥ 96px, icon ≤ 48px |
| `build_label_centred` | Home | the Build label fits its button |
| `row_run_label` | My automations | only a running row says "Running"; a row waiting for approval keeps "Run" (disabled) |
| `settings_checker_border` | Settings | the Configure checker control has a visible border on all four edges |

## Defect classes the audit checks on every page and state

| check | meaning |
| --- | --- |
| `a-contains` | a visible widget leaves its parent, the window or its scroll viewport |
| `b-overlap` | two visible leaf widgets overlap and are not ancestor/descendant |
| `c-clipped` | text needs more room than the widget gives it (the band title may overhang by `BAND_CROP_PX`, no more) |
| `d-contrast` | a button's text is under 3:1 against its own background |
| `d-border` | an outlined button has no visible border on one of its four edges |
| `e-required` | a required element is missing, hidden, zero-size or off-screen |
| `f-animation` | hovering or pressing moves or resizes the control |
| `f-rule` | a structural rule above does not hold |

## Running it

```powershell
python scripts/ui_audit.py                 # real Windows platform, all scales and sizes
python scripts/ui_audit.py --offscreen     # the same checks without real windows
python scripts/ui_audit.py --scale 100 --offscreen
```

Every run happens in a child process, because the scale and the platform can only
be chosen before the app exists: `--scale 100` really renders at 100% and
`--offscreen` really uses the offscreen platform. It writes app-window PNGs and
`audit-report.json` to a temp folder, prints a summary and exits non-zero when it
finds anything. The data folder is synthetic (`scripts/build_ui_fixtures.py`);
the real one is never opened. A widget on a stacked page that is not the current
one is not measured, and neither is a layout that has not settled yet.

**Standing rule:** run the full audit before every UI-visible pull request and
attach the summary. It is not part of `scripts/verify.ps1` or CI yet: a full
pass takes several minutes, so it is a deliberate local step.
