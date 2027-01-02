"""Guard the gate freeze head and the docs-head read rule.

A docs correction after a code freeze lives on ``pilot/integration``, not inside
the frozen commit. Issue #132 showed the trap: a runner checked out ``e3e6c70``
detached and found the run sheet and task brief in that commit still named
``fed15d9``. These checks keep the authoritative head and every active gate doc
aligned and require the docs-head pointer so the same trap cannot return.

Issue of 2026-12-25: the sheets and briefs agreed on ``421070b``, but two plan
pages on the same docs head still told a runner to check out the superseded
``6585635``. A collaborator prepared a worktree there and asked which revision to
use. The plans are now guarded too.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "docs_recovery" / "GATE_FREEZE.md"
ACTIVE_DOCS = (
    ROOT / "docs" / "RUN_SHEET_G2.md",
    ROOT / "docs" / "RUN_SHEET_G3.md",
    ROOT / "docs" / "RUN_SHEET_G4.md",
    ROOT / "tasks" / "TASK-025.md",
    ROOT / "tasks" / "TASK-026.md",
)
PLAN_DOCS = (
    ROOT / "docs_recovery" / "NEXT_WINDOW_PLAN.md",
    ROOT / "docs_recovery" / "ACCELERATION_PLAN_2026-12-21.md",
)
G2_SHEET = ROOT / "docs" / "RUN_SHEET_G2.md"
HEAD_RE = re.compile(r"Authoritative frozen code head:\s*`([0-9a-f]{7,40})`")
FULL_HASH_RE = re.compile(r"Authoritative frozen code head:.*`([0-9a-f]{40})`")
DETACH_RE = re.compile(r"git switch --detach ([0-9a-f]{7,40})")
# An instruction that names the head a reader must use. 2026-12-25: two plan
# pages still named the superseded head `6585635`, so User 2 prepared a worktree
# on it and asked which revision to use. These instructions are now guarded.
PLAN_HEAD_RE = re.compile(
    r"(?:the frozen head|the head pasted in the record is|Frozen code head:)\s*`?([0-9a-f]{7,40})"
)
CODE_AFTER_FREEZE_MARK = "**Code after the freeze.**"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _head() -> str:
    match = HEAD_RE.search(_read(FREEZE))
    assert match, "docs_recovery/GATE_FREEZE.md has no authoritative frozen code head"
    return match.group(1)


def test_freeze_declares_a_full_authoritative_hash() -> None:
    assert FULL_HASH_RE.search(_read(FREEZE)), (
        "GATE_FREEZE.md must declare a full 40-character authoritative code hash"
    )


def test_freeze_doc_points_at_the_docs_head_rule() -> None:
    text = _read(FREEZE)
    assert "origin/pilot/integration" in text
    assert "git switch --detach" in text


def test_every_plan_names_only_the_authoritative_head() -> None:
    short_head = _head()[:7]
    problems: list[str] = []
    for path in PLAN_DOCS:
        name = path.relative_to(ROOT).as_posix()
        text = _read(path)
        if f"`{short_head}`" not in text:
            problems.append(f"{name} does not name frozen head `{short_head}`")
        for found in DETACH_RE.findall(text):
            if not found.startswith(short_head):
                problems.append(f"{name} checks out {found}, not {short_head}")
        for found in PLAN_HEAD_RE.findall(text):
            if not found.startswith(short_head):
                problems.append(f"{name} tells a runner to use {found}, not {short_head}")
    assert not problems, "A plan contradicts the frozen head: " + "; ".join(problems)


def test_code_landed_after_the_freeze_is_named_in_the_g2_sheet() -> None:
    freeze_text = _read(FREEZE)
    assert CODE_AFTER_FREEZE_MARK in freeze_text, (
        "GATE_FREEZE.md must say which code landed after the frozen head"
    )
    paragraph = freeze_text.split(CODE_AFTER_FREEZE_MARK, 1)[1].split("\n\n", 1)[0]
    if paragraph.lstrip().startswith("None"):
        return
    commits = sorted(set(re.findall(r"`([0-9a-f]{7})`", paragraph)))
    assert commits, "the 'code after the freeze' paragraph names no commit or says None"
    sheet = _read(G2_SHEET)
    missing = [commit for commit in commits if commit not in sheet]
    assert not missing, f"RUN_SHEET_G2.md does not mention post-freeze commits: {missing}"


def test_every_active_gate_doc_uses_the_authoritative_head() -> None:
    short_head = _head()[:7]
    problems: list[str] = []
    for path in ACTIVE_DOCS:
        name = path.relative_to(ROOT).as_posix()
        text = _read(path)
        if f"`{short_head}`" not in text:
            problems.append(f"{name} does not name frozen head `{short_head}`")
        for found in DETACH_RE.findall(text):
            if not found.startswith(short_head):
                problems.append(f"{name} checks out {found}, not {short_head}")
        if "origin/pilot/integration" not in text:
            problems.append(f"{name} does not point at the docs head on pilot/integration")
        if "GATE_FREEZE.md" not in text:
            problems.append(f"{name} does not link docs_recovery/GATE_FREEZE.md")
    assert not problems, "Gate freeze docs are inconsistent: " + "; ".join(problems)
