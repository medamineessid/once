"""Tests for opt-in cloud recording analysis (fake transport, no network)."""

from __future__ import annotations

import json

from ai.analyze_recording import (
    GEMINI_MODEL,
    analyze_recording,
)
from ai.models import AnalysisRequest, ProviderDraft
from engine.resolve.models import SafetyClass
from engine.workflow import StepKind
from recorder.drafts import RawDraft, RawDraftAction
from recorder.models import RecordedEventKind, UIElementInfo

VALID_ANSWER = json.dumps(
    {
        "goal": "Open and close Visual Studio Code.",
        "workflow": {
            "workflow_id": "ai-draft",
            "name": "VS Code Demo",
            "steps": [
                {
                    "step_id": "s1",
                    "name": "Open editor",
                    "kind": "LAUNCH_APPLICATION",
                    "message": "Launch Code.exe.",
                    "target": json.dumps({"executable": "C:/Program Files/App/Code.exe"}),
                },
                {
                    "step_id": "s2",
                    "name": "Close editor",
                    "kind": "CLOSE_APPLICATION",
                    "message": "Close Code.exe.",
                    "target": json.dumps({"executable": "C:/Program Files/App/Code.exe"}),
                },
            ],
        },
    }
)


def observation_draft() -> RawDraft:
    return RawDraft(
        "recording-1",
        (
            RawDraftAction(
                1,
                "A Code.exe window opened: Visual Studio Code.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="Code.exe",
                window_title="Visual Studio Code",
                executable_path="C:/Program Files/App/Code.exe",
            ),
            RawDraftAction(
                2,
                "The Code.exe window closed: Visual Studio Code.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="Code.exe",
                window_title="Visual Studio Code",
                executable_path="C:/Program Files/App/Code.exe",
            ),
        ),
    )


def recording_poster(answer: object, calls: list) -> object:
    def poster(url: str, headers: dict[str, str], body: bytes) -> bytes:
        calls.append((url, headers, body))
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, bytes):
            return answer
        return json.dumps(answer).encode("utf-8")

    return poster


class FakeCredentials:
    def __init__(self, keys: dict[str, str | None]) -> None:
        self.keys = keys

    def get(self, name: str) -> str | None:
        return self.keys.get(name)


def gemini_api_envelope(text: str) -> bytes:
    """Shape a canned answer like the real Gemini HTTP response."""
    return json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]}).encode("utf-8")


def anthropic_api_envelope(text: str) -> bytes:
    """Shape a canned answer like the real Anthropic HTTP response."""
    return json.dumps({"content": [{"type": "text", "text": text}]}).encode("utf-8")


def test_valid_provider_answer_becomes_a_validated_draft() -> None:
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k-gemini"}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    assert isinstance(proposal, ProviderDraft)
    assert proposal.goal == "Open and close Visual Studio Code."
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]
    assert proposal.workflow.workflow_id == "ai-draft"


def test_request_carries_the_pinned_model_and_only_the_event_list() -> None:
    calls: list = []
    draft = observation_draft()
    analyze_recording(
        AnalysisRequest(draft),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k-gemini"}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    url, headers, body = calls[0]
    assert url.endswith(f"/{GEMINI_MODEL}:generateContent")
    assert headers["x-goog-api-key"] == "k-gemini"
    text = body.decode("utf-8")
    assert "Code.exe" in text
    assert "screenshot" not in text
    assert "secret-password" not in text
    draft_by_id = draft.actions[0]
    assert draft_by_id.process_name == "Code.exe"


def test_missing_key_falls_back_to_the_local_mapping() -> None:
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": None}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    assert calls == []
    assert proposal.workflow.workflow_id == "recording-recording-1"
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_disallowed_and_unknown_step_kinds_fall_back() -> None:
    bad_answer = json.dumps(
        {
            "goal": "Something unsafe.",
            "workflow": {
                "workflow_id": "ai-draft",
                "name": "Bad",
                "steps": [
                    {
                        "step_id": "s1",
                        "name": "Run shell",
                        "kind": "EXECUTE_ARBITRARY_CODE",
                        "message": "not a real kind",
                        "target": None,
                    }
                ],
            },
        }
    )
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k"}),
        poster=recording_poster(gemini_api_envelope(bad_answer), calls),
    )

    assert calls != []  # the call happened; the answer was refused
    # The fallback is the Phase 1 deterministic mapping of the same events.
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_http_and_malformed_failures_fall_back_to_the_local_mapping() -> None:
    cases = [
        OSError("connection refused"),
        b"<html>nope</html>",
        b'{"candidates": []}',
        b"not json",
    ]
    for answer in cases:
        calls: list = []
        proposal = analyze_recording(
            AnalysisRequest(observation_draft()),
            allow_cloud=True,
            provider="gemini",
            credentials=FakeCredentials({"GEMINI_API_KEY": "k"}),
            poster=recording_poster(answer, calls),
        )
        assert [step.kind for step in proposal.workflow.steps] == [
            StepKind.LAUNCH_APPLICATION,
            StepKind.CLOSE_APPLICATION,
        ]
        assert calls != []


def test_unknown_provider_name_falls_back_without_any_request() -> None:
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="openai",
        credentials=FakeCredentials({"OPENAI_API_KEY": "k"}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    assert calls == []
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_anthropic_provider_uses_its_endpoint_and_version_header() -> None:
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="anthropic",
        credentials=FakeCredentials({"ANTHROPIC_API_KEY": "k-anthropic"}),
        poster=recording_poster(anthropic_api_envelope(VALID_ANSWER), calls),
    )

    url, headers, body = calls[0]
    assert url == "https://api.anthropic.com/v1/messages"
    assert headers["x-api-key"] == "k-anthropic"
    assert "anthropic-version" in headers
    payload = json.loads(body)
    assert payload["messages"][0]["role"] == "user"
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_fenced_json_answers_are_accepted() -> None:
    fenced = f"```json\n{VALID_ANSWER}\n```"
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k"}),
        poster=recording_poster(gemini_api_envelope(fenced), calls),
    )

    assert proposal.goal == "Open and close Visual Studio Code."


def test_missing_key_with_default_credentials_source_falls_back(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ONCE_GEMINI_API_KEY", raising=False)
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    assert calls == []
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_redundant_close_button_click_pruned_when_close_application_present() -> None:
    answer = json.dumps(
        {
            "goal": "Launch and close tool",
            "workflow": {
                "workflow_id": "test-wf",
                "name": "Test Tool",
                "steps": [
                    {
                        "step_id": "s1",
                        "name": "Launch",
                        "kind": "LAUNCH_APPLICATION",
                        "message": "Launch.",
                        "target": json.dumps({"executable": r"C:\Windows\System32\notepad.exe"}),
                    },
                    {
                        "step_id": "s2",
                        "name": "Click close",
                        "kind": "CLICK_UI_ELEMENT",
                        "message": "Click close button.",
                        "target": json.dumps(
                            {
                                "window": {"title": "Notepad"},
                                "element": {
                                    "automation_id": "Close",
                                    "control_type": "Button",
                                    "name": "Close",
                                },
                            }
                        ),
                    },
                    {
                        "step_id": "s3",
                        "name": "Close",
                        "kind": "CLOSE_APPLICATION",
                        "message": "Close.",
                        "target": json.dumps({"executable": r"C:\Windows\System32\notepad.exe"}),
                    },
                ],
            },
        }
    )
    calls: list = []
    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials={"GEMINI_API_KEY": "fake-key"},
        poster=recording_poster(gemini_api_envelope(answer), calls),
    )
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_ai_draft_safety_is_derived_from_the_validated_target() -> None:
    save_target = json.dumps(
        {
            "window": {"title": "Invoice"},
            "element": {"name": "Save", "control_type": "Button"},
        }
    )
    delete_target = json.dumps(
        {
            "window": {"title": "Invoice"},
            "element": {"name": "Delete", "control_type": "Button"},
        }
    )
    answer = json.dumps(
        {
            "goal": "Save then delete",
            "workflow": {
                "workflow_id": "ai-safety",
                "name": "Safety draft",
                "steps": [
                    {
                        "step_id": "s1",
                        "name": "Click Save",
                        "kind": "CLICK_UI_ELEMENT",
                        "message": "Click Save.",
                        "target": save_target,
                    },
                    {
                        "step_id": "s2",
                        "name": "Click Delete",
                        "kind": "CLICK_UI_ELEMENT",
                        "message": "Click Delete.",
                        "target": delete_target,
                    },
                ],
            },
        }
    )
    calls: list = []

    proposal = analyze_recording(
        AnalysisRequest(observation_draft()),
        allow_cloud=True,
        provider="gemini",
        credentials={"GEMINI_API_KEY": "fake-key"},
        poster=recording_poster(gemini_api_envelope(answer), calls),
    )

    assert [step.safety for step in proposal.workflow.steps] == [
        SafetyClass.REVERSIBLE,
        SafetyClass.DESTRUCTIVE,
    ]


def test_valid_cloud_draft_is_used_even_when_it_has_fewer_steps_than_local() -> None:
    """A clean cloud answer must not be discarded because local noise has more steps."""
    draft = RawDraft(
        "recording-cloud-wins",
        (
            RawDraftAction(
                1,
                "A Code.exe window opened: Visual Studio Code.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="Code.exe",
                window_title="Visual Studio Code",
                executable_path="C:/Program Files/App/Code.exe",
            ),
            RawDraftAction(
                2,
                "Click the 'Run' button in Visual Studio Code.",
                RecordedEventKind.MOUSE_CLICK,
                process_name="Code.exe",
                window_title="Visual Studio Code",
                executable_path="C:/Program Files/App/Code.exe",
                element=UIElementInfo(control_type="Button", name="Run", automation_id="run"),
            ),
            RawDraftAction(
                3,
                "The Code.exe window closed: Visual Studio Code.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="Code.exe",
                window_title="Visual Studio Code",
                executable_path="C:/Program Files/App/Code.exe",
            ),
        ),
    )
    calls: list = []

    proposal = analyze_recording(
        AnalysisRequest(draft),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k"}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    assert calls != []
    assert proposal.workflow.workflow_id == "ai-draft"
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]


def test_cloud_prompt_excludes_shell_search_events_and_clicks_after_close() -> None:
    notepad = (
        r"C:/Program Files/WindowsApps/Microsoft.WindowsNotepad_11.2609.11.0"
        r"_x64__8wekyb3d8bbwe/Notepad/Notepad.exe"
    )
    search = r"C:/Windows/SystemApps/MicrosoftWindows.Client.CBS_cw5n1h2txyewy/SearchHost.exe"
    draft = RawDraft(
        "recording-prompt",
        (
            RawDraftAction(
                1,
                "Switch to the 'Rechercher' window.",
                RecordedEventKind.WINDOW_FOCUS,
                process_name="SearchHost.exe",
                window_title="Rechercher",
            ),
            RawDraftAction(
                2,
                "Text input in Rechercher: 'note'.",
                RecordedEventKind.TEXT_INPUT,
                process_name="SearchHost.exe",
                window_title="Rechercher",
                executable_path=search,
                element=UIElementInfo(
                    automation_id="SearchTextBox",
                    control_type="Edit",
                    name="Zone de recherche",
                ),
                text="note",
            ),
            RawDraftAction(
                3,
                "A Notepad.exe window opened: Bloc-notes.",
                RecordedEventKind.WINDOW_OPEN,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
                executable_path=notepad,
            ),
            RawDraftAction(
                4,
                "Text input in Bloc-notes: 'hello'.",
                RecordedEventKind.TEXT_INPUT,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
                executable_path=notepad,
                element=UIElementInfo(
                    control_type="Document",
                    name="\u00c9diteur de texte",
                    class_name="RichEditD2DPT",
                ),
                text="hello",
            ),
            RawDraftAction(
                5,
                "The Notepad.exe window closed: Bloc-notes.",
                RecordedEventKind.WINDOW_CLOSE,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
                executable_path=notepad,
            ),
            RawDraftAction(
                6,
                "Click the 'Fermer' button in Bloc-notes.",
                RecordedEventKind.MOUSE_CLICK,
                process_name="Notepad.exe",
                window_title="Bloc-notes",
                executable_path=notepad,
                element=UIElementInfo(control_type="Button", name="Fermer"),
            ),
        ),
    )
    calls: list = []

    analyze_recording(
        AnalysisRequest(draft),
        allow_cloud=True,
        provider="gemini",
        credentials=FakeCredentials({"GEMINI_API_KEY": "k"}),
        poster=recording_poster(gemini_api_envelope(VALID_ANSWER), calls),
    )

    prompt = calls[0][2].decode("utf-8")
    assert "SearchHost" not in prompt
    assert "Zone de recherche" not in prompt
    assert "Fermer" not in prompt
    assert "hello" in prompt
