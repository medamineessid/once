"""Tests for the safe local recording analysis provider."""

from __future__ import annotations

import json

from ai.models import AnalysisRequest, ProviderDraft
from ai.provider import deterministic_recording_provider
from engine.resolve.models import SafetyClass
from engine.workflow import StepKind, WorkflowRunner
from recorder.drafts import RawDraft, RawDraftAction, build_raw_draft
from recorder.models import RecordedEvent, RecordedEventKind, Recording, UIElementInfo
from storage.workflows import load_workflow, save_workflow


def test_recording_provider_creates_reviewable_observation_steps() -> None:
    draft = RawDraft(
        "capture-1",
        (
            RawDraftAction(1, "Click at (10, 20).", RecordedEventKind.MOUSE_CLICK),
            RawDraftAction(2, "Key press observed.", RecordedEventKind.KEY_PRESS),
        ),
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert isinstance(proposal, ProviderDraft)
    assert proposal.workflow.workflow_id == "recording-capture-1"
    assert [step.message for step in proposal.workflow.steps] == [
        "Click at (10, 20).",
        "Key press observed.",
    ]


def _draft(actions: tuple[RawDraftAction, ...]) -> RawDraft:
    return RawDraft("capture-2", actions)


def test_window_observations_map_to_launch_and_close_steps() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            RawDraftAction(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="app.exe",
                window_title="Example App",
                executable_path=exe,
            ),
            RawDraftAction(
                2,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="app.exe",
                window_title="Example App",
                executable_path=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    kinds = [step.kind for step in proposal.workflow.steps]
    targets = [step.target for step in proposal.workflow.steps]
    assert kinds == [StepKind.LAUNCH_APPLICATION, StepKind.CLOSE_APPLICATION]
    assert json.loads(targets[0]) == {"executable": exe}
    assert json.loads(targets[1]) == {"executable": exe}


def test_unknown_processes_stay_report_observations() -> None:
    draft = _draft(
        (
            RawDraftAction(
                1,
                "An unrecorded window opened.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="unknown.exe",
                window_title="Unknown Window",
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    kinds = [step.kind for step in proposal.workflow.steps]
    assert kinds == [StepKind.REPORT]
    assert "executable path not recorded" in proposal.workflow.steps[0].message


def test_close_without_a_launch_stays_a_report() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            RawDraftAction(
                1,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="app.exe",
                window_title="Example App",
                executable_path=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    step = proposal.workflow.steps[0]
    assert step.kind is StepKind.REPORT
    assert "does not launch" in step.message


def test_repeated_launches_collapse_into_one_launch() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            RawDraftAction(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="app.exe",
                window_title="Example App",
                executable_path=exe,
            ),
            RawDraftAction(
                2,
                "An app.exe window opened: another window.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="app.exe",
                window_title="another window",
                executable_path=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    kinds = [step.kind for step in proposal.workflow.steps]
    assert kinds == [StepKind.LAUNCH_APPLICATION, StepKind.REPORT]


def test_semantic_click_type_and_shortcut_events_map_to_replayable_steps(tmp_path) -> None:
    exe = r"C:\Program Files\Example\app.exe"
    events = (
        RecordedEvent(
            1,
            1_000,
            RecordedEventKind.WINDOW_OPEN,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
        ),
        RecordedEvent(
            2,
            2_000,
            RecordedEventKind.MOUSE_CLICK,
            x=120,
            y=80,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
            element=UIElementInfo(
                control_type="Button",
                name="Compute",
                automation_id="btnCompute",
                class_name="Button",
            ),
        ),
        RecordedEvent(
            3,
            3_000,
            RecordedEventKind.TEXT_INPUT,
            text="42",
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
            element=UIElementInfo(
                control_type="Edit",
                name="Input",
                automation_id="txtInput",
                class_name="Edit",
            ),
        ),
        RecordedEvent(
            4,
            4_000,
            RecordedEventKind.KEY_PRESS,
            key="enter",
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
        ),
        RecordedEvent(
            5,
            5_000,
            RecordedEventKind.WINDOW_CLOSE,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
        ),
    )

    draft = build_raw_draft(Recording("capture-semantic", 1_000, events))
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))
    WorkflowRunner.validate(proposal.workflow)

    kinds = [step.kind for step in proposal.workflow.steps]
    assert kinds == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLICK_UI_ELEMENT,
        StepKind.TYPE_TEXT,
        StepKind.PRESS_SHORTCUT,
        StepKind.CLOSE_APPLICATION,
    ]
    click_target = json.loads(proposal.workflow.steps[1].target)
    assert click_target == {
        "interaction": "invoke",
        "element": {
            "automation_id": "btnCompute",
            "class_name": "Button",
            "control_type": "Button",
        },
        "window": {"title": "Example App"},
    }
    type_target = json.loads(proposal.workflow.steps[2].target)
    assert type_target["text"] == "42"
    assert type_target["window"] == {"title": "Example App"}
    click_descriptor = proposal.workflow.steps[1].descriptor
    type_descriptor = proposal.workflow.steps[2].descriptor
    assert click_descriptor is not None
    assert type_descriptor is not None
    assert {clue.kind.name for clue in click_descriptor.clues} >= {
        "AUTOMATION_ID",
        "ROLE",
        "NAME",
        "PROCESS",
    }
    assert {clue.kind.name for clue in type_descriptor.clues} >= {
        "AUTOMATION_ID",
        "ROLE",
        "NAME",
        "PROCESS",
    }

    workflow_path = tmp_path / "recorded.json"
    save_workflow(proposal.workflow, workflow_path)
    reloaded = load_workflow(workflow_path)
    assert reloaded.steps[1].descriptor == click_descriptor
    assert reloaded.steps[2].descriptor == type_descriptor


def test_password_text_event_never_produces_a_descriptor() -> None:
    event = RecordedEvent(
        1,
        1_000,
        RecordedEventKind.TEXT_INPUT,
        text="secret",
        window_title="Login",
        process_name="app.exe",
        executable_path=r"C:\Program Files\Example\app.exe",
        element=UIElementInfo(
            control_type="Edit",
            name="Password",
            automation_id="txtPassword",
            is_password=True,
        ),
    )
    draft = build_raw_draft(Recording("capture-password", 1_000, (event,)))

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert proposal.workflow.steps
    assert proposal.workflow.steps[0].descriptor is None


def test_titlebar_close_button_click_maps_to_report_step() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    events = (
        RecordedEvent(
            1,
            1_000,
            RecordedEventKind.WINDOW_OPEN,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
        ),
        RecordedEvent(
            2,
            2_000,
            RecordedEventKind.MOUSE_CLICK,
            x=500,
            y=10,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
            element=UIElementInfo(
                control_type="Button",
                name="Close",
                automation_id="Close",
            ),
        ),
        RecordedEvent(
            3,
            3_000,
            RecordedEventKind.WINDOW_CLOSE,
            window_title="Example App",
            process_name="app.exe",
            executable_path=exe,
        ),
    )
    draft = build_raw_draft(Recording("rec-close", 1_000, events))
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))
    kinds = [s.kind for s in proposal.workflow.steps]
    assert kinds == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.REPORT,
        StepKind.CLOSE_APPLICATION,
    ]


def test_treeitem_and_splitbutton_map_to_replayable_clicks() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    events = (
        RecordedEvent(
            1,
            1_000,
            RecordedEventKind.WINDOW_OPEN,
            window_title="Explorer",
            process_name="app.exe",
            executable_path=exe,
        ),
        RecordedEvent(
            2,
            2_000,
            RecordedEventKind.MOUSE_CLICK,
            x=100,
            y=200,
            window_title="Explorer",
            process_name="app.exe",
            executable_path=exe,
            element=UIElementInfo(
                control_type="TreeItem",
                name="Documents",
                automation_id="TreeItem_Docs",
            ),
        ),
        RecordedEvent(
            3,
            3_000,
            RecordedEventKind.MOUSE_CLICK,
            x=150,
            y=250,
            window_title="Explorer",
            process_name="app.exe",
            executable_path=exe,
            element=UIElementInfo(
                control_type="SplitButton",
                name="New",
                automation_id="Split_New",
            ),
        ),
    )
    draft = build_raw_draft(Recording("rec-tree", 1_000, events))
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))
    kinds = [s.kind for s in proposal.workflow.steps]
    assert kinds == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLICK_UI_ELEMENT,
        StepKind.CLICK_UI_ELEMENT,
    ]
    tree_target = json.loads(proposal.workflow.steps[1].target)
    assert tree_target["interaction"] == "select"
    assert tree_target["element"]["control_type"] == "TreeItem"

    split_target = json.loads(proposal.workflow.steps[2].target)
    assert split_target["interaction"] == "invoke"
    assert split_target["element"]["control_type"] == "SplitButton"


def test_real_recording_filters_os_shell_and_produces_clean_steps() -> None:
    """Replaying draft generation on recording-1794212626041060300.json must
    filter out OS shell processes and title-change flapping, leaving only the
    4 real user steps: launch Terminal, click Start, open Settings, close Settings."""
    from pathlib import Path

    from recorder.storage import RecordingStore

    fixture_dir = Path(__file__).parent / "fixtures"
    recording = RecordingStore(fixture_dir).load("recording-1794212626041060300")
    draft = build_raw_draft(recording)
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    actionable = [s for s in proposal.workflow.steps if s.kind is not StepKind.REPORT]
    assert [(s.kind, s.name) for s in actionable] == [
        (StepKind.LAUNCH_APPLICATION, "Open WindowsTerminal"),
        (StepKind.CLICK_UI_ELEMENT, "Click Démarrer"),
        (StepKind.CLICK_UI_ELEMENT, "Click Paramètres"),
        (StepKind.CLICK_UI_ELEMENT, "Close Paramètres"),
    ]
    assert json.loads(actionable[0].target)["executable"].endswith("WindowsTerminal.exe")
    # Ensure no OS shell processes were launched or closed:
    for step in proposal.workflow.steps:
        if step.kind in (StepKind.LAUNCH_APPLICATION, StepKind.CLOSE_APPLICATION):
            exe_name = Path(json.loads(step.target)["executable"]).name.lower()
            assert exe_name not in {
                "startmenuexperiencehost.exe",
                "applicationframehost.exe",
                "systemsettings.exe",
                "explorer.exe",
            }
    # Ensure WindowsTerminal was NOT emitted as CLOSE_APPLICATION (only renamed):
    close_steps = [s for s in proposal.workflow.steps if s.kind is StepKind.CLOSE_APPLICATION]
    assert close_steps == []


def test_title_changes_never_become_steps_in_a_draft() -> None:
    """A window title changing is the app reacting to typing, not a task step."""
    from recorder.drafts import RawDraft, RawDraftAction
    from recorder.models import RecordedEventKind

    draft = RawDraft(
        "recording-titles",
        (
            RawDraftAction(
                sequence=1,
                description="A Notepad window opened: Sans titre.",
                source_event=RecordedEventKind.WINDOW_OPEN,
                process_name="Notepad.exe",
                window_title="Sans titre - Bloc-notes",
                executable_path="C:/Windows/System32/notepad.exe",
            ),
            RawDraftAction(
                sequence=2,
                description="The Notepad.exe window title changed to: *once test.",
                source_event=RecordedEventKind.WINDOW_TITLE_CHANGED,
                process_name="Notepad.exe",
                window_title="*once test - Bloc-notes",
                executable_path="C:/Windows/System32/notepad.exe",
            ),
        ),
    )
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.kind for step in proposal.workflow.steps] == [StepKind.LAUNCH_APPLICATION]


def _app_action(
    sequence: int,
    description: str,
    source_event: RecordedEventKind,
    *,
    executable: str,
    process: str = "app.exe",
    title: str = "Example App",
    **kwargs: object,
) -> RawDraftAction:
    return RawDraftAction(
        sequence,
        description,
        source_event,
        process_name=process,
        window_title=title,
        executable_path=executable,
        **kwargs,
    )


def test_recorded_save_shortcut_makes_the_later_close_reversible() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "Press Ctrl+S in Example App.",
                RecordedEventKind.KEY_PRESS,
                executable=exe,
                key="s",
                modifiers=("ctrl",),
            ),
            _app_action(
                3,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    save = next(step for step in proposal.workflow.steps if step.kind is StepKind.PRESS_SHORTCUT)
    close = next(
        step for step in proposal.workflow.steps if step.kind is StepKind.CLOSE_APPLICATION
    )
    assert save.safety is SafetyClass.REVERSIBLE
    assert close.safety is SafetyClass.REVERSIBLE


def test_recorded_save_click_makes_the_later_close_reversible() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "Click the 'Save' Button.",
                RecordedEventKind.MOUSE_CLICK,
                executable=exe,
                element=UIElementInfo(name="Save", control_type="Button"),
            ),
            _app_action(
                3,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    close = next(
        step for step in proposal.workflow.steps if step.kind is StepKind.CLOSE_APPLICATION
    )
    assert close.safety is SafetyClass.REVERSIBLE


def test_close_without_a_recorded_save_stays_destructive() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    close = next(
        step for step in proposal.workflow.steps if step.kind is StepKind.CLOSE_APPLICATION
    )
    assert close.safety is SafetyClass.DESTRUCTIVE


def test_a_recorded_click_on_delete_is_destructive() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "Click the 'Delete' Button.",
                RecordedEventKind.MOUSE_CLICK,
                executable=exe,
                element=UIElementInfo(name="Delete", control_type="Button"),
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    click = next(step for step in proposal.workflow.steps if step.kind is StepKind.CLICK_UI_ELEMENT)
    assert click.safety is SafetyClass.DESTRUCTIVE


def _closes(proposal) -> list:
    return [step for step in proposal.workflow.steps if step.kind is StepKind.CLOSE_APPLICATION]


def test_a_save_in_another_application_does_not_authorize_the_close() -> None:
    exe_a = r"C:\Program Files\Alpha\alpha.exe"
    exe_b = r"C:\Program Files\Beta\beta.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An alpha.exe window opened: Alpha.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe_a,
                process="alpha.exe",
                title="Alpha",
            ),
            _app_action(
                2,
                "A beta.exe window opened: Beta.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe_b,
                process="beta.exe",
                title="Beta",
            ),
            _app_action(
                3,
                "Press Ctrl+S in Beta.",
                RecordedEventKind.KEY_PRESS,
                executable=exe_b,
                process="beta.exe",
                title="Beta",
                key="s",
                modifiers=("ctrl",),
            ),
            _app_action(
                4,
                "The alpha.exe window closed: Alpha.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe_a,
                process="alpha.exe",
                title="Alpha",
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.safety for step in _closes(proposal)] == [SafetyClass.DESTRUCTIVE]


def test_a_save_after_the_close_does_not_authorize_that_close() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
            _app_action(
                3,
                "Press Ctrl+S in Example App.",
                RecordedEventKind.KEY_PRESS,
                executable=exe,
                key="s",
                modifiers=("ctrl",),
            ),
            _app_action(
                4,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.safety for step in _closes(proposal)] == [
        SafetyClass.DESTRUCTIVE,
        SafetyClass.REVERSIBLE,
    ]


def test_a_save_as_click_does_not_authorize_the_close() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "Click the 'Save As' Button.",
                RecordedEventKind.MOUSE_CLICK,
                executable=exe,
                element=UIElementInfo(name="Save As", control_type="Button"),
            ),
            _app_action(
                3,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.safety for step in _closes(proposal)] == [SafetyClass.DESTRUCTIVE]


def test_conflicting_application_identity_does_not_authorize_the_close() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            _app_action(
                2,
                "Press Ctrl+S in Example App.",
                RecordedEventKind.KEY_PRESS,
                executable=exe,
                key="s",
                modifiers=("ctrl",),
            ),
            _app_action(
                3,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
                process="other.exe",
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.safety for step in _closes(proposal)] == [SafetyClass.DESTRUCTIVE]


def test_a_save_with_no_application_identity_does_not_authorize_the_close() -> None:
    exe = r"C:\Program Files\Example\app.exe"
    draft = _draft(
        (
            _app_action(
                1,
                "An app.exe window opened: Example App.",
                RecordedEventKind.WINDOW_OPEN,
                executable=exe,
            ),
            RawDraftAction(
                2,
                "Press Ctrl+S in Example App.",
                RecordedEventKind.KEY_PRESS,
                window_title="Example App",
                key="s",
                modifiers=("ctrl",),
            ),
            _app_action(
                3,
                "The app.exe window closed: Example App.",
                RecordedEventKind.WINDOW_CLOSE,
                executable=exe,
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [step.safety for step in _closes(proposal)] == [SafetyClass.DESTRUCTIVE]


def test_notepad_search_recording_maps_to_launch_type_and_close_only() -> None:
    """A Win-key search -> Notepad -> type -> close recording stays replayable.

    The Win key is deliberately not recorded. The transient SearchHost window,
    its focus/title noise, the redundant focus events for the app this draft
    itself launches, and the caption close click recorded after WINDOW_CLOSE
    must never become replayable steps.
    """
    notepad = (
        r"C:\Program Files\WindowsApps\Microsoft.WindowsNotepad_11.2609.11.0"
        r"_x64__8wekyb3d8bbwe\Notepad\Notepad.exe"
    )
    search = r"C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\SearchHost.exe"
    title = "car does stunt.txt \u2013 Bloc-notes"
    draft = _draft(
        (
            RawDraftAction(
                1,
                "Switch to the 'Rechercher' window.",
                RecordedEventKind.WINDOW_FOCUS,
                process_name="SearchHost.exe",
                window_title="Rechercher",
            ),
            RawDraftAction(
                2,
                "A SearchHost.exe window opened: Rechercher.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="SearchHost.exe",
                window_title="Rechercher",
                executable_path=search,
            ),
            RawDraftAction(
                3,
                "Text input in Rechercher: 'note'.",
                RecordedEventKind.TEXT_INPUT,
                process_name="SearchHost.exe",
                window_title="Rechercher",
                executable_path=search,
                element=UIElementInfo(
                    automation_id="SearchTextBox",
                    control_type="Edit",
                    name="Zone de recherche",
                    class_name="RichEditBox",
                ),
                text="note",
            ),
            RawDraftAction(
                4,
                "Click the 'CoreInput' pane in Rechercher.",
                RecordedEventKind.MOUSE_CLICK,
                process_name="SearchHost.exe",
                window_title="Rechercher",
                executable_path=search,
                element=UIElementInfo(
                    control_type="Pane",
                    name="CoreInput",
                    class_name="Windows.UI.Core.CoreComponentInputSource",
                ),
            ),
            RawDraftAction(
                5,
                "A Notepad.exe window opened: Bloc-notes.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
                executable_path=notepad,
            ),
            RawDraftAction(
                6,
                "Switch to the 'Bloc-notes' window.",
                RecordedEventKind.WINDOW_FOCUS,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
            ),
            RawDraftAction(
                7,
                f"The Notepad.exe window title changed to: *{title}.",
                RecordedEventKind.WINDOW_TITLE_CHANGED,
                process_name="Notepad.exe",
                window_title=f"*{title}",
                executable_path=notepad,
            ),
            RawDraftAction(
                8,
                f"Switch to the '*{title}' window.",
                RecordedEventKind.WINDOW_FOCUS,
                process_name="Notepad.exe",
                window_title=f"*{title}",
            ),
            RawDraftAction(
                9,
                f"Text input in *{title}: 'hello'.",
                RecordedEventKind.TEXT_INPUT,
                process_name="Notepad.exe",
                window_title=f"*{title}",
                executable_path=notepad,
                element=UIElementInfo(
                    control_type="Document",
                    name="\u00c9diteur de texte",
                    class_name="RichEditD2DPT",
                ),
                text="hello",
            ),
            RawDraftAction(
                10,
                f"The Notepad.exe window closed: *{title}.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="Notepad.exe",
                window_title=f"*{title}",
                executable_path=notepad,
            ),
            RawDraftAction(
                11,
                f"Click the 'Fermer' button in *{title}.",
                RecordedEventKind.MOUSE_CLICK,
                process_name="Notepad.exe",
                window_title=f"*{title}",
                executable_path=notepad,
                element=UIElementInfo(control_type="Button", name="Fermer"),
            ),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [(step.kind, step.name) for step in proposal.workflow.steps] == [
        (StepKind.LAUNCH_APPLICATION, "Open Notepad"),
        (StepKind.TYPE_TEXT, "Type in \u00c9diteur de texte"),
        (StepKind.CLOSE_APPLICATION, "Close Notepad"),
    ]
    type_target = json.loads(proposal.workflow.steps[1].target)
    assert type_target["window"] == {"title": f"*{title}"}
    assert type_target["element"] == {
        "control_type": "Document",
        "class_name": "RichEditD2DPT",
        "name": "\u00c9diteur de texte",
    }
    assert type_target["text"] == "hello"
    assert json.loads(proposal.workflow.steps[2].target) == {"executable": notepad}


def test_slow_typing_chunks_merge_into_one_type_step_with_first_title() -> None:
    """Owner's 2026-12-23 Notepad recording: slow typing split 'hello im alive'.

    The draft had four TYPE_TEXT steps (he / llo / space / im alive) whose
    window titles changed with every chunk, so replay replaced the field per
    chunk and failed on the later titles. Adjacent chunks on the same control
    and app must become one step with the title before typing.
    """
    notepad = (
        r"C:\Program Files\WindowsApps\Microsoft.WindowsNotepad_11.2609.11.0"
        r"_x64__8wekyb3d8bbwe\Notepad\Notepad.exe"
    )
    doc = UIElementInfo(
        control_type="Document",
        name="\u00c9diteur de texte",
        class_name="RichEditD2DPT",
    )
    title = "Sans titre \u2013 Bloc-notes"

    def action(
        sequence: int,
        kind: RecordedEventKind,
        window_title: str,
        *,
        text: str | None = None,
    ) -> RawDraftAction:
        return RawDraftAction(
            sequence,
            "observed",
            kind,
            process_name="Notepad.exe",
            window_title=window_title,
            executable_path=notepad,
            element=doc if kind is RecordedEventKind.TEXT_INPUT else None,
            text=text,
        )

    draft = _draft(
        (
            action(1, RecordedEventKind.WINDOW_OPEN, title),
            action(2, RecordedEventKind.WINDOW_FOCUS, title),
            action(3, RecordedEventKind.TEXT_INPUT, title, text="he"),
            action(4, RecordedEventKind.WINDOW_TITLE_CHANGED, "*he \u2013 Bloc-notes"),
            action(5, RecordedEventKind.TEXT_INPUT, "*he \u2013 Bloc-notes", text="llo"),
            action(6, RecordedEventKind.TEXT_INPUT, "*hello \u2013 Bloc-notes", text=" "),
            action(7, RecordedEventKind.TEXT_INPUT, "*hello \u2013 Bloc-notes", text="im alive"),
            action(8, RecordedEventKind.WINDOW_CLOSE, "*hello im alive \u2013 Bloc-notes"),
        )
    )

    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    assert [(step.kind, step.name) for step in proposal.workflow.steps] == [
        (StepKind.LAUNCH_APPLICATION, "Open Notepad"),
        (StepKind.TYPE_TEXT, "Type in \u00c9diteur de texte"),
        (StepKind.CLOSE_APPLICATION, "Close Notepad"),
    ]
    type_target = json.loads(proposal.workflow.steps[1].target)
    assert type_target["window"] == {"title": title}
    assert type_target["text"] == "hello im alive"
