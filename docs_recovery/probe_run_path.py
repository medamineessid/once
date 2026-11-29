"""Probe the ui/workers.py else-branch: service.run_workflow with no adapters.

Run from the repository root:
    ./.venv/Scripts/python.exe docs_recovery/probe_run_path.py

Writes only stdout and a temporary folder under docs_recovery/_probe_path_data.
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
from engine.errors import ExecutionError  # noqa: E402
from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402

WINDOW = {"title": "Once probe", "class_name": "ProbeWindowClass"}
TYPE_TARGET = {
    "window": WINDOW,
    "element": {"class_name": "ProbeEditClass", "control_type": "Edit"},
    "text": "probe",
}


def desktop_workflow() -> Workflow:
    return Workflow(
        "probe-desktop",
        "Probe desktop",
        (
            WorkflowStep(
                "type",
                "Type",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=json.dumps(TYPE_TARGET),
            ),
        ),
    )


def path_workflow(target: Path) -> Workflow:
    return Workflow(
        "probe-path",
        "Probe path",
        (
            WorkflowStep(
                "inspect",
                "Inspect",
                StepKind.INSPECT_PATH,
                "Path inspected.",
                target=str(target),
            ),
        ),
    )


def show(label: str, run) -> None:
    result = run.results[0]
    print(f"{label}: run={run.status.value} step={result.status.value} message={result.message}")


def main() -> int:
    data = Path(__file__).resolve().parent / "_probe_path_data"
    if data.exists():
        shutil.rmtree(data)
    data.mkdir(parents=True)
    target = data / "sample.txt"
    target.write_text("hello", encoding="utf-8")
    service = WorkflowService(
        history=None,
        workflow_directory=data / "workflows",
        desktop_actions=object(),
        browser_actions=object(),
        window_inspector=lambda target_json: (),
        ui_element_inspector=lambda target_json: (),
        kill_switch=object(),
    )

    print("== service.run_workflow (what ui/workers.py:176 calls) ==")
    show("TYPE_TEXT, no adapters", service.run_workflow(desktop_workflow()))
    show("INSPECT_PATH, no allowed_root", service.run_workflow(path_workflow(target)))
    show(
        "INSPECT_PATH, allowed_root supplied directly",
        service.run_workflow(path_workflow(target), allowed_root=data),
    )

    print("\n== service.run_replay (the policy-gated path the worker skips) ==")
    try:
        service.run_replay(desktop_workflow(), allowed_root=data)
    except ExecutionError as error:
        print(f"TYPE_TEXT through run_replay: REFUSED: {error}")
    else:
        print("TYPE_TEXT through run_replay: ACCEPTED (unexpected)")

    service.close_browser_sessions()
    shutil.rmtree(data, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
