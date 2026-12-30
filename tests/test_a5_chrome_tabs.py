"""Tests for A5: Chrome new tab and choosing a search result by its site.

The Chrome DevTools surface is simulated with fake HTTP/WebSocket objects; no
real Chrome or desktop is touched.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from controller.service import WorkflowService, _DesktopSmartReplayProvider
from engine.desktop import approve_desktop_workflow
from engine.errors import ExecutionError, WorkflowValidationError
from engine.resolve import (
    Candidate,
    ClueKind,
    ResolutionContext,
    ResolutionDecision,
    SafetyClass,
    Surface,
    TargetDescriptor,
    resolve,
)
from engine.smart_replay import SmartReplay, SmartReplayOptions, UserAnswer
from engine.workflow import (
    StepDescriptor,
    StepKind,
    StepStatus,
    Workflow,
    WorkflowRunner,
    WorkflowStatus,
    WorkflowStep,
)
from integrations.chrome_devtools import (
    BrowserError,
    ChromeDevtoolsActions,
    DevtoolsHttp,
    _web_act_expression,
)
from integrations.chrome_web_adapter import (
    ChromeWebTargetAdapter,
    web_element_clues,
)
from storage.database import connect
from storage.history import ExecutionHistory

TEST_PORT = 51923
OLD_WS = f"ws://127.0.0.1:{TEST_PORT}/devtools/page/old"
NEW_WS = f"ws://127.0.0.1:{TEST_PORT}/devtools/page/new"


class FakeProcess:
    pid = 321

    def poll(self):
        return None

    def kill(self):
        self.killed = getattr(self, "killed", 0) + 1


class BrowserSessionStub:
    def __init__(self, process, port, profile_dir=None) -> None:
        self.process = process
        self.port = port
        self.profile_dir = profile_dir or Path()


class FakeHttp(DevtoolsHttp):
    def __init__(self, targets, new_tab_response=None, version=None) -> None:
        super().__init__(port=TEST_PORT)
        self.targets = list(targets)
        self.new_tab_response = new_tab_response or {}
        self.new_tab_calls: list[str] = []
        self.version_data = version or {"Browser": "Chrome/141.0"}

    def version(self) -> dict:
        return self.version_data

    def list_targets(self) -> list:
        return list(self.targets)

    def new_tab(self, url: str) -> dict:
        self.new_tab_calls.append(url)
        if isinstance(self.new_tab_response, Exception):
            raise self.new_tab_response
        response = dict(self.new_tab_response)
        target = {
            "type": "page",
            "id": response.get("id"),
            "title": "New tab",
            "url": url,
            "webSocketDebuggerUrl": response.get("webSocketDebuggerUrl"),
        }
        if target["id"] and target["webSocketDebuggerUrl"]:
            self.targets.append(target)
        return response


class ScriptedWs:
    """Consume one scripted Runtime.evaluate value per command."""

    def __init__(self, runtime_values: list, methods: list[str]) -> None:
        self._runtime_values = runtime_values
        self._methods = methods
        self._pending: list[dict] = []

    def send_json(self, message: dict) -> None:
        self._pending.append(message)

    def receive_json(self) -> dict:
        message = self._pending.pop(0)
        method = message.get("method", "")
        self._methods.append(method)
        if method == "Page.navigate":
            return {"id": message.get("id", 1), "result": {"frameId": "f1"}}
        if method == "Runtime.evaluate":
            if not self._runtime_values:
                raise RuntimeError("no scripted runtime response left")
            value = self._runtime_values.pop(0)
            return {"id": message.get("id", 1), "result": {"result": value}}
        raise RuntimeError("unexpected method " + method)

    def close(self) -> None:
        return None


def page_target(page_id="page-old", url="about:blank", ws=OLD_WS, title="Old"):
    return {
        "type": "page",
        "id": page_id,
        "title": title,
        "url": url,
        "webSocketDebuggerUrl": ws,
    }


def make_actions(
    targets,
    runtime_values,
    *,
    new_tab_response=None,
    profile_dir=None,
):
    http = FakeHttp(targets, new_tab_response=new_tab_response)
    ws_urls: list[str] = []
    methods: list[str] = []

    def ws_factory(url: str) -> ScriptedWs:
        ws_urls.append(url)
        return ScriptedWs(runtime_values, methods)

    actions = ChromeDevtoolsActions(http_factory=lambda port: http, ws_factory=ws_factory)
    actions._sessions[TEST_PORT] = BrowserSessionStub(FakeProcess(), TEST_PORT, profile_dir)
    return actions, http, ws_urls, methods


def target(**extra):
    return {"browser": {"cdp_port": TEST_PORT}, **extra}


# ------------------------------------------------------------ validation


def test_navigate_accepts_new_tab_boolean_and_rejects_bad_values() -> None:
    ok = WorkflowStep(
        "nav",
        "Nav",
        StepKind.NAVIGATE_BROWSER,
        "Loaded.",
        target=json.dumps(target(url="http://127.0.0.1:8000/", new_tab=True)),
        safety=SafetyClass.REVERSIBLE,
    )
    WorkflowRunner.validate(Workflow("w", "W", (ok,)))
    bad = WorkflowStep(
        "nav",
        "Nav",
        StepKind.NAVIGATE_BROWSER,
        "Loaded.",
        target=json.dumps(target(url="http://127.0.0.1:8000/", new_tab="yes")),
        safety=SafetyClass.REVERSIBLE,
    )
    with pytest.raises(WorkflowValidationError, match="new_tab must be true or false"):
        WorkflowRunner.validate(Workflow("w", "W", (bad,)))


# ------------------------------------------------------- tab and page APIs


def test_new_tab_uses_the_devtools_tab_api_and_becomes_the_active_tab() -> None:
    url = "http://127.0.0.1:9000/search?q=invoice"
    actions, http, ws_urls, _ = make_actions(
        [page_target()],
        [{"href": url, "title": "Search", "readyState": "complete"}],
        new_tab_response={"id": "page-new", "webSocketDebuggerUrl": NEW_WS},
    )
    result = actions.navigate(json.dumps(target(url=url, new_tab=True)))
    assert result.status is StepStatus.SUCCEEDED
    assert http.new_tab_calls == [url]
    assert "new_tab=true" in result.evidence
    assert actions._sessions[TEST_PORT].active_target_id == "page-new"
    assert NEW_WS in ws_urls

    inspected = actions.inspect_page(json.dumps(target()))
    assert inspected.status is StepStatus.SUCCEEDED
    assert any("url=" + url in line for line in inspected.evidence)


def test_new_tab_failure_is_a_structured_refusal() -> None:
    actions, http, _, _ = make_actions(
        [page_target()],
        [],
        new_tab_response=OSError("endpoint unavailable"),
    )
    result = actions.navigate(json.dumps(target(url="http://127.0.0.1:9000/search", new_tab=True)))
    assert result.status is StepStatus.FAILED
    assert "could not open a new tab" in result.message
    assert http.new_tab_calls == ["http://127.0.0.1:9000/search"]


def test_new_tab_without_identity_fails_closed() -> None:
    actions, _, _, _ = make_actions(
        [page_target()],
        [],
        new_tab_response={},
    )
    result = actions.navigate(json.dumps(target(url="http://127.0.0.1:9000/search", new_tab=True)))
    assert result.status is StepStatus.FAILED
    assert "did not identify the new tab" in result.message


def test_ambiguous_pages_still_refuse_without_an_active_tab() -> None:
    actions, _, _, _ = make_actions(
        [page_target("page-1"), page_target("page-2", ws=NEW_WS)],
        [],
    )
    with pytest.raises(ExecutionError, match="More than one page"):
        actions.inspect_page(json.dumps(target()))


def test_active_tab_that_disappears_is_refused() -> None:
    url = "http://127.0.0.1:9000/search?q=invoice"
    actions, http, _, _ = make_actions(
        [page_target()],
        [{"href": url, "title": "Search", "readyState": "complete"}],
        new_tab_response={"id": "page-new", "webSocketDebuggerUrl": NEW_WS},
    )
    result = actions.navigate(json.dumps(target(url=url, new_tab=True)))
    assert result.status is StepStatus.SUCCEEDED
    http.targets[:] = [item for item in http.targets if item.get("id") != "page-new"]
    with pytest.raises(ExecutionError, match="selected tab is no longer open"):
        actions.inspect_page(json.dumps(target()))


def test_dom_id_recheck_still_enforces_recorded_site() -> None:
    expression = _web_act_expression(
        {
            "dom_id": "result-1",
            "role": "a",
            "name": "Invoice 1042",
            "container": "",
            "domain": "billing.example.com",
        },
        "click",
        "",
    )
    assert "record.domain === identity.domain" in expression
    assert "identity.dom_id === record.dom_id" not in expression
    assert "record.dom_id === identity.dom_id && domainOk" in expression


# ------------------------------------------------- resolver integration


def result_record(
    *, name="Invoice 1042", domain="billing.example.com", role="a", container="Results"
):
    return {
        "dom_id": "",
        "role": role,
        "name": name,
        "container": container,
        "domain": domain,
        "enabled": True,
    }


def descriptor_for(record) -> StepDescriptor:
    clues = tuple(
        clue
        for clue in web_element_clues(record)
        if clue.kind
        in {
            ClueKind.DOMAIN,
            ClueKind.NAME,
            ClueKind.ROLE,
            ClueKind.CONTAINER_TEXT,
        }
    )
    return StepDescriptor(surface=Surface.WEB, clues=clues)


def web_step(descriptor, *, interaction="click", text=None) -> WorkflowStep:
    extra = {"interaction": interaction}
    if text is not None:
        extra["text"] = text
    return WorkflowStep(
        "open-result",
        "Open invoice 1042",
        StepKind.INTERACT_PAGE_ELEMENT,
        "The result was clicked.",
        target=json.dumps(target(selector="a", **extra)),
        descriptor=descriptor,
        safety=SafetyClass.REVERSIBLE,
    )


class FakeWebProvider:
    def __init__(self, records=None, error=None, outcomes=None):
        self.records = records or []
        self.error = error
        self.outcomes = list(outcomes or [])
        self.actions: list[dict] = []

    def web_page_elements(self, target_json: str):
        if self.error is not None:
            raise self.error
        return list(self.records)

    def web_perform_action(self, target_json, identity, action, text):
        self.actions.append({"identity": identity, "action": action, "text": text})
        if self.outcomes:
            return self.outcomes.pop(0)
        if action == "click":
            return {"count": 1, "clicked": True}
        return {"count": 1, "typed": True, "readback": text}

    def web_page_observation(self, target_json: str) -> str:
        return "Search results"


def run_replay(step, provider, *, options=None):
    adapter = ChromeWebTargetAdapter(provider, step.target or "")
    replay = SmartReplay(adapter, options or SmartReplayOptions(enabled=True))
    run = WorkflowRunner().run(Workflow("w", "W", (step,)), smart_replay=replay)
    return run, provider


def test_result_is_chosen_by_site_when_order_changes() -> None:
    recorded = result_record()
    descriptor = descriptor_for(recorded)
    # The wanted result moved and a same-named result from another site now
    # sits in the recorded position.
    reordered = [
        result_record(domain="ads.example.net"),
        result_record(domain="billing.example.com"),
    ]
    provider = FakeWebProvider(records=reordered)
    run, _ = run_replay(web_step(descriptor), provider)
    assert run.status is WorkflowStatus.SUCCEEDED
    assert len(provider.actions) == 1
    assert provider.actions[0]["identity"]["domain"] == "billing.example.com"
    assert provider.actions[0]["action"] == "click"
    assert run.results[0].resolution is not None
    assert run.results[0].resolution.decision == "RESOLVED"


def test_search_typing_and_site_result_choice_work_through_smart_replay() -> None:
    search_input = {
        "dom_id": "",
        "role": "input",
        "name": "Search",
        "container": "Search",
        "domain": "127.0.0.1",
        "enabled": True,
    }
    wanted = result_record()
    provider = FakeWebProvider(
        records=[search_input, result_record(domain="ads.example.net"), wanted]
    )
    search_descriptor = descriptor_for(search_input)
    type_step = WorkflowStep(
        "type-search",
        "Type invoice in search",
        StepKind.INTERACT_PAGE_ELEMENT,
        "The search term was entered.",
        target=json.dumps(target(selector="input", interaction="type", text="invoice")),
        descriptor=search_descriptor,
        safety=SafetyClass.REVERSIBLE,
    )
    click_step = web_step(descriptor_for(wanted))
    adapter = ChromeWebTargetAdapter(provider, type_step.target or "")
    replay = SmartReplay(adapter, SmartReplayOptions(enabled=True))
    # Each step builds its own adapter in the controller; drive the two steps
    # sequentially through the same runner and a shared fake page provider.
    first = WorkflowRunner().run(Workflow("w1", "W1", (type_step,)), smart_replay=replay)
    assert first.status is WorkflowStatus.SUCCEEDED
    second = WorkflowRunner().run(
        Workflow("w2", "W2", (click_step,)),
        smart_replay=SmartReplay(
            ChromeWebTargetAdapter(provider, click_step.target or ""),
            SmartReplayOptions(enabled=True),
        ),
    )
    assert second.status is WorkflowStatus.SUCCEEDED
    assert [action["action"] for action in provider.actions] == ["type", "click"]
    assert provider.actions[0]["text"] == "invoice"
    assert provider.actions[0]["identity"]["name"] == "Search"
    assert provider.actions[1]["identity"]["domain"] == "billing.example.com"
    assert "typed=true" not in " ".join(first.results[0].evidence)
    assert "readback_confirmed=true" in " ".join(first.results[0].evidence)
    assert "invoice" not in first.results[0].message + " ".join(first.results[0].evidence)


def test_same_name_without_site_identity_is_not_selected_by_guessing() -> None:
    recorded = result_record()
    descriptor = descriptor_for(recorded)
    # Same name, role and container, but the site identity is unavailable.
    records = [
        result_record(domain=""),
        result_record(domain=""),
    ]
    provider = FakeWebProvider(records=records)
    run, _ = run_replay(web_step(descriptor), provider)
    assert run.status is WorkflowStatus.FAILED
    assert provider.actions == []
    assert "Nothing was clicked" in run.results[0].message


def test_devtools_unavailable_stops_instead_of_using_the_selector() -> None:
    recorded = result_record()
    provider = FakeWebProvider(error=BrowserError("connection closed"))
    run, _ = run_replay(web_step(descriptor_for(recorded)), provider)
    assert run.status is WorkflowStatus.FAILED
    assert provider.actions == []
    assert "through DevTools" in run.results[0].message
    assert "stopped instead of guessing" in run.results[0].message


def test_ambiguous_site_results_stop_without_clicking() -> None:
    descriptor = descriptor_for(result_record())
    provider = FakeWebProvider(
        records=[result_record(), result_record()],
    )
    run, _ = run_replay(web_step(descriptor), provider)
    assert run.status is WorkflowStatus.FAILED
    assert provider.actions == []
    assert "Nothing was clicked" in run.results[0].message


def test_ambiguous_site_results_can_ask_a_person_before_acting() -> None:
    descriptor = descriptor_for(result_record())
    provider = FakeWebProvider(records=[result_record(), result_record()])
    questions = []

    def ask(question):
        questions.append(question)
        return UserAnswer.APPROVE

    options = SmartReplayOptions(enabled=True, ask_user=ask)
    run, _ = run_replay(web_step(descriptor), provider, options=options)
    assert len(questions) == 1
    assert len(provider.actions) == 1
    assert provider.actions[0]["identity"]["domain"] == "billing.example.com"
    assert run.status is WorkflowStatus.SUCCEEDED
    assert run.results[0].resolution is not None
    assert run.results[0].resolution.decision == "ASK_USER"


def test_resolver_with_domain_only_still_requires_identity_confidence() -> None:
    domain_clue = next(
        clue for clue in web_element_clues(result_record()) if clue.kind is ClueKind.DOMAIN
    )
    # Domain scopes candidates but adds no identity score, so a low-confidence
    # match must still ask/stop instead of acting on the site clue alone.
    descriptors = (domain_clue,)
    candidates = tuple(
        Candidate(f"c-{i}", web_element_clues(record))
        for i, record in enumerate([result_record(), result_record(domain="ads.example.net")])
    )
    resolution = resolve(
        TargetDescriptor(Surface.WEB, descriptors, SafetyClass.REVERSIBLE),
        candidates,
        ResolutionContext(unattended=False),
        intent="Open result",
    )
    assert resolution.decision is ResolutionDecision.ASK_USER


# ------------------------------------------------------- adapter refusals


def test_adapter_refuses_stale_disabled_and_ambiguous_elements() -> None:
    step = web_step(descriptor_for(result_record()))
    candidate = Candidate("web-1", web_element_clues(result_record(), ordinal=1))

    stale = ChromeWebTargetAdapter(FakeWebProvider(outcomes=[{"count": 0}]), step.target or "")
    result = stale.perform(step, candidate)
    assert result.status is StepStatus.FAILED
    assert "no longer on the page" in result.message

    ambiguous = ChromeWebTargetAdapter(FakeWebProvider(outcomes=[{"count": 2}]), step.target or "")
    result = ambiguous.perform(step, candidate)
    assert result.status is StepStatus.FAILED
    assert "refused rather than guessing" in result.message

    disabled = ChromeWebTargetAdapter(
        FakeWebProvider(outcomes=[{"count": 1, "refused": "disabled"}]),
        step.target or "",
    )
    result = disabled.perform(step, candidate)
    assert result.status is StepStatus.FAILED
    assert "disabled" in result.message


def test_adapter_typing_refuses_passwords_and_bad_readback() -> None:
    step = web_step(descriptor_for(result_record()), interaction="type", text="secret")
    candidate = Candidate("web-1", web_element_clues(result_record(), ordinal=1))

    password = ChromeWebTargetAdapter(
        FakeWebProvider(outcomes=[{"count": 1, "refused": "password"}]),
        step.target or "",
    )
    result = password.perform(step, candidate)
    assert result.status is StepStatus.FAILED
    assert "password field" in result.message
    assert "secret" not in result.message + " ".join(result.evidence)

    mismatch = ChromeWebTargetAdapter(
        FakeWebProvider(outcomes=[{"count": 1, "typed": True, "readback": "other"}]),
        step.target or "",
    )
    result = mismatch.perform(step, candidate)
    assert result.status is StepStatus.FAILED
    assert "readback_confirmed=false" in result.evidence

    confirmed = ChromeWebTargetAdapter(
        FakeWebProvider(outcomes=[{"count": 1, "typed": True, "readback": "secret"}]),
        step.target or "",
    )
    result = confirmed.perform(step, candidate)
    assert result.status is StepStatus.SUCCEEDED
    assert "readback_confirmed=true" in result.evidence
    assert "chars=6" in result.evidence
    assert "secret" not in result.message + " ".join(result.evidence)


# ------------------------------------------------------- controller wiring


def test_web_descriptor_without_devtools_provider_stops() -> None:
    provider = _DesktopSmartReplayProvider(browser_actions=object())
    step = web_step(descriptor_for(result_record()))
    assert provider.handles(step) is True
    result = provider.run_step(step, lambda: False)
    assert result.status is StepStatus.FAILED
    assert "No Chrome DevTools provider" in result.message
    assert "Nothing was clicked" in result.message


def test_controller_with_smart_replay_off_uses_deterministic_selector(tmp_path) -> None:
    runtime_values = [{"count": 1, "clicked": True}]
    actions, _, _, methods = make_actions(
        [page_target()],
        runtime_values,
        profile_dir=tmp_path / "profile",
    )
    (tmp_path / "profile").mkdir()
    click = web_step(descriptor_for(result_record()))
    workflow = Workflow("a5-off", "A5 off", (click,))
    approval = approve_desktop_workflow(workflow)
    service = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=object(),
        browser_actions=actions,
        window_inspector=lambda _target: (),
        ui_element_inspector=lambda _target: (),
        kill_switch=object(),
        app_data_dir=tmp_path,
    )

    run = service.run_desktop_approved(approval)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert run.results[0].resolution is None
    assert runtime_values == []
    assert methods == ["Runtime.evaluate"]


def test_controller_runs_new_tab_and_site_resolution_behind_flag(tmp_path) -> None:
    search_url = "http://127.0.0.1:9000/search?q=invoice"
    records = [
        result_record(domain="ads.example.net"),
        result_record(domain="billing.example.com"),
    ]
    runtime_values = [
        {"href": search_url, "title": "Search", "readyState": "complete"},
        records,
        {"count": 1, "clicked": True},
    ]
    actions, http, ws_urls, methods = make_actions(
        [page_target("page-old", "about:blank")],
        runtime_values,
        new_tab_response={"id": "page-new", "webSocketDebuggerUrl": NEW_WS},
        profile_dir=tmp_path / "profile",
    )
    (tmp_path / "profile").mkdir()
    navigate = WorkflowStep(
        "open-search",
        "Open search",
        StepKind.NAVIGATE_BROWSER,
        "Search opened.",
        target=json.dumps(target(url=search_url, new_tab=True)),
        safety=SafetyClass.REVERSIBLE,
    )
    click = web_step(descriptor_for(result_record()))
    workflow = Workflow("a5-flow", "A5 flow", (navigate, click))
    approval = approve_desktop_workflow(workflow)
    service = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=object(),
        browser_actions=actions,
        window_inspector=lambda _target: (),
        ui_element_inspector=lambda _target: (),
        kill_switch=object(),
        app_data_dir=tmp_path,
    )
    service.set_smart_replay_enabled(True)

    run = service.run_desktop_approved(approval)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert http.new_tab_calls == [search_url]
    assert "new_tab=true" in " ".join(run.results[0].evidence)
    assert "clicked=true" in " ".join(run.results[1].evidence)
    assert run.results[1].resolution is not None
    assert run.results[1].resolution.decision == "RESOLVED"
    assert NEW_WS in ws_urls
    assert "Runtime.evaluate" in methods
    assert Path(tmp_path / "profile").exists() is False
