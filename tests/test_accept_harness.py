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
        ("accept_f1.py", "NOT_READY"),
        ("accept_repair.py", "NOT_READY"),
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


def test_accept_f1_workflow_matches_the_step_schema(tmp_path: Path) -> None:
    """The harness target shapes must validate before execution can be added."""
    from engine.workflow import WorkflowRunner

    module = _load("accept_f1.py")

    WorkflowRunner.validate(module.workflow(tmp_path, fake=True))


def test_accept_f1_reports_missing_execution_separately() -> None:
    """A step kind existing is not the same as a provider being able to run it."""
    module = _load("accept_f1.py")

    missing = module.missing_execution()

    assert "press_keys" in missing
    assert "scroll_element" in missing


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
