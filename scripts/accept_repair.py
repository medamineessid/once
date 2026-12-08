"""User 1 harness: break a replay, pick the new control, retry from that step.

Run from the repository root:

    ./.venv/Scripts/python.exe scripts/accept_repair.py --fake

The repair gate (G3) needs a pick mode that reads without clicking, a saved
target, and a fresh approval for the retry. The harness reports ``NOT_READY``
with the capabilities this checkout is missing instead of pretending a repair
happened, and it checks the real homes of those contracts (``integrations``
and ``controller``), not a module path that never existed.

``--fake`` now drives the whole repair contract with inert adapters: one run
fails at the click, a target is saved, the updated workflow is approved through
the real gate, and the retry starts at that step. It still proves nothing about
a real pointer or a real control, so its report keeps
``acceptance_claim: false`` and G3 stays uncalled.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from accept_common import FakeDesktopActions, missing_kinds, run_harness  # noqa: E402

from controller.service import WorkflowService  # noqa: E402
from engine.desktop import approve_desktop_workflow  # noqa: E402
from engine.resolve.models import Clue, ClueKind, SafetyClass, Surface  # noqa: E402
from engine.workflow import (  # noqa: E402
    NOT_REPEATED_MESSAGE,
    StepDescriptor,
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowRun,
    WorkflowStep,
)
from storage.database import connect  # noqa: E402
from storage.history import ExecutionHistory  # noqa: E402
from storage.overrides import OverrideStore, RepairStore  # noqa: E402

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
    # An absolute path is required by the validator, and --scratch-root may be
    # relative, so resolve the scratch folder here rather than at every call.
    target = (scratch / SCRATCH_FILE).resolve()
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
                safety=SafetyClass.READ_ONLY,
            ),
            WorkflowStep(
                "click",
                "Open the scratch file",
                StepKind.CLICK_UI_ELEMENT,
                "The scratch file was opened.",
                target=json.dumps(
                    {
                        "window": WINDOW,
                        "element": {"name": SCRATCH_FILE, "control_type": "ListItem"},
                        "interaction": "invoke",
                    }
                ),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "verify",
                "Verify the scratch file",
                StepKind.VERIFY_PATH_EXISTS,
                "The scratch file exists.",
                target=str(target),
            ),
        ),
    )


class BrokenThenFixedDesktop(FakeDesktopActions):
    """Fails the click until the test flips the switch, like a changed control."""

    def __init__(self) -> None:
        super().__init__()
        self.click_fails = True

    def click_element(self, target_json: str) -> StepResult:
        if self.click_fails:
            self.calls.append(("CLICK_UI_ELEMENT", target_json))
            return StepResult("", StepStatus.FAILED, "The control could not be found.")
        return super().click_element(target_json)


def _observed_steps(run: WorkflowRun) -> list[dict[str, str]]:
    """Serialize exactly what the engine reported for one run."""
    return [
        {
            "step_id": result.step_id,
            "status": result.status.value,
            "message": result.message,
            "evidence": list(result.evidence),
        }
        for result in run.results
    ]


def fake_repair_flow(data_dir: Path, fake: bool) -> dict[str, object]:
    """Fail once, save a target, approve the updated workflow, retry that step."""
    data_dir = Path(data_dir).resolve()
    target = data_dir / SCRATCH_FILE
    target.write_text("scratch", encoding="utf-8")
    actions = BrokenThenFixedDesktop()
    connection = connect(data_dir / "once.db")
    service = WorkflowService(
        history=ExecutionHistory(connection),
        workflow_directory=data_dir / "workflows",
        desktop_actions=actions,
        window_inspector=lambda _target: ("title=File Explorer",),
        ui_element_inspector=lambda _target: ("automation_id=once-repair-target",),
        overrides=OverrideStore(connection),
        repairs=RepairStore(connection),
    )
    flow = workflow(data_dir, fake)
    first = service.run_desktop_approved(
        approve_desktop_workflow(flow, allow_observations=True), allowed_root=data_dir
    )
    descriptor = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(kind=ClueKind.NAME, value="once-repair-target", group="window"),),
    )
    override_id = service.save_override(flow, "click", descriptor)
    updated = service.repair_step(flow, "click", descriptor)
    actions.click_fails = False
    retry = service.retry_from_step(
        approve_desktop_workflow(updated, allow_observations=True),
        failed_run_id=first.run_id,
        step_id="click",
        override_id=override_id,
        allowed_root=data_dir,
    )
    repairs = service.list_repairs(flow.workflow_id)
    prior, repaired = retry.results[0], retry.results[1]
    contract_ok = (
        first.status.value == "FAILED"
        and prior.status is StepStatus.SKIPPED
        and prior.message == NOT_REPEATED_MESSAGE
        and repaired.status is StepStatus.SUCCEEDED
        and "override_applied=click" in repaired.evidence
        and len(repairs) == 1
    )
    report: dict[str, object] = {
        "status": ("SUCCEEDED" if contract_ok and retry.status.value == "SUCCEEDED" else "FAILED"),
        "steps": _observed_steps(retry),
        "repair": {
            "first_run_status": first.status.value,
            "prior_step_status": prior.status.value,
            "prior_step_message": prior.message,
            "override_saved": bool(override_id),
            "repairs_recorded": len(repairs),
            "real_pick": False,
            "real_click": False,
        },
    }
    service.close()
    connection.close()
    return report


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    return run_harness(
        SCRIPT_NAME,
        GATE,
        args,
        workflow,
        absent=required_capabilities,
        absent_reason="Repair capabilities not implemented yet: ",
        flow=fake_repair_flow if "--fake" in args else None,
    )


if __name__ == "__main__":
    raise SystemExit(main())
