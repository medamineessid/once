"""Safety and security layer: gates, redaction, allowlists and containment."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from ai.models import AnalysisRequest
from controller.cloud_consent import analyze_with_consent, configured_cloud_provider
from controller.service import WorkflowService
from engine.acceptance import AcceptanceCase
from engine.desktop import (
    DesktopApproval,
    approve_desktop_workflow,
    is_desktop_approval,
    workflow_for_desktop_execution,
)
from engine.errors import ExecutionError, WorkflowValidationError
from engine.verifier import AcceptanceVerifier, AllowlistedCommand
from engine.workflow import StepKind, Workflow, WorkflowStatus, WorkflowStep
from recorder.drafts import RawDraft


class _RecordingDesktopActions:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def type_text(self, _target_json: str) -> object:
        self.calls.append("TYPE_TEXT")
        raise AssertionError("unapproved desktop mutation reached the provider")


def _type_workflow() -> Workflow:
    target = json.dumps(
        {
            "window": {"title": "Safety probe", "class_name": "SafetyWindow"},
            "element": {"automation_id": "name", "control_type": "Edit"},
            "text": "must not be typed",
        }
    )
    return Workflow(
        "safety-type",
        "Safety type probe",
        (
            WorkflowStep(
                "type",
                "Type into a window",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=target,
            ),
        ),
    )


def test_unapproved_mutating_desktop_workflow_is_refused_before_any_action() -> None:
    actions = _RecordingDesktopActions()
    service = WorkflowService(desktop_actions=actions)
    progress: list[str] = []

    with pytest.raises(WorkflowValidationError, match="approval"):
        service.run_workflow(
            _type_workflow(),
            progress_callback=lambda result: progress.append(result.step_id),
        )

    assert actions.calls == []
    assert progress == []


def test_desktop_approval_is_gate_issued_and_not_transferable(tmp_path: Path) -> None:
    target = tmp_path / "allowed.txt"
    target.write_text("present", encoding="utf-8")
    workflow = Workflow(
        "approval-contract",
        "Approval contract",
        (
            WorkflowStep(
                "inspect",
                "Inspect path",
                StepKind.VERIFY_PATH_EXISTS,
                "Path exists.",
                str(target),
            ),
        ),
    )

    with pytest.raises(TypeError):
        DesktopApproval(workflow, datetime.now(UTC))

    approval = approve_desktop_workflow(workflow)
    assert is_desktop_approval(approval) is True
    assert workflow_for_desktop_execution(approval) == workflow
    with pytest.raises(TypeError):
        approval.__copy__()
    with pytest.raises(TypeError):
        approval.__deepcopy__({})

    forged = object.__new__(DesktopApproval)
    object.__setattr__(forged, "workflow", workflow)
    object.__setattr__(forged, "approved_at", datetime.now(UTC))
    object.__setattr__(forged, "_token", object())
    assert is_desktop_approval(forged) is False
    with pytest.raises(WorkflowValidationError, match="approval"):
        WorkflowService().run_desktop_approved(forged)


def test_run_rejects_paths_outside_the_authorized_root(tmp_path: Path) -> None:
    allowed_root = tmp_path / "allowed"
    allowed_root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("private", encoding="utf-8")
    workflow = Workflow(
        "containment",
        "Containment",
        (
            WorkflowStep(
                "outside",
                "Inspect outside",
                StepKind.VERIFY_PATH_EXISTS,
                "Exists.",
                str(outside),
            ),
        ),
    )

    run = WorkflowService().run_workflow(workflow, allowed_root=allowed_root)

    assert run.status is WorkflowStatus.FAILED
    assert "authorized folder" in run.results[0].message


def test_cloud_analysis_fails_closed_without_configured_provider() -> None:
    assert configured_cloud_provider(key_lookup=lambda _name: False) is None
    assert configured_cloud_provider(provider="unknown", key_lookup=lambda _name: True) is None

    class RefusingService:
        def __init__(self) -> None:
            self.calls: list[bool] = []

        def analyze_recording(
            self, request: AnalysisRequest, *, allow_cloud: bool = False
        ) -> object:
            self.calls.append(allow_cloud)
            return "local-draft"

    service = RefusingService()
    asked: list[tuple[str, str]] = []

    def ask(provider: str, endpoint: str) -> bool:
        asked.append((provider, endpoint))
        return True

    result = analyze_with_consent(
        AnalysisRequest(RawDraft("safety-request", ())),
        service,  # type: ignore[arg-type]
        setup=None,
        ask=ask,
    )

    assert result == "local-draft"
    assert service.calls == [False]
    assert asked == []


def test_acceptance_verifier_evidence_redacts_secret_and_email(tmp_path: Path) -> None:
    script = tmp_path / "extractor.py"
    script.write_text(
        "import json, pathlib, sys\n"
        "mode = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')\n"
        "if mode == 'secret':\n"
        "    print(json.dumps({'status': 'ok', "
        "'note': 'api_key=s3cr3t-value alice@example.com'}))\n",
        encoding="utf-8",
    )
    input_file = tmp_path / "secret.txt"
    input_file.write_text("secret", encoding="utf-8")
    case = AcceptanceCase.from_dict(
        {
            "case_id": "secret",
            "input_file": str(input_file),
            "expected": {
                "status": {"value": "ok", "mode": "exact", "required": True},
                "note": {
                    "value": "api_key=s3cr3t-value alice@example.com",
                    "mode": "exact",
                    "required": True,
                },
            },
        }
    )
    verifier = AcceptanceVerifier(
        AllowlistedCommand((sys.executable, str(script), "{input}"), 10.0)
    )

    bundle = verifier.verify((case,))
    encoded = bundle.to_json() + bundle.to_markdown()

    assert bundle.passed is True
    assert "s3cr3t-value" not in encoded
    assert "alice@example.com" not in encoded
    assert "[REDACTED_SECRET]" in encoded
    assert "[REDACTED_EMAIL]" in encoded


def test_allowlisted_command_rejects_shell_style_and_unbounded_requests() -> None:
    with pytest.raises(ExecutionError, match="non-empty"):
        AllowlistedCommand(("{input}", ""))
    with pytest.raises(ExecutionError, match="exactly one"):
        AllowlistedCommand((sys.executable, "script.py"))
    with pytest.raises(ExecutionError, match="exactly one"):
        AllowlistedCommand((sys.executable, "{input}", "{input}"))
    with pytest.raises(ExecutionError, match="between"):
        AllowlistedCommand((sys.executable, "{input}"), timeout_seconds=0)
    with pytest.raises(ExecutionError, match="between"):
        AllowlistedCommand((sys.executable, "{input}"), timeout_seconds=301)
