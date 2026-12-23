"""User 1 harness: F1 action vocabulary on a real scratch application session.

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_f1.py --fake

The pilot contract (PILOT_PLAN.md section 5.2) names five step kinds. The
engine and the desktop provider must both expose every one before this harness
can make a claim; otherwise it reports ``NOT_READY`` with the missing names
instead of building a workflow the validator would reject. A fake run never
claims a real desktop acceptance.

Real runs launch the tour application themselves through the shared launch hook,
wait for the window, drive the five actions, and close only the process they
started. The harness never attaches to an application the user already has open,
and it never closes a window it did not start (see tasks/TASK-024.md).
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import missing_kinds, run_harness  # noqa: E402

from engine.resolve.models import SafetyClass  # noqa: E402
from engine.workflow import DesktopActions, StepKind, Workflow, WorkflowStep  # noqa: E402

SCRIPT_NAME = "accept_f1"
GATE = "G2"
#: Step kinds the F1 tour is expected to perform. Closing is deliberately not
#: a step kind here: the harness owns the process it started and cleans it up.
REQUIRED_KINDS = (
    "CLICK_UI_ELEMENT",
    "DOUBLE_CLICK_UI_ELEMENT",
    "RIGHT_CLICK_UI_ELEMENT",
    "SCROLL_UI_ELEMENT",
    "PRESS_KEYS",
    "FOCUS_WINDOW",
    "TYPE_TEXT",
    "PRESS_SHORTCUT",
)
#: Execution methods the desktop provider must expose before this harness may
#: claim readiness. The step kinds alone are not a working capability.
REQUIRED_PROVIDER_METHODS = (
    "focus_window",
    "double_click_element",
    "right_click_element",
    "scroll_element",
    "press_keys",
)

FAKE_WINDOW_TITLE = "F1FakeWindow"
#: Character Map on this machine: a classic, single-window, non-tabbed Win32
#: dialog. It has no user document to disturb and stable language-independent
#: automation ids (Select=103, Edit=104, grid Pane=108), measured on 2026-12-07.
TOUR_APP = r"C:\Windows\System32\charmap.exe"
TOUR_BUTTON_AUTOMATION_ID = "103"
TOUR_GRID_AUTOMATION_ID = "108"
TOUR_EDIT_AUTOMATION_ID = "104"


def missing_execution() -> list[str]:
    """Provider methods that still have no desktop implementation."""
    return [name for name in REQUIRED_PROVIDER_METHODS if not hasattr(DesktopActions, name)]


def missing_capabilities() -> list[str]:
    """Everything the F1 harness needs before it can make a real claim."""
    return missing_kinds(REQUIRED_KINDS) + missing_execution()


def _window_json(window_title: str) -> dict[str, object]:
    return {"title": window_title}


def _element_json(
    window_title: str, control_type: str, automation_id: str, class_name: str
) -> dict[str, object]:
    return {
        "window": _window_json(window_title),
        "element": {
            "class_name": class_name,
            "control_type": control_type,
            "automation_id": automation_id,
        },
    }


def _window(window_title: str) -> str:
    return json.dumps(_window_json(window_title))


def _element(window_title: str, control_type: str, automation_id: str, class_name: str) -> str:
    return json.dumps(_element_json(window_title, control_type, automation_id, class_name))


def workflow(scratch: Path, fake: bool, window_title: str = FAKE_WINDOW_TITLE) -> Workflow:
    """The F1 sequence, built only once every contracted kind exists.

    Every step declares its safety class explicitly, matching the classifier
    table (focus/scroll read-only; the rest reversible, including the shortcut):
    an undeclared class derives DESTRUCTIVE and the deterministic safety gate
    correctly refuses it.
    """
    steps = (
        WorkflowStep(
            "focus",
            "Focus the tour window",
            StepKind.FOCUS_WINDOW,
            "The tour window was focused.",
            target=_window(window_title),
            safety=SafetyClass.READ_ONLY,
        ),
        WorkflowStep(
            "click",
            "Click in the tour window",
            StepKind.CLICK_UI_ELEMENT,
            "The button was clicked.",
            target=_element(window_title, "Button", TOUR_BUTTON_AUTOMATION_ID, "Button"),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "double",
            "Select a value",
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            "The element was double-clicked.",
            target=_element(window_title, "Pane", TOUR_GRID_AUTOMATION_ID, "CharGridWClass"),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "right",
            "Open the context menu",
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            "The element was right-clicked.",
            target=_element(window_title, "Pane", TOUR_GRID_AUTOMATION_ID, "CharGridWClass"),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "scroll",
            "Scroll the tour window",
            StepKind.SCROLL_UI_ELEMENT,
            "The element was scrolled.",
            target=json.dumps(
                {
                    **_element_json(
                        window_title, "Pane", TOUR_GRID_AUTOMATION_ID, "CharGridWClass"
                    ),
                    "direction": "down",
                    "notches": 3,
                }
            ),
            safety=SafetyClass.READ_ONLY,
        ),
        WorkflowStep(
            "keys",
            "Move to the end",
            StepKind.PRESS_KEYS,
            "The keys were pressed.",
            target=json.dumps({"window": _window_json(window_title), "keys": "ctrl+end"}),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "type",
            "Type a sentence",
            StepKind.TYPE_TEXT,
            "The sentence was typed.",
            target=json.dumps(
                {
                    "window": _window_json(window_title),
                    "element": {
                        "class_name": "RICHEDIT50W",
                        "control_type": "Edit",
                        "automation_id": TOUR_EDIT_AUTOMATION_ID,
                    },
                    "text": "Once F1 check",
                }
            ),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "save",
            "Send a shortcut",
            StepKind.PRESS_SHORTCUT,
            "The shortcut was sent.",
            target=json.dumps({"window": _window_json(window_title), "keys": "ctrl+s"}),
            safety=SafetyClass.REVERSIBLE,
        ),
    )
    return Workflow("accept-f1", "Tour F1 actions", steps)


def _wait_for_tour_window(process_id: int) -> str:
    """Wait for the freshly launched tour window and return its title."""
    from pywinauto import Application

    deadline = time.monotonic() + 20
    while True:
        application = Application(backend="uia").connect(process=process_id, timeout=5)
        visible = [
            window
            for window in application.windows()
            if window.is_visible() and window.window_text()
        ]
        if visible:
            return str(visible[0].window_text())
        if time.monotonic() >= deadline:
            raise RuntimeError("The tour application window did not open in time.")
        time.sleep(0.5)


def _stop_process(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=10)


def launch(scratch: Path, fake: bool) -> tuple[Workflow, Callable[[], None]]:
    """Start the tour app for a real run; keep the process owned by the caller."""
    if fake:
        return workflow(scratch, True, window_title=FAKE_WINDOW_TITLE), lambda: None

    process = subprocess.Popen([TOUR_APP])  # noqa: S603 - the harness owns its argv
    try:
        window_title = _wait_for_tour_window(process.pid)
        return workflow(scratch, False, window_title=window_title), lambda: _stop_process(process)
    except BaseException:
        _stop_process(process)
        raise


def main(argv: list[str] | None = None) -> int:
    return run_harness(
        SCRIPT_NAME,
        GATE,
        list(sys.argv[1:] if argv is None else argv),
        workflow,
        absent=missing_capabilities,
        absent_reason="Required capabilities not implemented yet: ",
        launch=launch,
    )


if __name__ == "__main__":
    raise SystemExit(main())
