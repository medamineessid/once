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

from accept_common import (  # noqa: E402
    build_report,
    build_service,
    emit,
    explicit_data_dir,
    run_approved,
    scratch_dir,
)

from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402

SCRIPT_NAME = "accept_second_app"
GATE = "G4"
WINDOW = {"title": "Calculator"}
DISPLAY = {"window": WINDOW, "element": {"class_name": "Text", "control_type": "Text"}}


def workflow(scratch: Path, fake: bool) -> Workflow:
    """A generic button sequence; no Calculator-specific engine code."""
    del scratch  # the run uses only the scratch data directory, no document
    executable = str(Path(sys.executable).resolve()) if fake else "C:\\Windows\\System32\\calc.exe"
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
            ),
            WorkflowStep(
                "seven",
                "Press 7",
                StepKind.CLICK_UI_ELEMENT,
                "7 was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Seven"}}),
            ),
            WorkflowStep(
                "plus",
                "Press +",
                StepKind.CLICK_UI_ELEMENT,
                "+ was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Plus"}}),
            ),
            WorkflowStep(
                "eight",
                "Press 8",
                StepKind.CLICK_UI_ELEMENT,
                "8 was entered.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Eight"}}),
            ),
            WorkflowStep(
                "equals",
                "Press =",
                StepKind.CLICK_UI_ELEMENT,
                "= was pressed.",
                target=json.dumps({"window": WINDOW, "element": {"name": "Equals"}}),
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
            ),
        ),
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    fake = "--fake" in args
    mode = "fake" if fake else "real"
    root = Path(args[args.index("--scratch-root") + 1]) if "--scratch-root" in args else None
    data_dir = explicit_data_dir(args) or scratch_dir(SCRIPT_NAME, root)

    try:
        service = build_service(data_dir, fake)
        result = run_approved(service, workflow(data_dir, fake))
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
