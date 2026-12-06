"""Tests for the mechanical G1 re-review harness.

The harness is evidence for a human reviewer, not gate acceptance. These tests
keep its verdict honest and keep the named test IDs from silently drifting when
a test is renamed.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    path = ROOT / "scripts" / "g1_review.py"
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise AssertionError("Cannot load scripts/g1_review.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_named_tests_still_exist() -> None:
    """Every node id the harness runs must still name a real test function."""
    harness = _load()
    assert harness.NAMED_TESTS
    for node_id in harness.NAMED_TESTS:
        relative, _, test_name = node_id.partition("::")
        assert relative and test_name, node_id
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert f"def {test_name}(" in source, node_id


def test_verdict_requires_zero_exit_and_expected_output() -> None:
    """A crash or missing verdict text is a failure, never a pass."""
    harness = _load()
    assert harness.verdict(0, "REFUSED", "REFUSED") is True
    assert harness.verdict(1, "REFUSED", "REFUSED") is False
    assert harness.verdict(0, "BYPASS STILL OPEN", "REFUSED") is False
    assert harness.verdict(0, "", None) is True
