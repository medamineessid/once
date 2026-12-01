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

from accept_common import (  # noqa: E402
    build_report,
    build_service,
    emit,
    explicit_data_dir,
    missing_kinds,
    run_approved,
    scratch_dir,
)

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


def workflow(scratch: Path) -> Workflow:
    """The F1 sequence, built only once every contracted kind exists."""
    del scratch  # no real document is written by this harness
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
    args = list(sys.argv[1:] if argv is None else argv)
    fake = "--fake" in args
    mode = "fake" if fake else "real"
    root = Path(args[args.index("--scratch-root") + 1]) if "--scratch-root" in args else None
    data_dir = explicit_data_dir(args) or scratch_dir(SCRIPT_NAME, root)

    absent = missing_kinds(REQUIRED_KINDS)
    if absent:
        return emit(
            build_report(
                SCRIPT_NAME,
                mode,
                data_dir,
                GATE,
                status="NOT_READY",
                reason="Step kinds not implemented yet: " + ", ".join(absent),
            )
        )

    try:
        service = build_service(data_dir, fake)
        result = run_approved(service, workflow(data_dir))
        service.close()
    except Exception as error:
        return emit(
            build_report(
                SCRIPT_NAME,
                mode,
                data_dir,
                GATE,
                status="FAIL",
                reason=f"{type(error).__name__}: {error}",
            )
        )

    passed = result["status"] == "SUCCEEDED"
    return emit(
        build_report(
            SCRIPT_NAME,
            mode,
            data_dir,
            GATE,
            status="PASS" if passed else "FAIL",
            reason=None if passed else f"The run ended as {result['status']}.",
            run=result,
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
