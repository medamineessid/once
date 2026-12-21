"""Print recent run ids, step outcomes and persisted evidence (read-only).

The Activity page shows plain-language step messages but not run ids or the
internal evidence list. This helper opens ``once.db`` in read-only mode and
prints both, so a gate reviewer can record them without changing the app or
the database. It never writes to the database.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path


def default_data_dir() -> Path:
    """Return Once's standard local data folder."""
    base = os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
    return Path(base) / "Once"


def read_recent_runs(db_path: Path, limit: int) -> list[dict[str, object]]:
    """Return the newest ``limit`` runs with their step results and evidence."""
    uri = f"file:{db_path.as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        runs = connection.execute(
            "SELECT run_id, workflow_id, status, started_at, finished_at "
            "FROM workflow_runs ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        output: list[dict[str, object]] = []
        for run in runs:
            steps = connection.execute(
                "SELECT position, step_id, status, message, evidence "
                "FROM workflow_step_results WHERE run_id = ? ORDER BY position",
                (run["run_id"],),
            ).fetchall()
            output.append(
                {
                    "run_id": run["run_id"],
                    "workflow_id": run["workflow_id"],
                    "status": run["status"],
                    "started_at": run["started_at"],
                    "finished_at": run["finished_at"],
                    "steps": [
                        {
                            "position": step["position"],
                            "step_id": step["step_id"],
                            "status": step["status"],
                            "message": step["message"],
                            "evidence": json.loads(step["evidence"] or "[]"),
                        }
                        for step in steps
                    ],
                }
            )
        return output
    finally:
        connection.close()


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, read history read-only and print it as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Once data folder (default: %%LOCALAPPDATA%%/Once)",
    )
    parser.add_argument("--runs", type=int, default=10, help="how many recent runs to show")
    args = parser.parse_args(argv)
    if args.runs < 1:
        print("--runs must be at least 1.", file=sys.stderr)
        return 1
    data_dir = default_data_dir() if args.data_dir is None else args.data_dir
    db_path = data_dir / "once.db"
    if not db_path.is_file():
        print(f"No history database was found at {db_path}.", file=sys.stderr)
        return 1
    try:
        runs = read_recent_runs(db_path, args.runs)
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f"Could not read the history database: {error}", file=sys.stderr)
        return 1
    print(json.dumps(runs, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
