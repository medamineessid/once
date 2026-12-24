"""Scan the tree for the code patterns behind our recorded defect causes.

The rules come from ``docs/defect-analysis.md``. Each rule names the cause it
detects. This is a review list, not a gate: a hit is a place to look, and a
clean run is not proof that the code is right.

Read-only. No network. No writes.

Run from the repository root::

    ./.venv/Scripts/python.exe scripts/scan_defect_patterns.py
    ./.venv/Scripts/python.exe scripts/scan_defect_patterns.py --strict
    ./.venv/Scripts/python.exe scripts/scan_defect_patterns.py --rule modal-message-box
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

SKIP_DIRS = frozenset(
    {
        ".venv",
        ".git",
        "__pycache__",
        "tmp",
        "build",
        "dist",
        "node_modules",
        "shots",
        ".pytest_cache",
    }
)

CODE_DIRS = ("app.py", "ui", "controller", "engine", "integrations", "storage", "recorder", "ai")
ALL_DIRS = (*CODE_DIRS, "tests", "scripts")


@dataclass(frozen=True)
class Rule:
    """One searchable pattern and the defect cause it belongs to."""

    name: str
    cause: str
    question: str
    pattern: re.Pattern[str]
    roots: tuple[str, ...]
    allow: tuple[str, ...] = ()


RULES: tuple[Rule, ...] = (
    Rule(
        "bare-except-pass",
        "cause 8 (silent failure)",
        "Does this error need to be seen, logged, or refused?",
        re.compile(r"except[^\n:]*:\s*\n\s*pass\b"),
        CODE_DIRS,
    ),
    Rule(
        "modal-message-box",
        "cause 4 and 5 (blocking dialog)",
        "Does this dialog block a test or a headless run?",
        re.compile(r"QMessageBox\.(critical|information|question|warning|about|exec)\s*\("),
        CODE_DIRS,
        allow=("app.py",),
    ),
    Rule(
        "hardcoded-user-path",
        "cause 1 (environment assumption)",
        "Does this path exist on another machine?",
        re.compile(r"[\"'][A-Za-z]:[\\/](?:Users|Documents)[\\/]|/home/[A-Za-z]"),
        ALL_DIRS,
        allow=("tests/test_defect_scan.py",),  # the file holds bad samples on purpose
    ),
    Rule(
        "byte-size-assertion",
        "cause 1 (newline and encoding assumption)",
        "Is this size stable on Windows and on Linux?",
        re.compile(r"st_size\s*==|==\s*\w+\.st_size|len\([^()\n]*\.encode\(\s*\)\s*\)"),
        ("tests",),
        allow=("tests/test_defect_scan.py",),  # the file holds bad samples on purpose
    ),
    Rule(
        "sleep-in-product",
        "cause 5 (timing instead of a wait)",
        "Is this a deliberate pace, or a guess that hides a race?",
        re.compile(r"\btime\.sleep\("),
        ("ui", "controller", "engine", "integrations", "storage", "recorder", "ai"),
    ),
    Rule(
        "status-string-compare",
        "cause 4 (status read as a string)",
        "Does this read the enum, and does the status carry its proof?",
        re.compile(r"[=!]=\s*[\"'](SUCCEEDED|FAILED|SKIPPED|CANCELLED)[\"']"),
        CODE_DIRS,
        allow=("ui/components/formatting.py",),
    ),
    Rule(
        "identity-on-string",
        "cause 2 (value compared by identity)",
        "Should this be a value comparison, not `is`?",
        re.compile(r"\bis\s+(?:not\s+)?([\"'])[^\"'\n]{1,60}\1"),
        ALL_DIRS,
        allow=("tests/test_defect_scan.py",),  # the file holds bad samples on purpose
    ),
)

MAX_TEXT = 160


@dataclass(frozen=True)
class Hit:
    """One matching line."""

    rule: str
    relative: str
    line: int
    text: str


def _python_files(root: Path, roots: tuple[str, ...]) -> list[Path]:
    files: list[Path] = []
    for name in roots:
        target = root / name
        if target.is_file():
            files.append(target)
            continue
        if not target.is_dir():
            continue
        for path in sorted(target.rglob("*.py")):
            if SKIP_DIRS.isdisjoint(path.parts):
                files.append(path)
    return files


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _scan_rule(rule: Rule, root: Path) -> list[Hit]:
    hits: list[Hit] = []
    for path in _python_files(root, rule.roots):
        relative = path.relative_to(root).as_posix()
        if any(relative == allowed or relative.startswith(f"{allowed}/") for allowed in rule.allow):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in rule.pattern.finditer(text):
            line = _line_of(text, match.start())
            source = text.splitlines()[line - 1].strip()[:MAX_TEXT]
            hits.append(Hit(rule.name, relative, line, source))
    return hits


def scan(root: Path, rules: tuple[Rule, ...]) -> list[Hit]:
    """Return every hit for the selected rules, in rule order."""
    hits: list[Hit] = []
    for rule in rules:
        hits.extend(_scan_rule(rule, root))
    return hits


def _print_report(hits: list[Hit], rules: tuple[Rule, ...]) -> None:
    by_rule = {rule.name: rule for rule in rules}
    for name, rule in by_rule.items():
        matching = [hit for hit in hits if hit.rule == name]
        print(f"\n{name}  [{rule.cause}]  {len(matching)} hit(s)")
        print(f"  ask: {rule.question}")
        for hit in matching:
            print(f"  {hit.relative}:{hit.line}: {hit.text}")
    print(f"\npatterns scanned: {len(rules)}  hits: {len(hits)}")
    print("This is a review list, not a gate. A clean run is not proof of correctness.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO, help="repository root to scan")
    parser.add_argument("--rule", action="append", default=[], help="only these rule names")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when a hit is found (for a CI job that wants a hard stop)",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2

    selected = tuple(rule for rule in RULES if not args.rule or rule.name in args.rule)
    unknown = sorted(set(args.rule) - {rule.name for rule in RULES})
    if unknown:
        print(f"unknown rule(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    hits = scan(root, selected)
    _print_report(hits, selected)
    return 1 if hits and args.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
