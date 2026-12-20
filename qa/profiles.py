"""Suite profiles for the Once QA framework.

Profiles select existing tests and the new layered QA tests. They never
silently enable real-desktop tests: every non-desktop profile deselects the
four opt-in node IDs and strips the opt-in environment variables from the
child process.
"""

from __future__ import annotations

from dataclasses import dataclass

REAL_DESKTOP_TESTS: tuple[str, ...] = (
    "tests/test_app_starts.py::test_real_desktop_notepad_round_trip",
    "tests/test_smart_replay_real_desktop.py::"
    "test_saved_approved_workflow_resolves_after_the_target_moves",
    "tests/test_uia_adapter.py::test_a_real_window_offers_candidates_and_refuses_an_unknown_target",
    "tests/test_uia_adapter.py::test_a_real_calculator_control_is_found_after_the_layout_changes",
)

FAQ_LAYER_TESTS: tuple[str, ...] = (
    "tests/test_qa_framework.py",
    "tests/test_qa_contract_layer.py",
    "tests/test_qa_integration_layer.py",
    "tests/test_qa_safety_layer.py",
    "tests/test_qa_resilience_layer.py",
    "tests/test_qa_property_layer.py",
    "tests/test_qa_state_machine_layer.py",
    "tests/test_qa_adversarial_regressions.py",
    "tests/test_qa_git_attribution_regressions.py",
    "tests/test_qa_report_junit_skip_regressions.py",
)


@dataclass(frozen=True)
class SuiteSpec:
    """One runnable pytest suite."""

    name: str
    pytest_args: tuple[str, ...]
    description: str
    coverage: bool = False
    requires_real_desktop: bool = False
    allow_skips: bool = False
    timeout_seconds: int = 1800
    is_aggregate: bool = False


def _deselect_real_desktop() -> tuple[str, ...]:
    args: list[str] = []
    for node_id in REAL_DESKTOP_TESTS:
        args.extend(("--deselect", node_id))
    return tuple(args)


FAST_TESTS: tuple[str, ...] = (
    *FAQ_LAYER_TESTS,
    "tests/test_architecture.py",
    "tests/test_safety_interface.py",
    "tests/test_safety_invariants.py",
    "tests/test_step_schema.py",
    "tests/test_workflow.py",
    "tests/test_replay.py",
    "tests/test_fixtures.py",
)

INTEGRATION_TESTS: tuple[str, ...] = (
    "tests/test_qa_integration_layer.py",
    "tests/test_controller_service.py",
    "tests/test_approvals.py",
    "tests/test_database_uri.py",
    "tests/test_migrations.py",
    "tests/test_history.py",
    "tests/test_desktop_controller.py",
    "tests/test_repair.py",
    "tests/test_verifier_history.py",
    "tests/test_workflow_storage.py",
)

SAFETY_TESTS: tuple[str, ...] = (
    "tests/test_qa_framework.py",
    "tests/test_qa_safety_layer.py",
    "tests/test_qa_property_layer.py",
    "tests/test_qa_adversarial_regressions.py",
    "tests/test_qa_git_attribution_regressions.py",
    "tests/test_qa_report_junit_skip_regressions.py",
    "tests/test_architecture.py",
    "tests/test_safety_invariants.py",
    "tests/test_safety_interface.py",
    "tests/test_safety_class.py",
    "tests/test_desktop_engine.py",
    "tests/test_desktop_controller.py",
    "tests/test_run_path_policy.py",
    "tests/test_storage_safety.py",
    "tests/test_recorder.py",
    "tests/test_recorder_storage.py",
    "tests/test_consent.py",
    "tests/test_verifier.py",
    "tests/test_step_schema.py",
    "tests/test_workflow_validation.py",
    "tests/test_pick_mode.py",
)

_FAST = SuiteSpec(
    name="fast",
    pytest_args=FAST_TESTS,
    description=(
        "Fast unit, contract, property, state-machine and architecture checks; no real desktop."
    ),
)
_INTEGRATION = SuiteSpec(
    name="integration",
    pytest_args=INTEGRATION_TESTS,
    description="Controller, storage, persistence and integration-boundary checks.",
)
_SAFETY = SuiteSpec(
    name="safety",
    pytest_args=SAFETY_TESTS,
    description="Safety, security, approval-gate, redaction and policy checks.",
)
_EXTENDED = SuiteSpec(
    name="extended",
    pytest_args=("tests", *_deselect_real_desktop()),
    description=("Complete automated suite with coverage, minus the opt-in real-desktop tests."),
    coverage=True,
    timeout_seconds=900,
)
_REAL_DESKTOP = SuiteSpec(
    name="real-desktop",
    pytest_args=REAL_DESKTOP_TESTS,
    description=(
        "Isolated opt-in real-desktop Windows lab. Requires ONCE_REAL_DESKTOP=1 "
        "and explicit consent; skipped elsewhere."
    ),
    requires_real_desktop=True,
    timeout_seconds=900,
)
_RELEASE = SuiteSpec(
    name="release",
    pytest_args=(),
    description=(
        "Aggregate release profile: fast, integration, safety, extended plus "
        "real-desktop evidence from an explicit opt-in run."
    ),
    coverage=True,
    requires_real_desktop=True,
    is_aggregate=True,
)

PROFILES: dict[str, SuiteSpec] = {
    "fast": _FAST,
    "integration": _INTEGRATION,
    "safety": _SAFETY,
    "extended": _EXTENDED,
    "real-desktop": _REAL_DESKTOP,
    "release": _RELEASE,
}

RELEASE_MEMBERS: tuple[str, ...] = ("fast", "integration", "safety", "extended")
REQUIRED_RELEASE_PROFILES: tuple[str, ...] = (*RELEASE_MEMBERS, "real-desktop")


class UnknownProfileError(ValueError):
    """Raised when a profile name is not part of the QA profile registry."""

    def __init__(self, name: str) -> None:
        self.name = name
        known = ", ".join(sorted(PROFILES))
        super().__init__(f"Unknown QA profile {name!r}. Known profiles: {known}.")


def get_profile(name: str) -> SuiteSpec:
    """Return the profile named ``name`` or raise a clear error."""
    try:
        return PROFILES[name]
    except KeyError as error:
        raise UnknownProfileError(name) from error


def describe_profiles() -> tuple[dict[str, object], ...]:
    """Describe every profile for CLI/help/reporting output."""
    return tuple(
        {
            "name": spec.name,
            "description": spec.description,
            "coverage": spec.coverage,
            "requires_real_desktop": spec.requires_real_desktop,
            "allow_skips": spec.allow_skips,
            "is_aggregate": spec.is_aggregate,
        }
        for spec in PROFILES.values()
    )
