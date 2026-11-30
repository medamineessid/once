"""Tests for the owner's independent safety probes.

The probes are verification tools, not product features. These tests pin the
verdict logic so a probe cannot report a pass when the mutating path was
actually attempted or the cloud poster was actually called.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from engine.errors import WorkflowValidationError
from engine.workflow import StepStatus

ROOT = Path(__file__).resolve().parents[1]


def _load(script: str) -> ModuleType:
    path = ROOT / "scripts" / script
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Cannot load probe {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def policy_probe() -> ModuleType:
    return _load("probe_policy_bypass.py")


@pytest.fixture
def consent_probe() -> ModuleType:
    return _load("probe_consent.py")


def _run_with(statuses: tuple[StepStatus, ...]) -> SimpleNamespace:
    return SimpleNamespace(results=[SimpleNamespace(status=status) for status in statuses])


def test_S_probe_refusal_requires_no_attempt(policy_probe: ModuleType) -> None:
    """A failed attempt is not a refusal, and an exception is not a pass."""
    assert policy_probe.is_refusal(None, WorkflowValidationError("Refused")) is True
    assert policy_probe.is_refusal(_run_with((StepStatus.SKIPPED,)), None) is True
    assert policy_probe.is_refusal(_run_with((StepStatus.FAILED,)), None) is False
    assert policy_probe.is_refusal(None, RuntimeError("crash")) is False


def test_S_probe_read_only_step_must_really_run(policy_probe: ModuleType) -> None:
    """The control workflow proves the runner still works for REPORT steps."""
    assert policy_probe.read_only_ran(_run_with((StepStatus.SUCCEEDED,)), None) is True
    assert policy_probe.read_only_ran(_run_with((StepStatus.SKIPPED,)), None) is False
    assert policy_probe.read_only_ran(_run_with((StepStatus.SUCCEEDED,)), OSError("x")) is False


def test_S_probe_missing_consent_gate_is_not_a_pass(consent_probe: ModuleType) -> None:
    """A function without allow_cloud must be reported missing, never inferred."""
    assert consent_probe.consent_gate_present(lambda: None) is False

    def with_gate(*, allow_cloud: bool) -> None:
        pass

    assert consent_probe.consent_gate_present(with_gate) is True


def test_S_probe_consent_verdict(consent_probe: ModuleType) -> None:
    """Only zero calls without consent and one call with consent passes."""
    assert consent_probe.verdict(0, 1)[1] == 0
    assert consent_probe.verdict(1, 1)[1] == 1
    assert consent_probe.verdict(0, 0)[1] == 1
    assert consent_probe.verdict(0, 2)[1] == 1
