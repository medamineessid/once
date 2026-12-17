"""Saved repair targets: round trip, staleness, corruption, deletion, origin."""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.errors import WorkflowValidationError
from engine.resolve.models import Clue, ClueKind, Surface
from engine.workflow import StepDescriptor
from storage.database import connect
from storage.overrides import OverrideStore, RepairStore


def descriptor(name: str = "Save") -> StepDescriptor:
    """One identifiable control, in the shape the workflow files already use."""
    return StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(kind=ClueKind.NAME, value=name, group="window"),),
    )


def test_override_round_trips_across_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    first = connect(path)
    override_id = OverrideStore(first).put("flow", "fp-1", "click", descriptor(), "pick")
    first.close()

    record = OverrideStore(connect(path)).get("flow", "fp-1", "click")

    assert record is not None
    assert record.override_id == override_id
    assert record.step_id == "click"
    assert record.source == "pick"
    assert record.descriptor == descriptor()


def test_a_changed_workflow_fingerprint_invalidates_the_override(tmp_path: Path) -> None:
    store = OverrideStore(connect(tmp_path / "once.db"))
    store.put("flow", "fp-1", "click", descriptor(), "pick")

    assert store.get("flow", "fp-1", "click") is not None
    assert store.get("flow", "fp-2", "click") is None


def test_a_corrupt_override_is_ignored_not_applied(tmp_path: Path) -> None:
    connection = connect(tmp_path / "once.db")
    store = OverrideStore(connection)
    store.put("flow", "fp-1", "click", descriptor(), "pick")
    connection.execute("UPDATE target_overrides SET descriptor_json = '{not json'")
    connection.commit()

    assert store.get("flow", "fp-1", "click") is None
    assert store.list_for_workflow("flow") == ()


def test_delete_removes_only_the_selected_step(tmp_path: Path) -> None:
    store = OverrideStore(connect(tmp_path / "once.db"))
    store.put("flow", "fp-1", "one", descriptor("One"), "pick")
    store.put("flow", "fp-1", "two", descriptor("Two"), "manual")

    assert store.delete("flow", "one") is True
    assert store.get("flow", "fp-1", "one") is None
    assert store.get("flow", "fp-1", "two") is not None
    assert store.delete("flow", "one") is False


def test_an_unknown_source_is_rejected(tmp_path: Path) -> None:
    store = OverrideStore(connect(tmp_path / "once.db"))

    target = descriptor()

    with pytest.raises(WorkflowValidationError, match="pick or a manual entry"):
        store.put("flow", "fp-1", "click", target, "robot")


def test_a_target_without_clues_is_rejected(tmp_path: Path) -> None:
    store = OverrideStore(connect(tmp_path / "once.db"))

    with pytest.raises(WorkflowValidationError, match="at least one target clue"):
        store.put("flow", "fp-1", "click", StepDescriptor(Surface.DESKTOP, ()), "pick")


def test_re_saving_the_same_target_updates_the_single_row(tmp_path: Path) -> None:
    connection = connect(tmp_path / "once.db")
    store = OverrideStore(connection)
    first = store.put("flow", "fp-1", "click", descriptor("Old"), "pick")
    second = store.put("flow", "fp-2", "click", descriptor("New"), "manual")

    assert first != second
    assert store.get_by_id(first) is None
    assert store.get_by_id(second) is not None
    assert connection.execute("SELECT COUNT(*) FROM target_overrides").fetchone()[0] == 1


def test_a_repair_link_lists_by_run_and_by_workflow(tmp_path: Path) -> None:
    store = RepairStore(connect(tmp_path / "once.db"))
    repair_id = store.create(
        workflow_id="flow",
        failed_run_id="run-1",
        retry_run_id="run-2",
        step_id="click",
        override_id="override-1",
    )

    record = store.get(repair_id)

    assert record is not None
    assert record.retry_run_id == "run-2"
    assert store.list_for_run("run-1") == (record,)
    assert store.list_for_run("run-2") == (record,)
    assert store.list_for_workflow("flow") == (record,)
    assert store.list_for_run("run-3") == ()
