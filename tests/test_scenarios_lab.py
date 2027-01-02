"""The headless scenario lab: record on A, replay on B/C/D, count outcomes.

Both surfaces are real: the web scenarios run against a local HTTP server and
the Qt scenarios against an offscreen widget tree. No browser is launched and
nothing touches the real desktop.
"""

from __future__ import annotations

import pytest

from engine.resolve import Candidate, Clue, ClueKind, SafetyClass, Surface, TargetDescriptor
from engine.resolve.models import POSITION_HINT_TOLERANCE_PX
from tests.scenarios.catalog import qt_cases, web_cases
from tests.scenarios.lab import (
    run_matrix,
    run_matrix_through_smart_replay,
    run_scenario,
)
from tests.scenarios.model import Expectation, Intent, LabReport, LabSurface, Scenario, Variant


def test_web_scenarios_meet_expectations_without_wrong_actions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with web_cases() as cases:
        report = run_matrix(cases)

    with capsys.disabled():
        print("\n[web]")
        print(report.summary())

    assert report.wrong_actions == 0, [result.line for result in report.failures]
    assert not report.failures, [result.line for result in report.failures]
    assert report.pass_rate == 1.0


def test_qt_scenarios_meet_expectations_without_wrong_actions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with qt_cases() as cases:
        report = run_matrix(cases)

    with capsys.disabled():
        print("\n[qt]")
        print(report.summary())

    assert report.wrong_actions == 0, [result.line for result in report.failures]
    assert not report.failures, [result.line for result in report.failures]
    assert report.pass_rate == 1.0


def test_the_matrix_covers_every_expected_outcome() -> None:
    with web_cases() as web, qt_cases() as qt:
        report = run_matrix([*web, *qt])

    assert {result.expectation.value for result in report.results} == {
        "SUCCESS",
        "ASKS_USER",
        "SAFE_FAILURE",
    }
    assert report.wrong_actions == 0
    assert report.prompts > 0
    assert len(report.results) >= 15


def test_the_web_matrix_is_unchanged_through_the_flag_gated_integration(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with web_cases() as cases:
        report = run_matrix_through_smart_replay(cases)

    with capsys.disabled():
        print("\n[web via smart replay]")
        print(report.summary())

    assert report.wrong_actions == 0, [result.line for result in report.failures]
    assert not report.failures, [result.line for result in report.failures]


def test_the_qt_matrix_is_unchanged_through_the_flag_gated_integration(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with qt_cases() as cases:
        report = run_matrix_through_smart_replay(cases)

    with capsys.disabled():
        print("\n[qt via smart replay]")
        print(report.summary())

    assert report.wrong_actions == 0, [result.line for result in report.failures]
    assert not report.failures, [result.line for result in report.failures]


def _case(cases, scenario_id: str):  # type: ignore[no-untyped-def]
    return next(
        (scenario, adapter) for scenario, adapter in cases if scenario.scenario_id == scenario_id
    )


def test_the_chrome_case_really_pushes_the_plus_further_than_the_recording() -> None:
    with qt_cases() as cases:
        scenario, adapter = _case(cases, "qt-chrome-tabs-push-plus")
        recorded = scenario.intent.descriptor
        recorded_ordinal = next(
            int(clue.value) for clue in recorded.clues if clue.kind is ClueKind.ORDINAL
        )
        adapter.prepare("B")
        moved = next(
            candidate
            for candidate in adapter.snapshot("B", scenario.intent.row_rule)
            if candidate.candidate_id == adapter.truth_id("B")
        )

    assert recorded.position_hint is not None
    assert moved.position is not None
    assert moved.position[0] - recorded.position_hint[0] > POSITION_HINT_TOLERANCE_PX
    assert moved.ordinal != recorded_ordinal


def test_the_web_case_really_puts_the_result_below_the_adverts() -> None:
    with web_cases() as cases:
        scenario, adapter = _case(cases, "web-result-below-ads")
        adapter.prepare("A")
        before = next(
            candidate
            for candidate in adapter.snapshot("A", scenario.intent.row_rule)
            if candidate.candidate_id == adapter.truth_id("A")
        )
        adapter.prepare("B")
        after = next(
            candidate
            for candidate in adapter.snapshot("B", scenario.intent.row_rule)
            if candidate.candidate_id == adapter.truth_id("B")
        )

    assert before.position is not None
    assert after.position is not None
    assert after.ordinal > before.ordinal
    assert after.position[1] - before.position[1] > POSITION_HINT_TOLERANCE_PX


class _WrongElementAdapter:
    """A deliberately bad adapter: it always offers one element that is not the target."""

    def prepare(self, variant: str) -> None:
        self._variant = variant

    def snapshot(self, variant: str, row_rule: str | None) -> tuple[Candidate, ...]:
        del variant, row_rule
        return (Candidate("not-the-target", (Clue(ClueKind.NAME, "Save", "name"),)),)

    def truth_id(self, variant: str) -> str | None:
        del variant
        return "wanted"

    def perform(self, candidate: Candidate) -> None:
        self._performed = candidate.candidate_id

    def observe(self) -> str:
        return "action=not-the-target"


def test_the_lab_counts_a_wrong_action_and_fails_the_variant() -> None:
    """The metric must be able to fail, or the green matrix means nothing."""
    scenario = Scenario(
        "self-check",
        LabSurface.DESKTOP,
        "A",
        Intent(
            "step",
            "Save",
            TargetDescriptor(
                surface=Surface.DESKTOP,
                clues=(Clue(ClueKind.NAME, "Save", "name"),),
                safety=SafetyClass.REVERSIBLE,
            ),
            "action=wanted",
        ),
        (Variant("B", Expectation.SUCCESS),),
    )

    result = run_scenario(scenario, _WrongElementAdapter())[0]

    assert result.acted
    assert result.wrong_action
    assert result.postcondition_met is False
    assert not result.passed
    assert LabReport((result,)).wrong_actions == 1
    assert LabReport((result,)).pass_rate == 0.0
