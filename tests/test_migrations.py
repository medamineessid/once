"""Minimal ordered SQLite migrations: backup, upgrade, refusal, rollback."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

import storage.database as database
from engine.errors import StorageError


def _legacy_database(path: Path) -> None:
    legacy = sqlite3.connect(path)
    legacy.executescript(
        """
        CREATE TABLE workflow_runs (
            run_id TEXT PRIMARY KEY,
            workflow_id TEXT NOT NULL,
            status TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL
        );
        CREATE TABLE workflow_step_results (
            run_id TEXT NOT NULL REFERENCES workflow_runs(run_id),
            position INTEGER NOT NULL,
            step_id TEXT NOT NULL,
            status TEXT NOT NULL,
            message TEXT NOT NULL,
            PRIMARY KEY (run_id, position)
        );
        INSERT INTO workflow_runs VALUES
            ('old-run', 'wf', 'SUCCEEDED', '2026-01-01', '2026-01-02');
        INSERT INTO workflow_step_results VALUES
            ('old-run', 0, 'one', 'SUCCEEDED', 'fine');
        """
    )
    legacy.commit()
    legacy.close()


def test_fresh_database_is_stamped_with_the_current_version(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    connection = database.connect(path)

    assert connection.execute("PRAGMA user_version").fetchone()[0] == database.SCHEMA_VERSION
    table = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='workflow_runs'"
    ).fetchone()
    assert table is not None
    assert not database.backup_path(path, 0).exists()
    connection.close()


def test_legacy_database_is_upgraded_and_backed_up_first(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    _legacy_database(path)

    connection = database.connect(path)

    assert connection.execute("PRAGMA user_version").fetchone()[0] == database.SCHEMA_VERSION
    assert connection.execute("SELECT COUNT(*) FROM workflow_runs").fetchone()[0] == 1
    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(workflow_step_results)")
    }
    assert "evidence" in columns
    backup = database.backup_path(path, 0)
    assert backup.exists()
    old = sqlite3.connect(backup)
    assert old.execute("SELECT COUNT(*) FROM workflow_runs").fetchone()[0] == 1
    old.close()
    connection.close()


def test_newer_database_is_refused_without_modification(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    original = sqlite3.connect(path)
    original.execute("PRAGMA user_version = 99")
    original.execute("CREATE TABLE keep_me (value TEXT)")
    original.execute("INSERT INTO keep_me VALUES ('untouched')")
    original.commit()
    original.close()

    with pytest.raises(StorageError, match="newer version"):
        database.connect(path)

    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone()[0] == 99
    assert check.execute("SELECT value FROM keep_me").fetchone()[0] == "untouched"
    check.close()


def test_failed_migration_rolls_back_the_original(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "once.db"
    connection = database.connect(path)
    connection.execute("INSERT INTO workflow_runs VALUES ('kept', 'wf', 'SUCCEEDED', 'a', 'b')")
    connection.commit()
    connection.close()

    def failing_migration(conn: sqlite3.Connection) -> None:
        conn.execute("CREATE TABLE should_not_survive (value TEXT)")
        raise sqlite3.OperationalError("simulated migration failure")

    current = database.SCHEMA_VERSION
    next_version = current + 1
    monkeypatch.setattr(
        database, "MIGRATIONS", (*database.MIGRATIONS, (next_version, failing_migration))
    )
    monkeypatch.setattr(database, "SCHEMA_VERSION", next_version)

    with pytest.raises(StorageError, match="original data was left unchanged"):
        database.connect(path)

    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone()[0] == current
    assert check.execute("SELECT run_id FROM workflow_runs").fetchall() == [("kept",)]
    assert (
        check.execute("SELECT name FROM sqlite_master WHERE name='should_not_survive'").fetchone()
        is None
    )
    assert database.backup_path(path, current).exists()
    check.close()


def test_a_buggy_migration_rolls_back_and_reports_plainly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "once.db"
    connection = database.connect(path)
    connection.execute("INSERT INTO workflow_runs VALUES ('kept', 'wf', 'SUCCEEDED', 'a', 'b')")
    connection.commit()
    connection.close()

    def buggy_migration(conn: sqlite3.Connection) -> None:
        conn.execute("CREATE TABLE should_not_survive (value TEXT)")
        raise KeyError("a column the migration expected")

    current = database.SCHEMA_VERSION
    next_version = current + 1
    monkeypatch.setattr(
        database, "MIGRATIONS", (*database.MIGRATIONS, (next_version, buggy_migration))
    )
    monkeypatch.setattr(database, "SCHEMA_VERSION", next_version)

    with pytest.raises(StorageError, match="original data was left unchanged"):
        database.connect(path)

    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone()[0] == current
    assert check.execute("SELECT run_id FROM workflow_runs").fetchall() == [("kept",)]
    assert (
        check.execute("SELECT name FROM sqlite_master WHERE name='should_not_survive'").fetchone()
        is None
    )
    check.close()


def test_migration_2_creates_overrides_and_repairs(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    connection = database.connect(path)

    assert connection.execute("PRAGMA user_version").fetchone()[0] == database.SCHEMA_VERSION
    tables = {
        row["name"]
        for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {"target_overrides", "repairs"}.issubset(tables)
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(target_overrides)")}
    assert columns == {
        "override_id",
        "workflow_id",
        "workflow_fingerprint",
        "step_id",
        "descriptor_json",
        "source",
        "created_at",
    }
    connection.close()


def test_migration_2_rolls_back_a_partial_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failure after the first CREATE leaves neither table behind."""
    path = tmp_path / "once.db"
    legacy = sqlite3.connect(path)
    legacy.execute("PRAGMA user_version = 1")
    legacy.execute("CREATE TABLE workflow_runs (run_id TEXT PRIMARY KEY)")
    legacy.commit()
    legacy.close()

    first, _second = database._MIGRATION_2_STATEMENTS
    monkeypatch.setattr(database, "_MIGRATION_2_STATEMENTS", (first, "CREATE TABLE repairs ("))

    with pytest.raises(StorageError, match="original data was left unchanged"):
        database.connect(path)

    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone()[0] == 1
    tables = {row[0] for row in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "target_overrides" not in tables
    assert "repairs" not in tables
    check.close()


def test_upgrading_a_v1_database_backs_it_up_before_migration_2(tmp_path: Path) -> None:
    path = tmp_path / "once.db"
    legacy = sqlite3.connect(path)
    legacy.execute("PRAGMA user_version = 1")
    legacy.execute("CREATE TABLE workflow_runs (run_id TEXT PRIMARY KEY)")
    legacy.execute("INSERT INTO workflow_runs VALUES ('kept')")
    legacy.commit()
    legacy.close()

    connection = database.connect(path)

    assert connection.execute("PRAGMA user_version").fetchone()[0] == database.SCHEMA_VERSION
    assert [row["run_id"] for row in connection.execute("SELECT run_id FROM workflow_runs")] == [
        "kept"
    ]
    backup = database.backup_path(path, 1)
    assert backup.exists()
    old = sqlite3.connect(backup)
    assert old.execute("SELECT run_id FROM workflow_runs").fetchall() == [("kept",)]
    old.close()
    connection.close()
