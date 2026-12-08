"""Visible UI text must not leak internal identifiers or raw data shapes."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QTabBar,
    QTextEdit,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from controller.service import WorkflowService
from ui.dialogs.cloud_consent import CloudConsentDialog
from ui.shell import MainWindow
from ui.strings import ANALYSIS_LOCAL_BODY, ANALYSIS_LOCAL_TITLE

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"

INTERNAL_TOKEN = re.compile(
    r"\b(?:StepKind|ProviderDraft|WorkflowStep|Workflow|allow_cloud|"
    r"workflow_id|step_id|op_id|run_id|"
    r"REPORT|FAIL|CLICK_UI_ELEMENT|PRESS_SHORTCUT|INSPECT_UI_ELEMENT|"
    r"LAUNCH_APPLICATION|WINDOW_FOCUS|MOUSE_CLICK|KEY_PRESS)\b"
    r"|[{}\[\]]|__"
)

# App-wide scan: same internal-token ban, but documented user-facing
# placeholder syntax ("exactly one {input}", "asked for at Run" {name})
# is allowed. objectNames are not visible text and are never scanned.
_APP_INTERNAL_TOKEN = re.compile(
    r"\b(?:StepKind|ProviderDraft|WorkflowStep|Workflow|allow_cloud|"
    r"workflow_id|step_id|op_id|run_id|"
    r"REPORT|FAIL|CLICK_UI_ELEMENT|PRESS_SHORTCUT|INSPECT_UI_ELEMENT|"
    r"LAUNCH_APPLICATION|WINDOW_FOCUS|MOUSE_CLICK|KEY_PRESS)\b|__"
)
_APP_BRACE_TOKEN = re.compile(r"[{}\[\]]")
#: Documented, user-facing placeholder syntax. Adding one here is a deliberate
#: extension of the copy convention, not a loosening of the brace ban: every
#: other brace, id and enum name is still rejected.
_ALLOWED_PLACEHOLDERS = re.compile(
    r"\{(?:input|name|action|step_name|file|reason|count)\}"
)

_SHELL_PAGES = (
    "home_page",
    "my_automations_page",
    "activity_page",
    "settings_page",
    "review_page",
    "create_automation_page",
    "editor_page",
)


def test_no_internal_tokens_in_visible_text(qtbot) -> None:
    dialog = CloudConsentDialog("gemini", ENDPOINT)
    qtbot.addWidget(dialog)

    visible = [ANALYSIS_LOCAL_TITLE, ANALYSIS_LOCAL_BODY]
    visible.extend(widget.text() for widget in dialog.findChildren(QLabel))
    visible.extend(widget.text() for widget in dialog.findChildren(QPushButton))

    assert visible, "no visible text was checked"
    for text in visible:
        assert INTERNAL_TOKEN.search(text) is None, f"internal token in visible text: {text}"


def _collect_visible_text(widget: QWidget) -> list[str]:
    """Collect user-readable strings from a widget tree (not objectNames)."""
    texts: list[str] = []
    for child in [widget, *widget.findChildren(QWidget)]:
        if isinstance(child, (QLabel, QPushButton, QToolButton, QCheckBox, QRadioButton)):
            texts.append(child.text())
        if isinstance(child, QGroupBox):
            texts.append(child.title())
        if isinstance(child, QTabBar):
            texts.extend(child.tabText(index) for index in range(child.count()))
        if isinstance(child, QComboBox):
            texts.append(child.currentText())
            texts.extend(child.itemText(index) for index in range(child.count()))
        if isinstance(child, QLineEdit):
            texts.append(child.placeholderText())
            texts.append(child.text())
        if isinstance(child, (QPlainTextEdit, QTextEdit)):
            texts.append(child.placeholderText())
            texts.append(child.toPlainText())
        if isinstance(child, QListWidget):
            texts.extend(
                child.item(row).text()
                for row in range(child.count())
                if child.item(row) is not None
            )
        if isinstance(child, QTreeWidget):
            texts.extend(_tree_texts(child))
        tooltip = child.toolTip()
        if tooltip:
            texts.append(tooltip)
        status_tip = child.statusTip()
        if status_tip:
            texts.append(status_tip)
    return [text for text in texts if text and text.strip()]


def _tree_texts(tree: QTreeWidget) -> list[str]:
    texts: list[str] = []

    def walk(item: QTreeWidgetItem) -> None:
        texts.append(item.text(0))
        for index in range(item.childCount()):
            walk(item.child(index))

    for index in range(tree.topLevelItemCount()):
        walk(tree.topLevelItem(index))
    return texts


def _offending(text: str) -> re.Match[str] | None:
    stripped = _ALLOWED_PLACEHOLDERS.sub("", text)
    return _APP_INTERNAL_TOKEN.search(stripped) or _APP_BRACE_TOKEN.search(stripped)


def test_no_internal_tokens_in_any_visible_app_text(qtbot, tmp_path: Path) -> None:
    service = WorkflowService(workflow_directory=tmp_path / "workflows")
    window = MainWindow(service=service, app_data_dir=tmp_path)
    qtbot.addWidget(window)
    window.show()

    scanned: list[tuple[str, str]] = []
    roots: list[tuple[str, QWidget]] = [
        ("sidebar", window.sidebar),
        ("status_footer", window.status_footer),
        ("banner", window.banner),
    ]
    roots.extend((name, getattr(window, name)) for name in _SHELL_PAGES)
    for name, root in roots:
        root.show()
        for text in _collect_visible_text(root):
            scanned.append((name, text))

    assert scanned, "no visible text was checked"
    offenders = [(name, text) for name, text in scanned if _offending(text)]
    assert offenders == [], f"internal tokens in visible text: {offenders}"


def test_no_internal_tokens_in_ui_strings_module() -> None:
    import ui.strings as strings

    values = [
        value
        for key, value in vars(strings).items()
        if not key.startswith("_") and isinstance(value, str)
    ]
    assert values, "no string constants were checked"
    offenders = [text for text in values if _offending(text)]
    assert offenders == [], f"internal tokens in ui.strings: {offenders}"
