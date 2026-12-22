"""Human- and machine-readable QA summaries."""

from __future__ import annotations

from typing import Any


def _status_marker(status: object) -> str:
    return str(status or "UNKNOWN")


def render_markdown(summary: dict[str, Any]) -> str:
    """Render a concise Markdown summary of profiles, gates and release state."""
    lines: list[str] = ["# Once QA summary", ""]
    lines.append(f"- Generated: {summary.get('generated_at', '')}")
    release = dict(summary.get("release", {}))
    lines.append(f"- Release gate: {_status_marker(release.get('status'))}")
    lines.append(f"- Release gate passed: {bool(release.get('passed'))}")
    lines.append("")
    lines.append("## Profiles")
    lines.append("")
    lines.append("| Profile | Status | Counts | Duration | Coverage | Real desktop | Git SHA |")
    lines.append("| --- | --- | --- | ---: | --- | --- | --- |")
    profiles = dict(summary.get("profiles", {}))
    if not profiles:
        lines.append("| _(none)_ | NOT_RUN | - | - | - | NOT_VERIFIED | - |")
    for name, info in sorted(profiles.items()):
        counts = dict(info.get("counts", {}))
        counts_text = (
            f"{counts.get('passed', 0)} passed, {counts.get('failed', 0)} failed, "
            f"{counts.get('errors', 0)} errors, {counts.get('skipped', 0)} skipped"
        )
        coverage = info.get("coverage")
        if isinstance(coverage, dict):
            coverage_text = f"{float(coverage.get('total_percent', 0.0)):.2f}%"
        else:
            coverage_text = "-"
        duration = info.get("duration_seconds")
        duration_text = f"{float(duration):.1f}s" if duration is not None else "-"
        sha = str(info.get("git_sha", ""))
        lines.append(
            f"| {name} | {_status_marker(info.get('status'))} | {counts_text} | "
            f"{duration_text} | {coverage_text} | "
            f"{_status_marker(info.get('real_desktop_status'))} | `{sha[:12]}` |"
        )
    lines.append("")
    lines.append("## Gates")
    lines.append("")
    gates = dict(summary.get("gates", {}))
    if not gates:
        lines.append("No profile gates have been evaluated yet.")
    for name, gate in sorted(gates.items()):
        passed = bool(gate.get("passed"))
        lines.append(f"- **{name}**: {'PASS' if passed else 'FAIL'} ({gate.get('status', '')})")
        for reason in gate.get("reasons", ()):
            lines.append(f"  - {reason}")
    lines.append("")
    if release.get("reasons"):
        lines.append("## Release blockers")
        lines.append("")
        for reason in release["reasons"]:
            lines.append(f"- {reason}")
        lines.append("")
    return "\n".join(lines)
