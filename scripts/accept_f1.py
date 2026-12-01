"""User 1 harness: F1 action vocabulary on a real scratch Notepad session.

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_f1.py --fake

The pilot contract (PILOT_PLAN.md section 5.2) names five step kinds that are
not in the engine yet. Until they land, this harness reports ``NOT_READY``
with the missing names instead of building a workflow the validator would
reject. A fake run never claims a real desktop acceptance.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import missing_kinds, run_harness  # noqa: E402

from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402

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


def workflow(scratch: Path, fake: bool) -> Workflow:
    """The F1 sequence, built only once every contracted kind exists."""
    del scratch, fake  # no real document is written by this harness
    steps = (
        WorkflowStep(
            "focus",
            "Focus Notepad",
            StepKind.FOCUS_WINDOW,
            "Notepad was focused.",
            target=json.dumps(WINDOW),
        ),
        WorkflowStep(
            "click",
            "Click in the editor",
            StepKind.CLICK_UI_ELEMENT,
            "The editor was clicked.",
            target=json.dumps(EDIT),
        ),
        WorkflowStep(
            "double",
            "Select a word",
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            "The word was selected.",
            target=json.dumps(EDIT),
        ),
        WorkflowStep(
            "right",
            "Open the context menu",
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            "The context menu was opened.",
            target=json.dumps(EDIT),
        ),
        WorkflowStep(
            "scroll",
            "Scroll the editor",
            StepKind.SCROLL_UI_ELEMENT,
            "The editor was scrolled.",
            target=json.dumps({**EDIT, "direction": "DOWN"}),
        ),
        WorkflowStep(
            "keys",
            "Move to the end",
            StepKind.PRESS_KEYS,
            "The keys were pressed.",
            target=json.dumps({**EDIT, "keys": "ctrl+end"}),
        ),
        WorkflowStep(
            "type",
            "Type a sentence",
            StepKind.TYPE_TEXT,
            "The sentence was typed.",
            target=json.dumps({**EDIT, "text": "Once F1 check"}),
        ),
        WorkflowStep(
            "save",
            "Save to the scratch folder",
            StepKind.PRESS_SHORTCUT,
            "The save shortcut was sent.",
            target=json.dumps({**WINDOW, "keys": "ctrl+s"}),
        ),
        WorkflowStep(
            "close",
            "Close Notepad",
            StepKind.CLOSE_APPLICATION,
            "Notepad was closed.",
            target=json.dumps(WINDOW),
        ),
    )
    return Workflow("accept-f1", "Notepad F1 actions", steps)


def main(argv: list[str] | None = None) -> int:
    return run_harness(
        SCRIPT_NAME,
        GATE,
        list(sys.argv[1:] if argv is None else argv),
        workflow,
        absent=lambda: missing_kinds(REQUIRED_KINDS),
        absent_reason="Step kinds not implemented yet: ",
    )


if __name__ == "__main__":
    raise SystemExit(main())
