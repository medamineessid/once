"""Capture the U3 activity and consent screens for visual review.

Run once per scale factor, from the repository root:

    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 \\
        python scripts/capture_u3_evidence.py shots/u3-evidence
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 \\
        python scripts/capture_u3_evidence.py shots/u3-evidence

The script builds the real shell with a temporary app-data directory, seeds a
few finished runs so the activity feed has content, and saves app-window-only
captures at 960 and 1600 logical pixels wide plus the cloud-consent dialog.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(REPO))

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from controller.recording import RecordingService  # noqa: E402
from controller.service import WorkflowService  # noqa: E402
from engine.workflow import StepKind, Workflow, WorkflowStep  # noqa: E402
from ui.dialogs.cloud_consent import CloudConsentDialog  # noqa: E402
from ui.shell import MainWindow, ShellPages  # noqa: E402

PROVIDER = "Example provider"
ENDPOINT = "https://api.example.invalid/v1/analyze"


def seed_runs(service: WorkflowService, scratch: Path) -> None:
    """A few finished runs: two demos and one failed check."""
    service.run_demo()
    service.run_demo()
    failing = Workflow(
        "save-a-note",
        "Save a note",
        (
            WorkflowStep(
                "check-saved-file",
                "Check the saved file",
                StepKind.VERIFY_PATH_EXISTS,
                "Check the saved file exists.",
                target=str(scratch / "today.txt"),
            ),
        ),
    )
    service.run_workflow(failing, allowed_root=scratch)


def settle(app: QApplication) -> None:
    for _ in range(10):
        app.processEvents()
        app.sendPostedEvents()
    QTest.qWait(200)
    app.processEvents()


def save(widget: object, path: Path) -> None:
    pixmap = widget.grab()
    if not pixmap.save(str(path), "PNG"):
        raise SystemExit(f"capture failed: {path}")
    print(f"{path} ({pixmap.width()}x{pixmap.height()})")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: capture_u3_evidence.py <output-dir>")
        return 2
    out_dir = Path(sys.argv[1]).expanduser()
    if not out_dir.is_absolute():
        out_dir = REPO / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = Path(tempfile.mkdtemp(prefix="once-u3-evidence-"))
    scratch = Path(tempfile.mkdtemp(prefix="once-u3-evidence-scratch-"))

    app = QApplication(sys.argv)
    service = WorkflowService.for_app_data(data_dir)
    seed_runs(service, scratch)
    window = MainWindow(
        service,
        RecordingService(data_dir / "recordings"),
        verifier_config=None,
        verifier_note=None,
        app_data_dir=data_dir,
    )
    window.show()
    settle(app)
    window.activity_page.refresh()
    window._show_page(ShellPages.ACTIVITY)
    settle(app)

    scale = os.environ.get("QT_SCALE_FACTOR", "1").replace(".", "-")
    try:
        for width, height in ((960, 900), (1600, 1000)):
            window.resize(width, height)
            settle(app)
            save(window, out_dir / f"activity-{width}-scale{scale}.png")

        dialog = CloudConsentDialog(PROVIDER, ENDPOINT)
        dialog.show()
        settle(app)
        save(dialog, out_dir / f"consent-dialog-scale{scale}.png")
        dialog.close()
    finally:
        window.close()
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
