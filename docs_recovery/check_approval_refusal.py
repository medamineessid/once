"""Read-only probe: does an action that needs approval get refused without it?

Run from the repository root:
    ./.venv/Scripts/python.exe docs_recovery/check_approval_refusal.py

Writes nothing except its own stdout; the temporary app-data folder is created
under docs_recovery/_probe_data (untracked) and removed at the end.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from controller.service import WorkflowService  # noqa: E402
from engine.desktop import approve_desktop_workflow  # noqa: E402
from engine.errors import WorkflowValidationError  # noqa: E402
from engine.workflow import (  # noqa: E402
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowStep,
)

WINDOW = {"title": "Once probe", "class_name": "ProbeWindowClass"}
TYPE_TARGET = {
    "window": WINDOW,
    "element": {"class_name": "ProbeEditClass", "control_type": "Edit"},
    "text": "probe",
}


class RecordingDesktop:
    """Minimal DesktopActions implementation that records calls."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def launch_application(self, target_json: str) -> StepResult:
        self.calls.append("LAUNCH_APPLICATION")
        return StepResult("launch", StepStatus.SUCCEEDED, "launched")

    def close_application(self, target_json: str) -> StepResult:
        self.calls.append("CLOSE_APPLICATION")
        return StepResult("close", StepStatus.SUCCEEDED, "closed")

    def wait_window(self, target_json: str, timeout_seconds: float) -> StepResult:
        self.calls.append("WAIT_WINDOW")
        return StepResult("wait", StepStatus.SUCCEEDED, "found")

    def click_element(self, target_json: str) -> StepResult:
        self.calls.append("CLICK_UI_ELEMENT")
        return StepResult("click", StepStatus.SUCCEEDED, "clicked")

    def type_text(self, target_json: str) -> StepResult:
        self.calls.append("TYPE_TEXT")
        return StepResult("type", StepStatus.SUCCEEDED, "typed")

    def press_shortcut(self, target_json: str) -> StepResult:
        self.calls.append("PRESS_SHORTCUT")
        return StepResult("press", StepStatus.SUCCEEDED, "pressed")


def typed_workflow() -> Workflow:
    step = WorkflowStep(
        "type",
        "Type",
        StepKind.TYPE_TEXT,
        "Text entered.",
        target=json.dumps(TYPE_TARGET),
    )
    return Workflow("probe-desktop-flow", "Probe desktop flow", (step,))


def make_service(data: Path, desktop: RecordingDesktop) -> WorkflowService:
    return WorkflowService(
        history=None,
        workflow_directory=data / "workflows",
        desktop_actions=desktop,
        window_inspector=lambda target_json: ("title=probe",),
        ui_element_inspector=lambda target_json: ("automation_id=probe",),
        browser_actions=object(),
        kill_switch=object(),
    )


def attempt(label: str, call) -> None:
    try:
        call()
    except WorkflowValidationError as error:
        print(f"REFUSED  {label}: {error}")
    except Exception as error:  # noqa: BLE001 - probe reports the real type
        print(f"OTHER    {label}: {type(error).__name__}: {error}")
    else:
        print(f"ACCEPTED {label}: NO REFUSAL")


def main() -> int:
    data = Path(__file__).resolve().parent / "_probe_data"
    if data.exists():
        shutil.rmtree(data)
    data.mkdir(parents=True)
    desktop = RecordingDesktop()
    service = make_service(data, desktop)
    workflow = typed_workflow()

    print("== 1. Preview under the read-only policy ==")
    preview = service.preview_replay(workflow)
    print(f"read-only preview executable={preview.executable}")
    for line in preview.steps:
        print(f"  {line}")

    print("\n== 2. Bare workflow passed where a DesktopApproval is required ==")
    attempt("run_desktop_approved(Workflow)", lambda: service.run_desktop_approved(workflow))

    print("\n== 3. Same-shaped forged approval object ==")

    class ForgedApproval:
        def __init__(self, inner: Workflow) -> None:
            self.workflow = inner
            self.approved_at = None

    attempt(
        "run_desktop_approved(ForgedApproval)",
        lambda: service.run_desktop_approved(ForgedApproval(workflow)),
    )

    print("\n== 4. Unapproved proposal where ApprovedProposal is required ==")
    attempt("save_approved(Workflow)", lambda: service.save_approved(workflow))
    attempt("run_approved(Workflow)", lambda: service.run_approved(workflow))

    print("\n== 5. Unapproved change where ApprovedChange is required ==")
    attempt("apply_agent_change(object)", lambda: service.apply_agent_change(object()))

    print("\n== 6. Positive control: the gate produces an approval, then it runs ==")
    approval = approve_desktop_workflow(workflow)
    print(f"approve_desktop_workflow -> {type(approval).__name__}")
    run = service.run_desktop_approved(approval)
    print(f"approved run status={run.status.value} desktop calls={desktop.calls}")

    service.close_browser_sessions()
    shutil.rmtree(data, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
