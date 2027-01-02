"""Capture "before" app-window images of the defects in docs/UI_DEFECTS.md.

Usage:
    python scripts/capture_ui_defects.py [--out docs/ui-reference/defects]

Every image is the real Qt window (the same class ``app.py`` builds), rendered
offscreen at 960x600 and 1920x1020 from a synthetic app-data folder under the
system temp directory. The real ``%LOCALAPPDATA%/Once`` folder is never read or
written: the service is pointed at the temporary folder instead.

Four states are captured:

- Home.
- My automations with thirteen saved rows, the unreadable-files banner and the
  desktop approval panel open.
- Automation details.
- Settings.
- The delete confirmation dialog, opened over the shell.

The images are visual evidence for a person to review. No claim is made here
about what the pixels show.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

# One fixture builder for every synthetic folder: the audit, the capture script
# and the build script all use this module instead of copying it, so a change to
# the fixture data cannot drift between the images and the measurements.
from tests.ui_fixtures import build_ui_fixtures  # noqa: E402

SIZES: tuple[tuple[int, int], ...] = ((960, 600), (1920, 1020))


def _approval_workflow():
    """A workflow with one mutating step, so the approval panel can be shown."""
    from engine.workflow import StepKind, Workflow, WorkflowStep

    return Workflow(
        workflow_id="fixture-approval",
        name="Open and close File Explorer",
        steps=(
            WorkflowStep(
                step_id="s1",
                name="Open File Explorer",
                kind=StepKind.LAUNCH_APPLICATION,
                message="Opened File Explorer.",
                target=json.dumps({"application": "explorer"}),
            ),
        ),
    )


def _settle(app: QApplication, window) -> None:
    app.processEvents()
    QTest.qWait(250)
    app.processEvents()
    window.ensurePolished()
    app.processEvents()


def _save(widget, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    widget.grab().save(str(path))
    return path.stat().st_size


def capture(out_dir: Path) -> list[tuple[str, int]]:
    """Render every state at every size; return (file name, bytes) pairs."""
    from controller.service import WorkflowService
    from ui.components.delete_confirm import DeleteConfirmDialog, automation_delete_message
    from ui.shell import MainWindow, ShellPages

    app = QApplication.instance() or QApplication([sys.argv[0]])
    fixtures = build_ui_fixtures(Path(tempfile.mkdtemp(prefix="once-ui-captures-")))
    service = WorkflowService.for_app_data(fixtures)
    window = MainWindow(service, None, app_data_dir=fixtures)
    saved: list[tuple[str, int]] = []
    try:
        for width, height in SIZES:
            window.resize(width, height)
            window.show()
            _settle(app, window)
            size_tag = f"{width}x{height}"

            window._show_page(ShellPages.HOME)
            window.home_page.refresh()
            _settle(app, window)
            saved.append((f"home-{size_tag}.png", _save(window, out_dir / f"home-{size_tag}.png")))

            window._show_page(ShellPages.MY_AUTOMATIONS)
            page = window.my_automations_page
            page.refresh()
            # The banner is the page's own: refresh() names the unreadable
            # files from the service, so the capture shows what a user sees.
            page._approval_panel.show_for(_approval_workflow())
            _settle(app, window)
            saved.append(
                (
                    f"my-automations-{size_tag}.png",
                    _save(window, out_dir / f"my-automations-{size_tag}.png"),
                )
            )

            workflow = service.load(fixtures / "workflows" / "fixture-02.json")
            window._show_page(ShellPages.REVIEW)
            window.review_page.show_workflow(workflow)
            _settle(app, window)
            saved.append(
                (
                    f"details-{size_tag}.png",
                    _save(window, out_dir / f"details-{size_tag}.png"),
                )
            )

            window._show_page(ShellPages.SETTINGS)
            _settle(app, window)
            saved.append(
                (
                    f"settings-{size_tag}.png",
                    _save(window, out_dir / f"settings-{size_tag}.png"),
                )
            )

            dialog = DeleteConfirmDialog(
                automation_delete_message("Rename screenshots", 3),
                runs_count=3,
                parent=window,
            )
            dialog.show()
            app.processEvents()
            QTest.qWait(250)
            app.processEvents()
            saved.append(
                (
                    f"delete-dialog-{size_tag}.png",
                    _save(dialog, out_dir / f"delete-dialog-{size_tag}.png"),
                )
            )
            dialog.close()
            dialog.deleteLater()
            app.processEvents()
    finally:
        window.close()
        app.processEvents()
        service.close()
    return saved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=str(ROOT / "docs" / "ui-reference" / "defects"),
        help="output folder for the PNG captures",
    )
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    for name, size in capture(out_dir):
        print(f"{name}\t{size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
