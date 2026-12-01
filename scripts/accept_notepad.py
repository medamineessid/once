"""User 1 harness: Notepad F0 control (launch, type, save shortcut, close).

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_notepad.py --fake

``--fake`` proves the harness wiring with inert adapters and prints a report
with ``acceptance_claim: false``. Without it, a real desktop run is attempted;
schedule that only after its gate has been called.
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

SCRIPT_NAME = "accept_notepad"
GATE = "G2"
WINDOW = {"title": "Untitled - Notepad"}


def workflow(scratch: Path, fake: bool) -> Workflow:
    """The F0 sequence in the order a person would perform it."""
    del scratch  # all paths stay under the scratch data directory; no document is written here
    executable = (
        str(Path(sys.executable).resolve()) if fake else "C:\\Windows\\System32\\notepad.exe"
    )
    return Workflow(
        "accept-notepad-f0",
        "Notepad F0 control",
        (
            WorkflowStep(
                "launch",
                "Open Notepad",
                StepKind.LAUNCH_APPLICATION,
                "Notepad opened.",
                target=json.dumps({"executable": executable}),
            ),
            WorkflowStep(
                "type",
                "Type a sentence",
                StepKind.TYPE_TEXT,
                "The sentence was typed.",
                target=json.dumps(
                    {
                        "window": WINDOW,
                        "element": {"class_name": "Edit", "control_type": "Edit"},
                        "text": "Once F0 check",
                    }
                ),
            ),
            WorkflowStep(
                "save",
                "Save to the scratch folder",
                StepKind.PRESS_SHORTCUT,
                "The save shortcut was sent.",
                target=json.dumps({"window": WINDOW, "keys": "ctrl+s"}),
            ),
            WorkflowStep(
                "close",
                "Close Notepad",
                StepKind.CLOSE_APPLICATION,
                "Notepad was closed.",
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
    except Exception as error:  # a failure must be a report, never a traceback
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
