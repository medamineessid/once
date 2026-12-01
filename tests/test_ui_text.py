"""Visible UI text must not leak internal identifiers or raw data shapes."""

from __future__ import annotations

import re

from PySide6.QtWidgets import QLabel, QPushButton

from ui.dialogs.cloud_consent import CloudConsentDialog
from ui.strings import ANALYSIS_LOCAL_BODY, ANALYSIS_LOCAL_TITLE

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"

INTERNAL_TOKEN = re.compile(
    r"\b(?:StepKind|ProviderDraft|WorkflowStep|Workflow|allow_cloud|"
    r"workflow_id|step_id|op_id|run_id|"
    r"REPORT|FAIL|CLICK_UI_ELEMENT|PRESS_SHORTCUT|INSPECT_UI_ELEMENT|"
    r"LAUNCH_APPLICATION|WINDOW_FOCUS|MOUSE_CLICK|KEY_PRESS)\b"
    r"|[{}\[\]]|__"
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
