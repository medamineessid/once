"""Integration layer: controller boundaries, persistence and evidence flow."""

from __future__ import annotations

import json
from pathlib import Path

from ai.approval import approve_proposal
from ai.models import AnalysisRequest, ProviderDraft
from controller.approvals import ApplicationIdentity, DatabaseApplicationApprovalStore
from controller.cloud_consent import analyze_with_consent
from controller.service import WorkflowService
from engine.workflow import StepKind, Workflow, WorkflowStatus, WorkflowStep
from qa.evidence import build_evidence, write_evidence_json
from qa.models import Counts, FailureClass, RealDesktopStatus, Status
from qa.runner import latest_evidence_by_profile, write_summary
from recorder.drafts import RawDraft
from storage.database import connect
from storage.history import ExecutionHistory


def _workflow(target: Path | None = None) -> Workflow:
    if target is None:
        step = WorkflowStep("report", "Report", StepKind.REPORT, "Observed.")
    else:
        step = WorkflowStep(
            "verify",
            "Verify path",
            StepKind.VERIFY_PATH_EXISTS,
            "Path exists.",
            str(target),
        )
    return Workflow("integration", "Integration workflow", (step,))


def test_saved_workflow_and_execution_history_survive_database_reopen(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "history.db"
    connection = connect(database_path)
    service = WorkflowService(
        history=ExecutionHistory(connection),
        workflow_directory=tmp_path / "workflows",
    )
    path = service.save(_workflow())
    assert path.is_file()
    assert service.list_saved() == (path,)
    loaded = service.load(path)
    run = service.run_workflow(loaded)
    connection.close()

    reopened = connect(database_path)
    try:
        records = ExecutionHistory(reopened).list_runs()
    finally:
        reopened.close()

    assert len(records) == 1
    assert records[0].run.run_id == run.run_id
    assert records[0].run.workflow_id == "integration"
    assert records[0].run.status is WorkflowStatus.OBSERVATION_ONLY
    assert json.loads(path.read_text(encoding="utf-8"))["workflow_id"] == "integration"


def test_approved_proposal_is_previewed_saved_and_replayed_in_order(
    tmp_path: Path,
) -> None:
    target = tmp_path / "evidence.txt"
    target.write_text("present", encoding="utf-8")
    workflow = _workflow(target)
    proposal = ProviderDraft(goal="Verify the evidence file exists.", workflow=workflow)

    approved = approve_proposal(proposal)
    service = WorkflowService()
    preview = service.preview_replay(approved.workflow)
    assert preview.executable is True
    assert any("VERIFY_PATH_EXISTS" in line for line in preview.steps)

    service = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
    )
    saved = service.save_approved(approved)
    assert saved.is_file()
    run = service.run_approved(
        approved,
        allowed_root=tmp_path,
        progress_callback=lambda result: None,
    )

    assert run.status is WorkflowStatus.SUCCEEDED
    assert [result.step_id for result in run.results] == ["verify"]
    assert run.results[0].evidence
    assert service.history()[0].run_id == run.run_id


def test_one_time_application_approval_persists_and_rejects_a_changed_hash(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "approvals.db"
    identity = ApplicationIdentity(
        name="Demo.exe",
        executable_path=r"C:\Apps\Demo.exe",
        executable_sha256="hash-one",
    )
    store = DatabaseApplicationApprovalStore(database_path)
    assert store.is_approved(identity) is False
    store.approve(identity)
    store.close()

    reopened = DatabaseApplicationApprovalStore(database_path)
    try:
        assert reopened.is_approved(identity) is True
        changed = ApplicationIdentity(
            name="Demo.exe",
            executable_path=identity.executable_path,
            executable_sha256="hash-two",
        )
        assert reopened.is_approved(changed) is False
    finally:
        reopened.close()


def test_cloud_analysis_consent_boundary_asks_only_for_configured_provider() -> None:
    request = AnalysisRequest(RawDraft("integration-request", ()))

    class FakeAnalysisService:
        def __init__(self) -> None:
            self.calls: list[bool] = []

        def analyze_recording(
            self, request: AnalysisRequest, *, allow_cloud: bool = False
        ) -> ProviderDraft:
            self.calls.append(allow_cloud)
            return ProviderDraft("local result", _workflow())

    service = FakeAnalysisService()
    asked: list[tuple[str, str]] = []

    def ask(provider: str, endpoint: str) -> bool:
        asked.append((provider, endpoint))
        return False

    analyze_with_consent(request, service, setup=None, ask=ask)
    assert service.calls == [False]
    assert asked == []

    setup = ("gemini", "https://example.invalid/generate")
    analyze_with_consent(request, service, setup=setup, ask=ask)
    analyze_with_consent(request, service, setup=setup, ask=lambda provider, endpoint: True)
    assert service.calls == [False, False, True]
    assert asked == [setup]


def _evidence_record(
    *, profile: str, run_id: str, finished_at: str, passed: int
) -> dict[str, object]:
    return build_evidence(
        run_id=run_id,
        profile=profile,
        suite=profile,
        status=Status.PASSED,
        failure_class=FailureClass.NONE,
        interrupted=False,
        timed_out=False,
        exit_code=0,
        command=["python", "-m", "pytest"],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at=finished_at,
        duration_seconds=1.0,
        environment={
            "os": "Windows",
            "python_version": "3.12.5",
            "python_version_info": [3, 12, 5],
            "git_sha": "a" * 40,
            "git_branch": "test",
            "git_dirty": False,
            "dependencies": {},
            "real_desktop_opt_in": False,
        },
        counts=Counts(total=passed, passed=passed),
        coverage=None,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.NOT_REQUESTED,
        real_desktop_opt_in=False,
        artifacts={},
        notes=(),
        git_sha_after="a" * 40,
        git_branch_after="test",
        git_dirty_after=False,
    )


def test_evidence_directory_selects_newest_valid_record_and_summarises(
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / "evidence"
    older = _evidence_record(
        profile="fast",
        run_id="older",
        finished_at="2026-12-19T01:00:00+00:00",
        passed=2,
    )
    newer = _evidence_record(
        profile="fast",
        run_id="newer",
        finished_at="2026-12-19T02:00:00+00:00",
        passed=3,
    )
    write_evidence_json(evidence_dir / "fast-older.evidence.json", older)
    write_evidence_json(evidence_dir / "fast-newer.evidence.json", newer)

    latest = latest_evidence_by_profile(evidence_dir)
    assert latest["fast"]["run_id"] == "newer"

    # A corrupt record invalidates the profile instead of silently falling
    # back to the older passing record.
    (evidence_dir / "fast-broken.evidence.json").write_text("{not-json", encoding="utf-8")
    (evidence_dir / "fast-not-object.evidence.json").write_text("[]", encoding="utf-8")

    invalid = latest_evidence_by_profile(evidence_dir)
    assert invalid["fast"]["status"] == "NOT_VERIFIED"
    assert invalid["fast"]["run_id"] is None
    assert invalid["fast"]["_validation_errors"]

    summary = write_summary(evidence_dir)
    assert summary["profiles"]["fast"]["status"] == "NOT_VERIFIED"
    assert summary["release"]["passed"] is False
    assert summary["release"]["status"] == "NOT_VERIFIED"
    assert (evidence_dir / "summary.json").is_file()
    assert (evidence_dir / "summary.md").is_file()
