"""User 1 harness: a second application (Calculator: 7 + 8 = 15, then close).

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_second_app.py --fake

Fake mode proves only the harness wiring and carries ``acceptance_claim:
false``. The real run must wait for G4; no app-specific code belongs in the
product, and none belongs in this harness either.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import run_harness  # noqa: E402

from engine.resolve.models import SafetyClass  # noqa: E402
from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402

SCRIPT_NAME = "accept_second_app"
GATE = "G4"
WINDOW = {"title": "Calculator"}
DISPLAY = {"window": WINDOW, "element": {"class_name": "Text", "control_type": "Text"}}


def workflow(scratch: Path, fake: bool) -> Workflow:
    """A generic button sequence; no Calculator-specific engine code."""
    del scratch  # the run uses only the scratch data directory, no document
    executable = str(Path(sys.executable).resolve()) if fake else "C:\\Windows\\System32\\calc.exe"
    # Every mutating step declares REVERSIBLE: in fake mode this harness
    # simulates an already-approved ordinary sequence; it never touches a
    # real desktop.
    return Workflow(
        "accept-second-app",
        "Second application: calculate 7 + 8",
        (
            WorkflowStep(
                "launch",
                "Open Calculator",
                StepKind.LAUNCH_APPLICATION,
                "Calculator opened.",
                target=json.dumps({"executable": executable}),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "seven",
                "Press 7",
                StepKind.CLICK_UI_ELEMENT,
                "7 was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Seven"}}),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "plus",
                "Press +",
                StepKind.CLICK_UI_ELEMENT,
                "+ was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Plus"}}),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "eight",
                "Press 8",
                StepKind.CLICK_UI_ELEMENT,
                "8 was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Eight"}}),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "equals",
                "Press =",
                StepKind.CLICK_UI_ELEMENT,
                "= was pressed.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Equals"}}),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "verify",
                "Read the result",
                StepKind.INSPECT_UI_ELEMENT,
                "The result was read.",
                target=json.dumps(DISPLAY),
            ),
            WorkflowStep(
                "close",
                "Close Calculator",
                StepKind.CLOSE_APPLICATION,
                "Calculator was closed.",
                target=json.dumps({"executable": executable}),
                safety=SafetyClass.REVERSIBLE,
            ),
        ),
    )


def main(argv: list[str] | None = None) -> int:
    return run_harness(SCRIPT_NAME, GATE, list(sys.argv[1:] if argv is None else argv), workflow)


if __name__ == "__main__":
    raise SystemExit(main())
