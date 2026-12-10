"""Shared plumbing for User 1's acceptance harness scripts.

Every harness writes only to a scratch folder, prints one JSON report, and
exits 0 only for its own PASS verdict. ``--fake`` injects inert adapters so the
harness logic can be proved on any machine; a fake report always carries
``acceptance_claim: false`` and must never be presented as a real desktop run.
"""

from __future__ import annotations

import json
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from controller.service import WorkflowService  # noqa: E402
from engine.desktop import approve_desktop_workflow  # noqa: E402
from engine.workflow import StepKind, StepResult, StepStatus, Workflow, WorkflowRun  # noqa: E402
from storage.database import connect  # noqa: E402
from storage.history import ExecutionHistory  # noqa: E402

DEFAULT_SCRATCH = REPO / "tmp" / "accept"


def explicit_data_dir(args: list[str]) -> Path | None:
    """Return a usable --data-dir value, or None for absent/malformed input."""
    if "--data-dir" not in args:
        return None
    index = args.index("--data-dir")
    if index + 1 >= len(args):
        return None
    value = args[index + 1]
    if not value or value.startswith("-"):
        return None
    return Path(value)


def scratch_dir(script: str, root: Path | None = None) -> Path:
    """Create a fresh scratch folder for one harness run."""
    parent = root or DEFAULT_SCRATCH
    parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f"{script}-", dir=parent))


def _scratch_root(args: list[str]) -> Path | None:
    """Return an explicit --scratch-root value, or None for absent/malformed input."""
    if "--scratch-root" not in args:
        return None
    index = args.index("--scratch-root")
    if index + 1 >= len(args):
        return None
    return Path(args[index + 1])


class FakeDesktopActions:
    """Inert desktop provider: records calls, reports scripted success."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def _record(self, kind: str, target_json: str, message: str) -> StepResult:
        self.calls.append((kind, target_json))
        return StepResult("", StepStatus.SUCCEEDED, f"Fake {kind}: {message}")

    def launch_application(self, target_json: str) -> StepResult:
        return self._record("LAUNCH_APPLICATION", target_json, "application launched")

    def close_application(self, target_json: str) -> StepResult:
        return self._record("CLOSE_APPLICATION", target_json, "application closed")

    def wait_window(self, target_json: str, _timeout_seconds: float) -> StepResult:
        return self._record("WAIT_WINDOW", target_json, "window found")

    def click_element(self, target_json: str) -> StepResult:
        return self._record("CLICK_UI_ELEMENT", target_json, "element clicked")

    def double_click_element(self, target_json: str) -> StepResult:
        return self._record("DOUBLE_CLICK_UI_ELEMENT", target_json, "element double-clicked")

    def right_click_element(self, target_json: str) -> StepResult:
        return self._record("RIGHT_CLICK_UI_ELEMENT", target_json, "element right-clicked")

    def scroll_element(self, target_json: str) -> StepResult:
        return self._record("SCROLL_UI_ELEMENT", target_json, "element scrolled")

    def type_text(self, target_json: str) -> StepResult:
        return self._record("TYPE_TEXT", target_json, "text entered")

    def press_shortcut(self, target_json: str) -> StepResult:
        return self._record("PRESS_SHORTCUT", target_json, "shortcut sent")

    def press_keys(self, target_json: str) -> StepResult:
        return self._record("PRESS_KEYS", target_json, "keys sent")

    def focus_window(self, target_json: str) -> StepResult:
        return self._record("FOCUS_WINDOW", target_json, "window focused")

    def close_launched_applications(self) -> list[str]:
        return []


def fake_inspector(target_json: str) -> tuple[str, ...]:
    """A read-only inspector that finds nothing and changes nothing."""
    return ()


def build_service(data_dir: Path, fake: bool) -> WorkflowService:
    """Build the same persisted service, with inert adapters in fake mode."""
    if not fake:
        return WorkflowService.for_app_data(data_dir)
    workflows = data_dir / "workflows"
    workflows.mkdir(parents=True, exist_ok=True)
    connection = connect(data_dir / "once.db")
    return WorkflowService(
        history=ExecutionHistory(connection),
        workflow_directory=workflows,
        window_inspector=fake_inspector,
        ui_element_inspector=fake_inspector,
        desktop_actions=FakeDesktopActions(),
        browser_actions=object(),
        kill_switch=object(),
    )


def run_approved(service: WorkflowService, workflow: Workflow) -> dict[str, Any]:
    """Approve the exact workflow, run it, and serialize its observable steps."""
    approval = approve_desktop_workflow(workflow, allow_observations=True)
    run: WorkflowRun = service.run_desktop_approved(approval)
    return {
        "status": run.status.value,
        "steps": [
            {
                "step_id": result.step_id,
                "kind": next(
                    (step.kind.value for step in workflow.steps if step.step_id == result.step_id),
                    "",
                ),
                "status": result.status.value,
                "message": result.message,
            }
            for result in run.results
        ],
    }


def build_report(
    script: str,
    mode: str,
    data_dir: Path,
    gate: str,
    *,
    status: str,
    reason: str | None = None,
    run: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the one JSON object every harness prints."""
    report: dict[str, Any] = {
        "script": script,
        "mode": mode,
        "data_dir": str(data_dir),
        "gate": gate,
        "acceptance_claim": False,
        "status": status,
        "reason": reason,
    }
    if run is not None:
        report["run"] = run
    return report


def emit(report: dict[str, Any]) -> int:
    """Print the report once and return the process exit code."""
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


def missing_kinds(names: tuple[str, ...]) -> list[str]:
    """Report contract kinds the current engine does not implement yet."""
    available = {kind.value for kind in StepKind}
    return [name for name in names if name not in available]


def run_harness(
    script: str,
    gate: str,
    args: list[str],
    workflow: Callable[[Path, bool], Workflow],
    *,
    absent: Callable[[], list[str]] | None = None,
    absent_reason: str = "Required capabilities not implemented yet: ",
    launch: Callable[[Path, bool], tuple[Workflow, Callable[[], None]]] | None = None,
    flow: Callable[[Path, bool], dict[str, Any]] | None = None,
) -> int:
    """Run one harness end to end and return its process exit code.

    ``absent`` names contract features that do not exist yet; when it returns
    anything, the harness reports ``NOT_READY`` instead of building a workflow
    the validator would reject. ``launch`` optionally owns the run's process
    (only for harnesses that start their own external application); it returns
    the workflow and a cleanup callable the harness must run before exiting.
    ``flow`` replaces the single approved run with a harness-owned sequence;
    it returns the same ``run`` payload and must set its own ``status``.
    Any failure becomes a report, never a traceback.
    """
    fake = "--fake" in args
    mode = "fake" if fake else "real"
    data_dir = explicit_data_dir(args) or scratch_dir(script, _scratch_root(args))

    missing = absent() if absent is not None else []
    if missing:
        return emit(
            build_report(
                script,
                mode,
                data_dir,
                gate,
                status="NOT_READY",
                reason=absent_reason + ", ".join(missing),
            )
        )

    if launch is None:
        workflow_object = workflow(data_dir, fake)
        cleanup: Callable[[], None] | None = None
    else:
        workflow_object, cleanup = launch(data_dir, fake)

    status = "FAIL"
    reason: str | None = None
    run: dict[str, Any] | None = None
    try:
        if flow is not None:
            run = flow(data_dir, fake)
        else:
            service = build_service(data_dir, fake)
            run = run_approved(service, workflow_object)
            service.close()
        status = "PASS" if run["status"] == "SUCCEEDED" else "FAIL"
        if status == "FAIL":
            reason = f"The run ended as {run['status']}."
    except Exception as error:  # a failure must be a report, never a traceback
        status = "FAIL"
        reason = f"{type(error).__name__}: {error}"

    if cleanup is not None:
        cleanup()

    return emit(
        build_report(
            script,
            mode,
            data_dir,
            gate,
            status=status,
            reason=reason,
            run=run,
        )
    )
