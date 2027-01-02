"""Tests for User 1's acceptance harness scripts.

A fake-mode run proves the harness wiring only. It never claims a real desktop
acceptance, and these tests never touch a real document or LOCALAPPDATA.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> ModuleType:
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Cannot load harness {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def common() -> ModuleType:
    return _load("accept_common.py")


@pytest.mark.parametrize(
    ("script", "expected_status"),
    [
        ("accept_notepad.py", "PASS"),
        ("accept_f1.py", "PASS"),
        ("accept_repair.py", "PASS"),
        ("accept_second_app.py", "PASS"),
    ],
)
def test_harness_fake_run_prints_a_clear_json_report(
    script: str,
    expected_status: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Each script runs, prints one JSON object, and exits by its own verdict."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "real-appdata"))
    monkeypatch.setenv("TEMP", str(tmp_path / "temp"))
    module = _load(script)

    exit_code = module.main(["--fake", "--scratch-root", str(tmp_path / "scratch")])
    output = capsys.readouterr().out
    report = json.loads(output)

    assert report["script"] == module.SCRIPT_NAME
    assert report["mode"] == "fake"
    assert report["acceptance_claim"] is False
    assert report["status"] == expected_status
    assert exit_code == (0 if expected_status == "PASS" else 1)
    assert "Traceback" not in output
    if report.get("reason"):
        assert isinstance(report["reason"], str)
    else:
        assert report["run"]["steps"], "a completed run must list its steps"


def test_accept_repair_fake_mode_exercises_the_repair_contract(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The fake run must demonstrate the retry, not just that the flow ran."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "real-appdata"))
    monkeypatch.setenv("TEMP", str(tmp_path / "temp"))
    module = _load("accept_repair.py")

    exit_code = module.main(["--fake", "--scratch-root", str(tmp_path / "scratch")])
    report = json.loads(capsys.readouterr().out)
    repair = report["run"]["repair"]

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert report["acceptance_claim"] is False
    assert repair["first_run_status"] == "FAILED"
    assert repair["prior_step_status"] == "SKIPPED"
    assert repair["repairs_recorded"] == 1
    assert repair["real_pick"] is False
    assert report["run"]["steps"][0]["message"].startswith("Not repeated")


def test_accept_f1_workflow_matches_the_step_schema(tmp_path: Path) -> None:
    """The harness target shapes must validate before execution can be added."""
    from engine.workflow import WorkflowRunner

    module = _load("accept_f1.py")

    WorkflowRunner.validate(module.workflow(tmp_path, fake=True))


def test_accept_f1_has_every_required_execution_method() -> None:
    """A step kind is only ready when the provider exposes the matching method."""
    module = _load("accept_f1.py")

    assert module.missing_execution() == []


def test_accept_f1_fake_launch_returns_a_valid_workflow_and_noop_cleanup(
    tmp_path: Path,
) -> None:
    """Fake mode never starts a process; cleanup must stay a no-op."""
    module = _load("accept_f1.py")
    from engine.workflow import WorkflowRunner

    workflow_object, cleanup = module.launch(tmp_path, True)
    try:
        WorkflowRunner.validate(workflow_object)
    finally:
        cleanup()


def test_accept_f1_fake_workflow_has_no_hard_coded_window_title(tmp_path: Path) -> None:
    """The tour must not assume a window the tester has to open themselves."""
    module = _load("accept_f1.py")
    workflow_object = module.workflow(tmp_path, True)

    assert workflow_object.steps, "the fake tour workflow must list its steps"
    for step in workflow_object.steps:
        assert step.target, f"step {step.step_id} needs a target"
        assert "Untitled" not in step.target, "the fake tour must not assume Notepad"


def test_accept_f1_real_launch_targets_the_window_it_started(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A real launch waits for the started process and builds from its window."""

    class FakeProcess:
        pid = 4242

        def __init__(self) -> None:
            self.stopped = False

        def terminate(self) -> None:
            self.stopped = True

        def wait(self, timeout: float | None = None) -> int:
            return 0

        def kill(self) -> None:
            self.stopped = True

    fake_process = FakeProcess()
    module = _load("accept_f1.py")
    monkeypatch.setattr(module.subprocess, "Popen", lambda argv: fake_process)
    monkeypatch.setattr(module, "_wait_for_tour_window", lambda pid: "F1-Tour")

    workflow_object, cleanup = module.launch(tmp_path, False)
    try:
        from engine.workflow import WorkflowRunner

        WorkflowRunner.validate(workflow_object)
        assert json.loads(workflow_object.steps[0].target) == {"title": "F1-Tour"}
    finally:
        cleanup()
    assert fake_process.stopped is True


def test_common_rejects_a_missing_data_dir_value(common: ModuleType) -> None:
    """A harness never falls back to a real data directory on a bad argument."""
    assert common.explicit_data_dir(["--data-dir"]) is None
    assert common.explicit_data_dir(["--data-dir", "--fake"]) is None
    assert common.explicit_data_dir([]) is None


def test_common_report_shape(common: ModuleType, tmp_path: Path) -> None:
    """The shared report helper always marks fake runs as non-acceptance."""
    report = common.build_report(
        "accept_probe", "fake", tmp_path, "G0", status="NOT_READY", reason="not implemented yet"
    )
    assert report["script"] == "accept_probe"
    assert report["mode"] == "fake"
    assert report["acceptance_claim"] is False
    assert report["status"] == "NOT_READY"
    assert report["reason"] == "not implemented yet"
