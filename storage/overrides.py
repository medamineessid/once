"""Persisted repair targets and the failed-run -> repair -> retry link.

A repair target is a `StepDescriptor` saved for one step of one workflow. It is
bound to a fingerprint of the workflow that was executed, so editing the
workflow invalidates the target instead of applying a stale one. Nothing in
this module executes anything; the controller decides what may run.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import RLock
from uuid import uuid4

from engine.errors import WorkflowValidationError
from engine.workflow import StepDescriptor
from storage.workflows import descriptor_from_dict, descriptor_to_dict

logger = logging.getLogger(__name__)

#: The only accepted origins for a saved target.
OVERRIDE_SOURCES: frozenset[str] = frozenset({"pick", "manual"})


@dataclass(frozen=True)
class OverrideRecord:
    """One saved target for one step of one workflow."""

    override_id: str
    workflow_id: str
    workflow_fingerprint: str
    step_id: str
    descriptor: StepDescriptor
    source: str
    created_at: datetime


@dataclass(frozen=True)
class RepairRecord:
    """One failed step, the target that repaired it, and the retry run."""

    repair_id: str
    workflow_id: str
    failed_run_id: str
    retry_run_id: str | None
    step_id: str
    override_id: str
    created_at: datetime


def _checked_descriptor(descriptor: StepDescriptor) -> StepDescriptor:
    """Reject a target that could not identify a control."""
    if not isinstance(descriptor, StepDescriptor):
        raise WorkflowValidationError("A saved target needs a control descriptor.")
    if not descriptor.clues:
        raise WorkflowValidationError("A saved target needs at least one target clue.")
    return descriptor


def _checked_source(source: str) -> str:
    """Reject an origin the UI cannot explain to the user."""
    if source not in OVERRIDE_SOURCES:
        raise WorkflowValidationError("A saved target must come from a pick or a manual entry.")
    return source


def _checked_text(value: str, field: str) -> str:
    """Reject an empty identifier before it reaches the database."""
    if not isinstance(value, str) or not value.strip():
        raise WorkflowValidationError(f"{field} must not be empty.")
    return value


def _encode(descriptor: StepDescriptor) -> str:
    """Serialise a descriptor in the format the workflow files already use."""
    payload = descriptor_to_dict(descriptor)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _decode(raw: object) -> StepDescriptor | None:
    """Return the stored descriptor, or None when the record is unreadable."""
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
        descriptor = descriptor_from_dict(value)
    except (TypeError, ValueError, WorkflowValidationError) as error:
        logger.warning("Ignoring a saved target that cannot be read: %s", error)
        return None
    if descriptor is None or not descriptor.clues:
        logger.warning("Ignoring a saved target with no target clues.")
        return None
    return descriptor


def _override_id(workflow_id: str, step_id: str, fingerprint: str, encoded: str) -> str:
    """Derive a stable id so re-saving the same target keeps the same row."""
    payload = "\x1f".join((workflow_id, step_id, fingerprint, encoded)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class OverrideStore:
    """Store, read, and delete saved repair targets."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._lock = RLock()

    def put(
        self,
        workflow_id: str,
        fingerprint: str,
        step_id: str,
        descriptor: StepDescriptor,
        source: str,
    ) -> str:
        """Save one target, replacing any earlier target for the same step."""
        _checked_text(workflow_id, "A workflow id")
        _checked_text(fingerprint, "A workflow fingerprint")
        _checked_text(step_id, "A step id")
        descriptor = _checked_descriptor(descriptor)
        source = _checked_source(source)
        encoded = _encode(descriptor)
        override_id = _override_id(workflow_id, step_id, fingerprint, encoded)
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO target_overrides
                    (override_id, workflow_id, workflow_fingerprint, step_id,
                     descriptor_json, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (workflow_id, step_id) DO UPDATE SET
                    override_id = excluded.override_id,
                    workflow_fingerprint = excluded.workflow_fingerprint,
                    descriptor_json = excluded.descriptor_json,
                    source = excluded.source,
                    created_at = excluded.created_at
                """,
                (override_id, workflow_id, fingerprint, step_id, encoded, source, created_at),
            )
        return override_id

    def get(self, workflow_id: str, fingerprint: str, step_id: str) -> OverrideRecord | None:
        """Return the saved target for this exact workflow version, or None."""
        with self._lock:
            row = self._connection.execute(
                "SELECT override_id, workflow_id, workflow_fingerprint, step_id, "
                "descriptor_json, source, created_at "
                "FROM target_overrides WHERE workflow_id = ? AND step_id = ?",
                (workflow_id, step_id),
            ).fetchone()
        if row is None:
            return None
        if row["workflow_fingerprint"] != fingerprint:
            logger.info(
                "A saved target for workflow %s step %s is stale; it was not applied.",
                workflow_id,
                step_id,
            )
            return None
        return self._record(row)

    def get_by_id(self, override_id: str) -> OverrideRecord | None:
        """Return one saved target by its id, or None when it is gone."""
        with self._lock:
            row = self._connection.execute(
                "SELECT override_id, workflow_id, workflow_fingerprint, step_id, "
                "descriptor_json, source, created_at "
                "FROM target_overrides WHERE override_id = ?",
                (override_id,),
            ).fetchone()
        return None if row is None else self._record(row)

    def delete(self, workflow_id: str, step_id: str) -> bool:
        """Delete one step's saved target; return whether a row was removed."""
        with self._lock, self._connection:
            cursor = self._connection.execute(
                "DELETE FROM target_overrides WHERE workflow_id = ? AND step_id = ?",
                (workflow_id, step_id),
            )
        return cursor.rowcount > 0

    def list_for_workflow(self, workflow_id: str) -> tuple[OverrideRecord, ...]:
        """Return every saved target for one workflow, oldest first."""
        with self._lock:
            rows = self._connection.execute(
                "SELECT override_id, workflow_id, workflow_fingerprint, step_id, "
                "descriptor_json, source, created_at "
                "FROM target_overrides WHERE workflow_id = ? ORDER BY created_at, step_id",
                (workflow_id,),
            ).fetchall()
        return tuple(record for row in rows if (record := self._record(row)) is not None)

    @staticmethod
    def _record(row: sqlite3.Row) -> OverrideRecord | None:
        """Map one row, dropping a descriptor this build cannot read."""
        fields = dict(row)
        descriptor = _decode(fields["descriptor_json"])
        if descriptor is None:
            return None
        return OverrideRecord(
            override_id=fields["override_id"],
            workflow_id=fields["workflow_id"],
            workflow_fingerprint=fields["workflow_fingerprint"],
            step_id=fields["step_id"],
            descriptor=descriptor,
            source=fields["source"],
            created_at=datetime.fromisoformat(fields["created_at"]),
        )


class RepairStore:
    """Record which failed run one saved target repaired, and the retry run."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._lock = RLock()

    def create(
        self,
        *,
        workflow_id: str,
        failed_run_id: str,
        step_id: str,
        override_id: str,
        retry_run_id: str | None = None,
    ) -> str:
        """Insert one repair link and return its id."""
        _checked_text(workflow_id, "A workflow id")
        _checked_text(failed_run_id, "A failed run id")
        _checked_text(step_id, "A step id")
        _checked_text(override_id, "An override id")
        if retry_run_id is not None:
            _checked_text(retry_run_id, "A retry run id")
        repair_id = uuid4().hex
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._connection:
            self._connection.execute(
                "INSERT INTO repairs "
                "(repair_id, workflow_id, failed_run_id, retry_run_id, step_id, "
                "override_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    repair_id,
                    workflow_id,
                    failed_run_id,
                    retry_run_id,
                    step_id,
                    override_id,
                    created_at,
                ),
            )
        return repair_id

    def get(self, repair_id: str) -> RepairRecord | None:
        """Return one repair link by id, or None when it does not exist."""
        with self._lock:
            row = self._connection.execute(
                "SELECT repair_id, workflow_id, failed_run_id, retry_run_id, step_id, "
                "override_id, created_at FROM repairs WHERE repair_id = ?",
                (repair_id,),
            ).fetchone()
        return None if row is None else _repair_record(row)

    def list_for_workflow(self, workflow_id: str) -> tuple[RepairRecord, ...]:
        """Return every repair link for one workflow, oldest first."""
        with self._lock:
            rows = self._connection.execute(
                "SELECT repair_id, workflow_id, failed_run_id, retry_run_id, step_id, "
                "override_id, created_at FROM repairs "
                "WHERE workflow_id = ? ORDER BY created_at, repair_id",
                (workflow_id,),
            ).fetchall()
        return tuple(_repair_record(row) for row in rows)

    def list_for_run(self, run_id: str) -> tuple[RepairRecord, ...]:
        """Return the repairs whose failed run or retry run is this run."""
        with self._lock:
            rows = self._connection.execute(
                "SELECT repair_id, workflow_id, failed_run_id, retry_run_id, step_id, "
                "override_id, created_at FROM repairs "
                "WHERE failed_run_id = ? OR retry_run_id = ? "
                "ORDER BY created_at, repair_id",
                (run_id, run_id),
            ).fetchall()
        return tuple(_repair_record(row) for row in rows)


def _repair_record(row: sqlite3.Row) -> RepairRecord:
    """Map one repairs row to its immutable record."""
    fields = dict(row)
    return RepairRecord(
        repair_id=fields["repair_id"],
        workflow_id=fields["workflow_id"],
        failed_run_id=fields["failed_run_id"],
        retry_run_id=fields["retry_run_id"],
        step_id=fields["step_id"],
        override_id=fields["override_id"],
        created_at=datetime.fromisoformat(fields["created_at"]),
    )


@dataclass(frozen=True)
class RepairStores:
    """The two stores the repair loop writes, always built from one connection."""

    overrides: OverrideStore
    repairs: RepairStore

    @classmethod
    def for_connection(cls, connection: sqlite3.Connection) -> RepairStores:
        """Build both stores from the app's single database connection."""
        return cls(overrides=OverrideStore(connection), repairs=RepairStore(connection))
