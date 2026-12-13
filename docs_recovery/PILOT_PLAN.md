# Pilot plan — two weeks, three people, one working app

> **Calendar superseded (2026-12-13):** the two-week calendar in §1 is historical.
> The live schedule is `docs_recovery/GATE_SPRINT_PLAN.md` (2026-12-14 → 2026-12-17; floor
> 2026-12-16); the roles and the load split in §2 still apply.

Status: proposed, 2026-11-29. Read-only recovery folder; no tracked file was changed.
Baseline: commit `adb385c438307a725b7072cbbbf95a32e7b21847`.
Requirements: `PILOT_REQUIREMENTS.md`. Working rules: `GUIDELINES.md`.

## 1. The shape of the two weeks

The pilot proves one general mechanism on the F1 action vocabulary:

**record → review → approve → replay → stop when the screen changed → point at the right control →
remember it → retry from the failed step → history shows all three runs.**

It does not prove full fidelity, and it does not add a fixed app list. The conformance apps are a
sample; the boundary is UI Automation.

| Day | Phase | Shared gate |
| --- | --- | --- |
| **D1** | Decide and freeze the contract; start safety | **G0** at noon: purpose, P0 list, interface contract, owners, branches |
| **D2** | Safety: policy bypass, consent, destructive classification | **G1** at end of day: safety tests green; probes refuse |
| **D3–D4** | Recorder events; descriptors; smart replay wired; review UI | — |
| **D5** | F1 actions, part 1: double-click and right-click | — |
| **D6** | F1 actions, part 2: scroll, expanded keys, focus; review page | **G2** at end of day: F1 actions merged; unit tests and a scripted real-desktop tour pass |
| **D7–D8** | Pick, repair, override, retry from step, linked history | **G3** at end of day D8: the scripted repair loop and linked history pass |
| **D9** | Second app and integration; consent | **G4** at end of day: the second app passes without app-specific code (scripted) |
| **D10** | Demo, demand review, go/no-go, retrospective | **G5** at end of day: decision recorded |

User 1's independent L3 acceptance follows each gate the next morning. The gate is the implementation
signal, not the final acceptance: G2 on D6, User 1's F1 run on D7; G3 on D8, User 1's repair run on
D9; G4 on D9, User 1's second-app run on D10. A gate that is called early is not a gate.

The calendar assumes full-time work. A half-day slip is absorbed by the buffer in each person's
load; a one-day slip triggers the cut list in §9, not a longer pilot.

## 2. Roles and load

| Person | GitHub | Owns | Does not own | Load |
| --- | --- | --- | --- | --- |
| **User 1** | `@medamineessid` | Purpose, requirements, acceptance, real-desktop verification, safety review, docs, demand interviews, build verification, go/no-go | Engine, recorder, or UI implementation | **8.5 days** |
| **User 2** | `@AzerNaouai` | Engine, resolver, replay actions, policy, approval, override storage, retry engine, consent backend | Recorder capture, Qt pages, screenshots | **10 days** |
| **User 3** | `@Hedi-Choukeni` | Recorder events, draft descriptions, review/repair/history UI, pick hotkey, consent dialog, screenshots | Engine policy, storage migrations, acceptance scripts | **10 days** |

The role-to-person mapping was agreed by the owner on 2026-11-30. User 1 has slightly less
implementation load because the owner also reviews every PR and runs the independent acceptance.
The difference is 1.5 days, not a different commitment.

### Who reviews what

- User 2's PRs: User 1 reviews for safety and evidence; User 3 reviews the interface.
- User 3's PRs: User 1 reviews for plain language and screenshots; User 2 reviews the data shapes.
- User 1's docs and scripts: User 2 checks commands and claims; User 3 checks that the screenshots
  and UI descriptions match what a person sees.

No one merges their own PR without a second pair of eyes.

## 3. Phase detail

### Phase 0 — Decide and freeze (D1 morning)

Outputs:

- `PURPOSE.md`, `PILOT_REQUIREMENTS.md`, this plan, `GUIDELINES.md`, the three task files.
- The interface contract in §5, signed off in the daily log.
- Branches created; baseline suite run; the two known defects confirmed.

Gate G0: the owner can say the purpose in one sentence, the P0 list is frozen, and every person can
name their D1 task and its acceptance test.

### Phase 1 — Safety before features (D1 afternoon–D2)

1. Close the `run_workflow` bypass: the fallback path uses the read-only policy and refuses mutating
   steps. `run_desktop_approved` remains the only mutating path.
2. Add the per-use cloud consent gate. Default is local; no consent means no poster call.
3. Add explicit safety classes: clicks and typing are `REVERSIBLE`; delete-like actions and a close
   without a preceding save are `DESTRUCTIVE`. Without this, the resolver stops on every click.

Gate G1: the bypass probe prints `REFUSED`; the consent probe shows zero network calls without
consent; the safety-class tests pass; the full suite is green.

### Phase 2 — Fidelity and resolution (D3–D6)

1. Recorder captures button identity, double-click, scroll, expanded keys, and focus changes.
2. Drafts describe the new actions in plain language and attach a descriptor when the element has
   identity clues.
3. The smart replay provider is wired into `run_desktop_approved` and enabled by default for
   approved runs; `ONCE_SMART_REPLAY=0` disables it.
4. The two defects found in the baseline are fixed:
   - the draft never set `descriptor`, so smart replay could never handle a step;
   - `UiaTargetAdapter` used the window title as the process clue, so the resolver disqualified
     every candidate when the recording carried a process name.
5. New replay kinds: double-click, right-click, scroll, expanded keys, focus.

Gate G2: the F1 actions are merged and unit-tested, and a scripted real-desktop tour passes. Each
action has a named test and a real run. User 1 repeats the tour independently on D7; that run is the
L3 acceptance, not the gate.

### Phase 3 — Repair loop (D7–D8)

1. `Ctrl+Alt+P` reads the element under the cursor without clicking it.
2. The repair panel shows the failed step, the reason, and the alternatives the resolver saw.
3. The picked descriptor is stored as an override keyed by workflow and step, with a workflow
   fingerprint so a changed workflow invalidates it.
4. Retry starts at the failed step, marks earlier steps as not repeated, and requires a fresh
   approval that shows the new target.
5. History links the failed run, the repair, and the retry.

Gate G3: the scripted repair run records a click on a file, renames the file, replays, stops, picks
the renamed file, retries, and shows the successful run linked to the repair. User 1 repeats it
independently on D9. If either run fails, use the falsification rule.

### Phase 4 — Generalisation and acceptance (D8–D10)

1. Run the same mechanism on a second app with no app-specific code. Calculator is the suggested
   second app: it has stable UIA metadata, a mode switch that moves buttons, and a readable result.
2. Run the human acceptance: a task recorded by a person, not a fixture. User 1's independent runs
   are the F1 tour on D7, the repair on D9, and the second app on D10.
3. Build the one-folder app with `--data-dir`; smoke test; screenshot.
4. Update the docs with real proof levels and known limits.

Gate G4: the second app passes, or the exact failing step is documented as the boundary. A second
app that needs app-specific code is a falsification, not a success. User 1 repeats the second-app
run independently on D10.

### Phase 5 — Demo and decision (D10)

1. Demo the recorded task, the breakage, the repair, and the retry.
2. Review the five demand interviews.
3. Score the gates; write `PILOT_REVIEW.md`.
4. Decide: continue, narrow, or stop. Record it with a date.

Gate G5: a written go/no-go with evidence, not a feeling.

## 4. The daily rhythm

| Time | Activity | Output |
| --- | --- | --- |
| 09:00 | 15-minute stand-up: yesterday, today, blocker | Updated task board |
| 09:15 | Deep work block 1 | One task, tests included |
| 13:00 | Deep work block 2 | One task, tests included |
| 17:00 | 30-minute owner review: run the acceptance, look at the evidence | PR review or a written rejection |
| 17:30 | Append to `docs_recovery/DAILY_LOG.md` | What was verified, what was not |

The daily log is append-only and short:

```
## 2026-12-01 — D3
- U2: descriptor wiring merged (PR #). Verified: test_recording_provider passes; smart replay
  handles a recorded click. Not verified: real desktop (scheduled D5).
- U3: review page shows double-click and scroll. Screenshot at 100% and 150% viewed.
- Blocker: none.
```

## 5. Interface contract (frozen at G0)

This is the only contract between the three workstreams. Change it in writing, with both owners,
before changing code.

### 5.1 Recorder events (`recorder/models.py`)

Keep the existing kinds; add fields with defaults so old recordings still load.

```python
class MouseButton(StrEnum):
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    MIDDLE = "MIDDLE"


class ScrollDirection(StrEnum):
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


# RecordedEvent additions, all defaulted:
button: MouseButton | None = None
click_count: int = 1  # 1 or 2
scroll_direction: ScrollDirection | None = None
scroll_notches: int = 0  # 1..10
modifiers: tuple[str, ...] = ()  # ("ctrl",), ("ctrl", "shift")
key_name: str | None = None  # "delete", "f5", "arrowleft", ...
```

- `RecordedEventKind` gains `SCROLL`. `MOUSE_CLICK` covers left, right, and double-click through
  the fields; `KEY_PRESS` covers combos through `key` and `modifiers`.
- `Recording` gains `schema_version: int = 2`. The store reads v1 (missing fields use defaults) and
  writes v2. A v2 recording is refused by a v1 reader with a clear message, not a partial load.

### 5.2 Workflow step kinds (`engine/workflow.py`)

```python
DOUBLE_CLICK_UI_ELEMENT = "DOUBLE_CLICK_UI_ELEMENT"
RIGHT_CLICK_UI_ELEMENT = "RIGHT_CLICK_UI_ELEMENT"
SCROLL_UI_ELEMENT = "SCROLL_UI_ELEMENT"
PRESS_KEYS = "PRESS_KEYS"
FOCUS_WINDOW = "FOCUS_WINDOW"
```

`PRESS_SHORTCUT` stays for the existing allowlist; `PRESS_KEYS` is the expanded, validated grammar.

### 5.3 Target JSON

Click-like kinds (same shape as today's `CLICK_UI_ELEMENT`):

```json
{"window": {"title": "Untitled - Notepad"},
 "element": {"automation_id": "Save", "control_type": "Button", "name": "Save"}}
```

Scroll adds two bounded fields:

```json
{"window": {"title": "..."}, "element": {...},
 "direction": "down", "notches": 3}
```

Expanded keys:

```json
{"window": {"title": "..."}, "keys": "ctrl+end"}
```

Focus:

```json
{"title": "Untitled - Notepad", "process_name": "notepad.exe"}
```

Validation rules:

- `notches` is an integer 1–10; anything else is refused before execution.
- `keys` is one key plus up to three modifiers from `ctrl`, `alt`, `shift`; the key is a single
  letter, a digit, or a name from `ALLOWED_KEY_NAMES` (`enter`, `escape`, `tab`, `space`,
  `backspace`, `delete`, `insert`, `home`, `end`, `pageup`, `pagedown`, `arrowup`, `arrowdown`,
  `arrowleft`, `arrowright`, `f1`–`f12`). `win` is refused. `alt+f4`, `alt+tab`,
  `ctrl+alt+delete`, and `ctrl+shift+escape` are refused by name.
- `FOCUS_WINDOW` needs a title or a process name; if both match more than one window, it fails
  closed.

### 5.4 Policy and approval (`engine/replay.py`, `engine/desktop.py`)

- Every new kind is added to `MUTATING_DESKTOP_KINDS`; therefore
  `DESKTOP_INTERACTION_POLICY` and the approval gate include it automatically.
- `READ_ONLY_POLICY` is unchanged and excludes every new kind.
- `WorkflowService.run_workflow` uses `READ_ONLY_POLICY` and refuses a mutating workflow. It is no
  longer a general-purpose execution path.
- `run_desktop_approved` is the only path that can execute a mutating desktop step.
- A new kind without a policy entry fails the `tests/test_replay.py` policy matrix.

### 5.5 Safety classes (`engine/workflow.py`, `ai/provider.py`)

| Step | Class | Rule |
| --- | --- | --- |
| Inspect, scroll, focus | `READ_ONLY` | No confirmation beyond the run approval |
| Click, double-click, right-click, type, launch | `REVERSIBLE` | May run after workflow approval |
| Click on a destructive label | `DESTRUCTIVE` | Always stops; the person confirms or removes the step |
| `PRESS_KEYS` with `delete` or `shift+delete` | `DESTRUCTIVE` | Same |
| Close after a recorded save | `REVERSIBLE` | The save step is in the same workflow before the close |
| Close without a save | `DESTRUCTIVE` | The app may have unsaved data |

Destructive labels are matched case-insensitively and in the recorded UI language: `delete`,
`remove`, `discard`, `overwrite`, `uninstall`, `format`, `erase`, `reset`, `don't save`,
`ne pas enregistrer`, `supprimer`, `effacer`. The list lives in one module and has a test.

The default derivation in `WorkflowStep.__post_init__` stays for old workflows. New drafts set
`safety` explicitly. The resolver's `DESTRUCTIVE` rule is not weakened; it now applies to genuinely
destructive steps instead of every click.

### 5.6 Descriptors and smart replay

- `integrations/uia_adapter.descriptor_from_event(action)` is the only capture function.
- The draft builder attaches `descriptor=descriptor_from_event(action)` to every click, type, and
  shortcut step when it returns a descriptor. If it returns `None`, the step still runs through the
  deterministic adapter and the review page marks it "identified by position only."
- `UiaTargetAdapter._process_name()` must return the real process name or omit the `PROCESS` clue.
  Returning the window title is a defect: the resolver treats it as an app mismatch and disqualifies
  every candidate.
- A composite `SmartReplayProvider` builds one `UiaTargetAdapter` + `SmartReplay` per step from the
  step's target JSON. If the target has no window title, it declines and the deterministic adapter
  runs the step.
- Smart replay is **on by default for approved desktop runs**. `ONCE_SMART_REPLAY=0` disables it.
  The existing env-var opt-in is not the product behaviour.
- The pilot does not ask mid-run. An ambiguous or destructive step stops; the repair panel is the
  asking surface. This keeps the worker thread free of blocking dialogs.

### 5.7 Overrides and repair (`storage/overrides.py`, `storage/database.py`)

```sql
CREATE TABLE target_overrides (
    override_id          TEXT PRIMARY KEY,
    workflow_id          TEXT NOT NULL,
    workflow_fingerprint TEXT NOT NULL,
    step_id              TEXT NOT NULL,
    descriptor_json      TEXT NOT NULL,
    source               TEXT NOT NULL,   -- 'pick' or 'manual'
    created_at           TEXT NOT NULL,
    UNIQUE (workflow_id, step_id)
);

CREATE TABLE repairs (
    repair_id      TEXT PRIMARY KEY,
    workflow_id    TEXT NOT NULL,
    failed_run_id  TEXT NOT NULL,
    retry_run_id   TEXT,
    step_id        TEXT NOT NULL,
    override_id    TEXT NOT NULL,
    created_at     TEXT NOT NULL
);
```

- `workflow_fingerprint` is SHA-256 over the canonical step list. A changed workflow invalidates
  the override; the repair panel says so instead of applying a stale target.
- `WorkflowRunner.run(..., start_at_step_id=None, overrides=None)` applies overrides with
  `dataclasses.replace` before execution and records `override_applied=<id>` in the step evidence.
- Steps before `start_at_step_id` are recorded `SKIPPED` with "Not repeated: completed in an earlier
  run." The report never pretends they ran.
- `WorkflowService.retry_from_step` builds the updated workflow, calls
  `approve_desktop_workflow` again, and only then runs. A retry without a fresh approval is refused.
- `WorkflowService.record_repair` writes the `repairs` row after the retry run exists.

### 5.8 Consent (`ai/analyze_recording.py`, `controller/service.py`, `ui/`)

```python
analyze_recording(request, *, allow_cloud: bool = False, ...) -> ProviderDraft
WorkflowService.analyze_recording(request, *, allow_cloud: bool = False) -> ProviderDraft
```

- `allow_cloud=False` always uses `deterministic_recording_provider()`; no network code runs.
- `allow_cloud=True` uses the configured provider with the existing redaction and fallback.
- The UI shows the consent dialog only when a key is configured. The dialog names the provider, the
  endpoint, and the exact data (redacted action list, process names, window titles; no screenshots,
  no keystrokes, no credentials). The default button is "Keep it local." The choice is not
  persisted.
- A missing key means local, with a plain note; it is not an error.

### 5.9 Build (`app.py`)

- `--data-dir <path>` selects the application data folder for the run. It is created if missing and
  never deleted.
- `--smoke-test`, `--screenshot`, and `--diagnose` honour it.
- The one-folder build is verified with `dist/Once/Once.exe --smoke-test --data-dir <temp>`.

### 5.10 Ownership of shared files

| File | Owner | Rule |
| --- | --- | --- |
| `recorder/models.py`, `recorder/storage.py`, `recorder/drafts.py` | U3 | U2 reads; changes need a note |
| `integrations/recorder.py` | U3 | Capture only |
| `integrations/pick_mode.py` (new) | U3 | Capture only; no UI |
| `integrations/uia_adapter.py` | U2 | Descriptor capture and replay |
| `integrations/windows_desktop.py` | U2 | Replay actions |
| `engine/workflow.py` | U2 | Step kinds, validation, retry |
| `engine/replay.py`, `engine/desktop.py` | U2 | Policy and approval |
| `storage/overrides.py` (new), `storage/database.py` | U2 | Migration and store |
| `controller/service.py` | U2 | All new service methods |
| `ai/provider.py` | U3 | Mapping and descriptions; U2 supplies `descriptor_from_event` |
| `ai/analyze_recording.py` | U2 | Consent parameter |
| `ui/pages/review.py`, `ui/pages/repair.py` (new), `ui/pages/activity.py` | U3 | UI only |
| `ui/shell.py`, `ui/workers.py` | U3 for UI; U2 for the worker branch | Pair on the branch change |
| `app.py` | U1 | `--data-dir` only |
| `scripts/accept_*.py`, `scripts/probe_*.py` | U1 | Acceptance and probes |
| `docs_recovery/*` | U1 | Everyone may append to the daily log |

## 6. Branch and merge strategy

```
main
 └── pilot/integration          (daily target; always green)
      ├── pilot/u2-safety
      ├── pilot/u2-resolver
      ├── pilot/u2-actions
      ├── pilot/u2-repair
      ├── pilot/u3-recorder
      ├── pilot/u3-review
      ├── pilot/u3-repair-ui
      ├── pilot/u3-consent
      └── pilot/u1-acceptance
```

- One task per branch; one logical change per PR; conventional commit messages.
- Rebase on `pilot/integration` every morning; resolve conflicts before starting new work.
- `pilot/integration` merges to `main` at G1, G3, and G5 only, after the full suite is green.
- A red suite blocks the merge. A flaky test is fixed or quarantined with a written reason and an
  issue; it is not silently skipped.
- No direct commits to `main`.

## 7. Evidence and proof levels

Every P0 row in `PILOT_REQUIREMENTS.md` has a level. The evidence index `EVIDENCE.md` records:

| Column | Example |
| --- | --- |
| Requirement | P0-06 |
| Test or script | `tests/test_pick_mode.py::test_pick_returns_a_descriptor_without_clicking` |
| Command | `./.venv/Scripts/python.exe -m pytest -q tests/test_pick_mode.py` |
| Result | `3 passed` |
| Level | L0 |
| Date / commit | 2026-12-04 / `abc1234` |
| Artifact | `docs_recovery/evidence/pick-2026-12-04.log` |

A real-desktop row also records the app, the Windows build, the display scale, and whether the
screenshot was viewed. "The script exited 0" is L2; "a person watched the GUI do it" is L3.

## 8. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Resolver disqualifies every candidate because the process clue is the window title | **Certain** (found in baseline) | Blocks P0-05 | Fix in D3; test with a recorded `notepad.exe` descriptor against a window titled `Untitled - Notepad` |
| Every click is `DESTRUCTIVE`, so smart replay stops on every step | **Certain** (found in baseline) | Blocks P0-04 | Safety classes in D2; test a Save click and a Delete click |
| Double-click coalescing is timing-sensitive | Medium | Wrong click count | Buffer the first click for the system double-click time; inject a clock; test press/press, press/release/press, and slow pairs |
| UIA metadata is missing in the chosen second app | Medium | P0-04/05 not proven | Choose Calculator; if it fails, document the exact control and use Character Map |
| Qt worker thread cannot show the pick UI | Medium | Repair loop stalls | The run stops first; the pick happens on the GUI thread after the worker finishes. No mid-run dialog. |
| PyInstaller misses a new module | Medium | P0-13 fails | Build at D5 and D10; add hidden imports; smoke test with `--data-dir` |
| Scope creep (drag, clipboard, menus) | High | P0 slips | The cut list in §9; a new action needs all six pieces in `PILOT_REQUIREMENTS.md` §9 |
| Two people edit `ai/provider.py` | Medium | Merge conflict | U3 owns it; U2 supplies the helper and reviews; sequence the PRs |
| Demand is absent | Unknown | No reason to widen | Five interviews by D9; a no-go is a valid result |
| A real-desktop test damages a document | Low | Trust and data loss | Scratch folder only; no real documents; close only launched apps; kill switch |

## 9. Cut list (in order)

If the pilot falls behind, cut from the bottom, never from safety:

1. P1-08 coverage report.
2. P1-05 attention banner.
3. P1-04 guided recording.
4. P1-06 third app.
5. P1-02 menu/file-dialog steps.
6. P1-01 drag and drop.
7. P1-07 destructive confirmation.
8. P1-03 clipboard content.

P0-01 to P0-13 are not cuttable. If P0-07 cannot pass, the pilot has failed its thesis; use §10.

## 10. Falsification and stop rules

Write these down before D1 ends. They are the reason the pilot exists.

1. **Safety stop (G1):** if the bypass or consent tests cannot be made green, stop feature work.
   A product that cannot enforce its own approval gate is not ready for a desktop.
2. **Repair stop (G3):** if a renamed control cannot be repaired and retried in File Explorer, the
   general-product thesis is wrong. Pivot to a regression checker for a known app set, or stop.
3. **Generalisation stop (G4):** if the second app needs app-specific code, the product is a
   per-app automation tool, not a general recorder. Narrow the promise in `PURPOSE.md` and say so.
4. **Demand stop (G5):** if fewer than three of five interviewees recognise the pain and none can
   name a task they would record, do not widen the product. Keep it as a personal tool or stop.

A stop is a successful outcome if it is written down with evidence. Continuing after a failed gate
is the failure.

## 11. Definition of done at D10

- P0-01 to P0-13 have evidence at the stated level in `EVIDENCE.md`.
- One task recorded by a human, not a fixture, replays successfully.
- One breakage is repaired and retried, with history linking all three runs.
- The second app passes without app-specific code, or the boundary is documented.
- `KNOWN_LIMITS.md` lists every action and app that does not work.
- The one-folder build launches with an isolated data directory.
- The demo runs end to end in under ten minutes.
- `PILOT_REVIEW.md` records the gate results and the go/no-go.

## 12. What is not in the pilot

Drag and drop, clipboard content, menus as a dedicated step, file dialogs as a dedicated step,
canvas apps, elevated apps, multi-monitor, Windows 10, ARM64, installer, signing, accounts, cloud
sync, telemetry, scheduling, and any runtime LLM execution. These are F2/F3 or P2, and saying so is
part of the deliverable.
