"""User 1 harness: break a replay, pick the new control, retry from that step.

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_repair.py --fake

The repair gate (G3) needs a pick mode that reads without clicking, a saved
target, and a fresh approval for the retry. The harness reports ``NOT_READY``
with the capabilities this checkout is missing instead of pretending a repair
happened, and it checks the real homes of those contracts (``integrations``
and ``controller``), not a module path that never existed.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import missing_kinds, run_harness  # noqa: E402

from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402

SCRIPT_NAME = "accept_repair"
GATE = "G3"
WINDOW = {"title": "File Explorer"}
SCRATCH_FILE = "once-repair-target.txt"


def _controller_service() -> object | None:
    """Import the controller lazily so a missing dependency is a capability gap."""
    try:
        import controller.service as service_module
    except (ImportError, OSError, RuntimeError):
        return None
    return service_module


def required_capabilities() -> list[str]:
    """Capabilities the G3 repair flow cannot run without.

    Each probe names the module that actually owns the contract. The pick mode
    lives in ``integrations.pick_mode`` with its controller service in
    ``controller.pick``; the retry backend lives in the controller service.
    """
    absent = missing_kinds(("CLICK_UI_ELEMENT", "FOCUS_WINDOW", "VERIFY_PATH_EXISTS"))
    if importlib.util.find_spec("integrations.pick_mode") is None:
        absent.append("Ctrl+Alt+P pick mode (reads the element, never clicks it)")
    if importlib.util.find_spec("controller.pick") is None:
        absent.append("Panel-scoped pick service for the repair panel")
    if importlib.util.find_spec("ui.pages.repair") is None:
        absent.append("Repair panel that shows the failed step and the picked target")
    service_module = _controller_service()
    service_class = getattr(service_module, "WorkflowService", None)
    if not callable(getattr(service_class, "save_override", None)):
        absent.append("Saved target for the failed step")
    if not callable(getattr(service_class, "retry_from_step", None)):
        absent.append("Retry from the failed step behind a fresh approval")
    return absent


def workflow(scratch: Path, fake: bool) -> Workflow:
    """The flow used once G3 lands: focus, click, verify the scratch file."""
    del fake  # the flow does not depend on the adapter mode
    target = scratch / SCRATCH_FILE
    return Workflow(
        "accept-repair",
        "Repair after a renamed control",
        (
            WorkflowStep(
                "focus",
                "Focus File Explorer",
                StepKind.FOCUS_WINDOW,
                "File Explorer was focused.",
                target=json.dumps(WINDOW),
            ),
            WorkflowStep(
                "click",
                "Open the scratch file",
                StepKind.CLICK_UI_ELEMENT,
                "The scratch file was opened.",
                target=json.dumps({"window": WINDOW, "path": str(target)}),
            ),
            WorkflowStep(
                "verify",
                "Verify the scratch file",
                StepKind.VERIFY_PATH_EXISTS,
                "The scratch file exists.",
                target=json.dumps({"path": str(target)}),
            ),
        ),
    )


def main(argv: list[str] | None = None) -> int:
    return run_harness(
        SCRIPT_NAME,
        GATE,
        list(sys.argv[1:] if argv is None else argv),
        workflow,
        absent=required_capabilities,
        absent_reason="Repair capabilities not implemented yet: ",
    )


if __name__ == "__main__":
    raise SystemExit(main())
