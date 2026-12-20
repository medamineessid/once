"""Command-line interface: ``python -m qa``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from qa.environment import collect_environment
from qa.models import FailureClass, Status
from qa.profiles import PROFILES, UnknownProfileError, describe_profiles, get_profile
from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate
from qa.runner import (
    DEFAULT_EVIDENCE_DIR,
    GitAttributionError,
    latest_evidence_by_profile,
    run_profile,
    write_summary,
)


def _parse_profiles(values: list[str]) -> list[str]:
    names: list[str] = []
    for value in values:
        for part in value.split(","):
            name = part.strip()
            if not name:
                continue
            get_profile(name)
            if name not in names:
                names.append(name)
    if not names:
        raise UnknownProfileError("")
    return names


def _cmd_environment(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    environment = collect_environment(repo_root)
    print(json.dumps(environment, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


def _cmd_profiles(_args: argparse.Namespace) -> int:
    print(json.dumps(list(describe_profiles()), indent=2, sort_keys=True))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    evidence_dir = _resolve(repo_root, Path(args.evidence_dir))
    try:
        names = _parse_profiles(args.profile)
    except UnknownProfileError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    consent = bool(args.allow_real_desktop)
    allow_stale = bool(getattr(args, "allow_stale", False))
    results: list[dict[str, Any]] = []
    worst = 0
    # Handle aggregate release profile first/alone to avoid duplicate work.
    if "release" in names:
        if len(names) > 1:
            print(
                "error: the release profile is an aggregate; run it by itself",
                file=sys.stderr,
            )
            return 2
        try:
            run_results = run_profile(
                "release",
                repo_root=repo_root,
                evidence_dir=evidence_dir,
                real_desktop_consent=consent,
                timeout_seconds=args.timeout,
            )
        except KeyboardInterrupt:
            print("interrupted: evidence was written before exit", file=sys.stderr)
            return 130
        except GitAttributionError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        results.extend(result.evidence for result in run_results)
    else:
        for name in names:
            try:
                run_results = run_profile(
                    name,
                    repo_root=repo_root,
                    evidence_dir=evidence_dir,
                    real_desktop_consent=consent,
                    timeout_seconds=args.timeout,
                )
            except KeyboardInterrupt:
                print("interrupted: evidence was written before exit", file=sys.stderr)
                return 130
            except GitAttributionError as error:
                print(f"error: {error}", file=sys.stderr)
                return 2
            results.extend(result.evidence for result in run_results)
    current_environment = collect_environment(repo_root)
    current_sha = current_environment.get("git_sha")
    current_dirty = current_environment.get("git_dirty")
    write_summary(
        evidence_dir,
        current_git_sha=current_sha,
        current_git_dirty=current_dirty if isinstance(current_dirty, bool) else None,
        allow_stale=allow_stale,
    )
    for evidence in results:
        print(
            f"{evidence['profile']}: {evidence['status']} "
            f"({evidence['counts']['passed']} passed, "
            f"{evidence['counts']['failed']} failed, "
            f"{evidence['counts']['skipped']} skipped, "
            f"run_id={evidence['run_id']})"
        )
    print(f"summary: {Path(evidence_dir) / 'summary.md'}")
    assessed_profiles = ["release"] if "release" in names else names
    latest = latest_evidence_by_profile(evidence_dir)
    for name in assessed_profiles:
        gate = (
            evaluate_release_gate(
                latest,
                current_git_sha=current_sha,
                current_git_dirty=current_dirty if isinstance(current_dirty, bool) else None,
                allow_stale=allow_stale,
            )
            if name == "release"
            else _evaluate_latest(
                name,
                evidence_dir,
                current_git_sha=current_sha,
                allow_stale=allow_stale,
            )
        )
        print(json.dumps(gate.to_dict(), indent=2, sort_keys=True))
        if not gate.passed:
            if gate.status in {Status.BLOCKED, Status.NOT_VERIFIED, Status.NOT_RUN}:
                worst = max(worst, 2)
            else:
                worst = max(worst, 1)
    return worst


def _resolve(repo_root: Path, evidence_dir: Path) -> Path:
    return evidence_dir if evidence_dir.is_absolute() else repo_root / evidence_dir


def _evaluate_latest(
    profile: str,
    evidence_dir: Path,
    *,
    current_git_sha: str | None = None,
    allow_stale: bool = False,
):
    latest = latest_evidence_by_profile(evidence_dir)
    evidence = latest.get(profile)
    if evidence is None:
        from qa.quality_gates import GateResult

        return GateResult(
            profile=profile,
            passed=False,
            status=Status.NOT_VERIFIED,
            failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
            reasons=(f"missing evidence for profile {profile}",),
        )
    return evaluate_profile_gate(
        evidence,
        profile=profile,
        current_git_sha=current_git_sha,
        allow_stale=allow_stale,
    )


def _cmd_gate(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    evidence_dir = _resolve(repo_root, Path(args.evidence_dir))
    try:
        names = _parse_profiles(args.profile)
    except UnknownProfileError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    current_sha = collect_environment(repo_root).get("git_sha")
    current_dirty = collect_environment(repo_root).get("git_dirty")
    allow_stale = bool(getattr(args, "allow_stale", False))
    latest = latest_evidence_by_profile(evidence_dir)
    worst = 0
    for name in names:
        if name == "release":
            gate = evaluate_release_gate(
                latest,
                current_git_sha=current_sha,
                current_git_dirty=current_dirty if isinstance(current_dirty, bool) else None,
                allow_stale=allow_stale,
            )
        else:
            evidence = latest.get(name)
            if evidence is None:
                print(
                    json.dumps(
                        {
                            "profile": name,
                            "passed": False,
                            "status": Status.NOT_VERIFIED.value,
                            "reasons": [f"missing evidence for profile {name}"],
                        },
                        indent=2,
                        sort_keys=True,
                    )
                )
                worst = max(worst, 2)
                continue
            gate = evaluate_profile_gate(
                evidence,
                profile=name,
                current_git_sha=current_sha,
                allow_stale=allow_stale,
            )
        print(json.dumps(gate.to_dict(), indent=2, sort_keys=True))
        if not gate.passed:
            worst = max(
                worst,
                2 if gate.status in {Status.BLOCKED, Status.NOT_VERIFIED, Status.NOT_RUN} else 1,
            )
    return worst


def _cmd_report(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    evidence_dir = _resolve(repo_root, Path(args.evidence_dir))
    environment = collect_environment(repo_root)
    dirty = environment.get("git_dirty")
    summary = write_summary(
        evidence_dir,
        current_git_sha=environment.get("git_sha"),
        current_git_dirty=dirty if isinstance(dirty, bool) else None,
    )
    print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
    release = dict(summary.get("release", {}))
    if bool(release.get("passed")):
        return 0
    status = str(release.get("status", ""))
    if status in {Status.NOT_VERIFIED.value, Status.BLOCKED.value, Status.NOT_RUN.value}:
        return 2
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m qa",
        description="Once QA framework: profiles, evidence, gates and reports.",
    )
    parser.add_argument("--repo-root", default=".", help="Repository root (default: cwd)")
    parser.add_argument(
        "--evidence-dir",
        default=str(DEFAULT_EVIDENCE_DIR),
        help="Directory for evidence and summaries (default: qa-evidence)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    environment = subparsers.add_parser("environment", help="Print captured environment JSON")
    environment.set_defaults(func=_cmd_environment)

    profiles = subparsers.add_parser("profiles", help="List QA profiles")
    profiles.set_defaults(func=_cmd_profiles)

    run = subparsers.add_parser("run", help="Run one or more QA profiles")
    run.add_argument(
        "--profile",
        action="append",
        required=True,
        help="Profile name, or comma-separated names (repeatable)",
    )
    run.add_argument(
        "--allow-real-desktop",
        action="store_true",
        help="Explicit consent for the real-desktop profile (also needs ONCE_REAL_DESKTOP=1)",
    )
    run.add_argument("--timeout", type=int, default=None, help="Override suite timeout seconds")
    run.add_argument(
        "--allow-stale",
        action="store_true",
        help="Inspect evidence from other commits; never establishes release readiness",
    )
    run.set_defaults(func=_cmd_run)

    gate = subparsers.add_parser("gate", help="Evaluate gates from existing evidence")
    gate.add_argument("--profile", action="append", required=True, help="Profile name(s)")
    gate.add_argument(
        "--allow-stale",
        action="store_true",
        help="Inspect evidence from other commits; never establishes release readiness",
    )
    gate.add_argument(
        "--require-current-sha",
        action="store_true",
        help="Deprecated: current-SHA checking is now the default for gates",
    )
    gate.set_defaults(func=_cmd_gate)

    report = subparsers.add_parser("report", help="Write summary JSON and Markdown")
    report.set_defaults(func=_cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


__all__ = ["PROFILES", "build_parser", "main"]
