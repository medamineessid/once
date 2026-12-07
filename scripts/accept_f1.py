"""User 1 harness: F1 action vocabulary on a real scratch Notepad session.

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_f1.py --fake

The pilot contract (PILOT_PLAN.md section 5.2) names five step kinds. The
engine and the desktop provider must both expose every one before this harness
can make a claim; otherwise it reports ``NOT_READY`` with the missing names
instead of building a workflow the validator would reject. A fake run never
claims a real desktop acceptance.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import missing_kinds, run_harness  # noqa: E402

from engine.resolve.models import SafetyClass  # noqa: E402
from engine.workflow import DesktopActions, StepKind, Workflow, WorkflowStep  # noqa: E402

SCRIPT_NAME = "accept_f1"
GATE = "G2"
REQUIRED_KINDS = (
    "CLICK_UI_ELEMENT",
    "DOUBLE_CLICK_UI_ELEMENT",
    "RIGHT_CLICK_UI_ELEMENT",
    "SCROLL_UI_ELEMENT",
    "PRESS_KEYS",
    "FOCUS_WINDOW",
    "TYPE_TEXT",
    "PRESS_SHORTCUT",
    "CLOSE_APPLICATION",
)
WINDOW = {"title": "Untitled - Notepad"}
EDIT = {"window": WINDOW, "element": {"class_name": "Edit", "control_type": "Edit"}}
#: Execution methods the desktop provider must expose before this harness may
#: claim readiness. The step kinds alone are not a working capability.
REQUIRED_PROVIDER_METHODS = (
    "focus_window",
    "double_click_element",
    "right_click_element",
    "scroll_element",
    "press_keys",
)


def missing_execution() -> list[str]:
    """Provider methods that still have no desktop implementation."""
    return [name for name in REQUIRED_PROVIDER_METHODS if not hasattr(DesktopActions, name)]


def workflow(scratch: Path, fake: bool) -> Workflow:
    """The F1 sequence, built only once every contracted kind exists.

    Every step declares its safety class explicitly, matching the classifier
    table (focus/scroll read-only; the rest reversible, including the close
    after the save step): an undeclared class derives DESTRUCTIVE and the
    deterministic safety gate correctly refuses it.
    """
    executable = str(Path(sys.executable).resolve()) if fake else r"C:\Windows\System32\notepad.exe"
    steps = (
        WorkflowStep(
            "focus",
            "Focus Notepad",
            StepKind.FOCUS_WINDOW,
            "Notepad was focused.",
            target=json.dumps(WINDOW),
            safety=SafetyClass.READ_ONLY,
        ),
        WorkflowStep(
            "click",
            "Click in the editor",
            StepKind.CLICK_UI_ELEMENT,
            "The editor was clicked.",
            target=json.dumps(EDIT),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "double",
            "Select a word",
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            "The word was selected.",
            target=json.dumps(EDIT),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "right",
            "Open the context menu",
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            "The context menu was opened.",
            target=json.dumps(EDIT),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "scroll",
            "Scroll the editor",
            StepKind.SCROLL_UI_ELEMENT,
            "The editor was scrolled.",
            target=json.dumps({**EDIT, "direction": "down", "notches": 3}),
            safety=SafetyClass.READ_ONLY,
        ),
        WorkflowStep(
            "keys",
            "Move to the end",
            StepKind.PRESS_KEYS,
            "The keys were pressed.",
            target=json.dumps({"window": WINDOW, "keys": "ctrl+end"}),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "type",
            "Type a sentence",
            StepKind.TYPE_TEXT,
            "The sentence was typed.",
            target=json.dumps({**EDIT, "text": "Once F1 check"}),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "save",
            "Save to the scratch folder",
            StepKind.PRESS_SHORTCUT,
            "The save shortcut was sent.",
            target=json.dumps({"window": WINDOW, "keys": "ctrl+s"}),
            safety=SafetyClass.REVERSIBLE,
        ),
        WorkflowStep(
            "close",
            "Close Notepad",
            StepKind.CLOSE_APPLICATION,
            "Notepad was closed.",
            target=json.dumps({"executable": executable}),
            safety=SafetyClass.REVERSIBLE,
        ),
    )
    return Workflow("accept-f1", "Notepad F1 actions", steps)


def missing_capabilities() -> list[str]:
    """Everything the F1 harness needs before it can make a real claim."""
    return missing_kinds(REQUIRED_KINDS) + missing_execution()


def main(argv: list[str] | None = None) -> int:
    return run_harness(
        SCRIPT_NAME,
        GATE,
        list(sys.argv[1:] if argv is None else argv),
        workflow,
        absent=missing_capabilities,
        absent_reason="Required capabilities not implemented yet: ",
    )


if __name__ == "__main__":
    raise SystemExit(main())
