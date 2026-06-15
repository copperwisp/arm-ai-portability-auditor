#!/usr/bin/env python3
"""Scan AI projects for Arm64 portability risks and emit a migration report."""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import fnmatch
import json
import os
import re
from pathlib import Path
from typing import Iterable


TEXT_EXTENSIONS = {
    ".cfg",
    ".dockerfile",
    ".ini",
    ".json",
    ".md",
    ".py",
    ".sh",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}

TEXT_FILENAMES = {
    "dockerfile",
    "makefile",
    "requirements.txt",
    "requirements-dev.txt",
    "poetry.lock",
    "pipfile",
    "pipfile.lock",
}

DEFAULT_SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
}

DEFAULT_EXCLUDE_PATTERNS = (
    "audit-report.*",
    "arm-ready-report.*",
    "self-audit-report.*",
    "*.pyc",
)

SEVERITY_RANK = {"high": 0, "medium": 1, "info": 2}
FAIL_ON_CHOICES = ("high", "medium", "info")


@dataclasses.dataclass(frozen=True)
class Rule:
    rule_id: str
    title: str
    severity: str
    pattern: re.Pattern[str]
    recommendation: str
    ignore_pattern: re.Pattern[str] | None = None


@dataclasses.dataclass(frozen=True)
class FileSelection:
    files: list[Path]
    skipped_files: list[str]
    exclude_patterns: tuple[str, ...]


@dataclasses.dataclass
class Finding:
    rule_id: str
    title: str
    severity: str
    path: str
    line: int
    excerpt: str
    recommendation: str


RULES = [
    Rule(
        "platform-amd64-pin",
        "Container or build platform is pinned to amd64",
        "high",
        re.compile(r"\b(linux/amd64|--platform\s*=?\s*amd64|x86_64|amd64)\b", re.I),
        "Use multi-architecture builds and test `linux/arm64` images. Avoid hard-coded amd64 unless documented as intentional.",
    ),
    Rule(
        "cuda-only-path",
        "CUDA or NVIDIA-only path detected",
        "high",
        re.compile(r"\b(cuda|cudnn|nvidia/cuda|torchvision\+cu|torch\+cu|tensorflow-gpu|onnxruntime-gpu)\b", re.I),
        "Provide a CPU/Arm path using portable wheels or document how inference runs on Arm cloud CPU instances.",
        re.compile(r"\b(no|without|avoid|not|do not|does not)\b.{0,80}\b(cuda|cudnn|nvidia|gpu-only)\b", re.I),
    ),
    Rule(
        "intel-vector-assumption",
        "Intel-specific optimization assumption detected",
        "medium",
        re.compile(r"\b(mkl|oneapi|intel|avx2?|sse4?|x86)\b", re.I),
        "Replace x86-specific assumptions with portable CPU feature detection, or document an Arm equivalent such as NEON/SVE/KleidiAI.",
        re.compile(r"\b(no|without|avoid|not|do not|does not)\b.{0,80}\b(mkl|oneapi|intel|avx2?|sse4?|x86)\b", re.I),
    ),
    Rule(
        "gpu-only-library-risk",
        "Dependency is often GPU- or architecture-sensitive",
        "medium",
        re.compile(r"\b(bitsandbytes|triton|faiss-gpu|flash-attn|deepspeed)\b", re.I),
        "Confirm Arm64 wheel availability or provide a fallback dependency set for CPU/Arm deployments.",
    ),
    Rule(
        "x86-cloud-instance",
        "Cloud instance family may imply x86-only deployment",
        "medium",
        re.compile(r"\b(c5|c6i|c7i|m5|m6i|m7i|r5|r6i|r7i|n2-standard|n2-highmem)\b", re.I),
        "Add Arm cloud alternatives such as AWS Graviton, Azure Cobalt, GCP Axion, or Ampere-based instances.",
    ),
    Rule(
        "missing-arm-validation",
        "Arm64 validation wording is absent or weak",
        "info",
        re.compile(r"\b(todo-arm64|arm64 validation pending|not tested on arm|arm support tbd)\b", re.I),
        "Add a reproducible Arm64 validation path, even if the first version uses a cloud Arm runner or emulated container.",
    ),
]


def is_text_candidate(path: Path) -> bool:
    name = path.name.lower()
    return name in TEXT_FILENAMES or path.suffix.lower() in TEXT_EXTENSIONS


def normalize_exclude_patterns(exclude_patterns: Iterable[str] | None = None) -> tuple[str, ...]:
    patterns = [pattern.strip() for pattern in DEFAULT_EXCLUDE_PATTERNS]
    if exclude_patterns:
        patterns.extend(pattern.strip() for pattern in exclude_patterns if pattern.strip())
    return tuple(dict.fromkeys(patterns))


def is_excluded(root: Path, path: Path, exclude_patterns: tuple[str, ...]) -> bool:
    relative = path.relative_to(root).as_posix().lower()
    name = path.name.lower()
    for pattern in exclude_patterns:
        normalized = pattern.replace("\\", "/").lower()
        if fnmatch.fnmatch(relative, normalized) or fnmatch.fnmatch(name, normalized):
            return True
    return False


def select_files(root: Path, exclude_patterns: Iterable[str] | None = None) -> FileSelection:
    patterns = normalize_exclude_patterns(exclude_patterns)
    files: list[Path] = []
    skipped_files: list[str] = []

    for path in root.rglob("*"):
        if any(part.lower() in DEFAULT_SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if not path.is_file() or not is_text_candidate(path):
            continue
        if is_excluded(root, path, patterns):
            skipped_files.append(path.relative_to(root).as_posix())
            continue
        files.append(path)

    return FileSelection(files=files, skipped_files=skipped_files, exclude_patterns=patterns)


def iter_files(root: Path, exclude_patterns: Iterable[str] | None = None) -> Iterable[Path]:
    yield from select_files(root, exclude_patterns).files


def scan_file(root: Path, path: Path) -> list[Finding]:
    findings: list[Finding] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return findings

    for line_number, line in enumerate(text.splitlines(), start=1):
        for rule in RULES:
            if rule.pattern.search(line) and not (rule.ignore_pattern and rule.ignore_pattern.search(line)):
                findings.append(
                    Finding(
                        rule_id=rule.rule_id,
                        title=rule.title,
                        severity=rule.severity,
                        path=str(path.relative_to(root)),
                        line=line_number,
                        excerpt=line.strip()[:240],
                        recommendation=rule.recommendation,
                    )
                )
    return findings


def scan(root: Path, exclude_patterns: Iterable[str] | None = None) -> dict:
    selection = select_files(root, exclude_patterns)
    findings: list[Finding] = []
    for path in selection.files:
        findings.extend(scan_file(root, path))
    findings.sort(key=lambda finding: (SEVERITY_RANK.get(finding.severity, 99), finding.path, finding.line))

    severity_counts: dict[str, int] = {}
    for finding in findings:
        severity_counts[finding.severity] = severity_counts.get(finding.severity, 0) + 1

    score = max(0, 100 - severity_counts.get("high", 0) * 20 - severity_counts.get("medium", 0) * 8)
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "root": str(root),
        "files_scanned": len(selection.files),
        "files_skipped": len(selection.skipped_files),
        "skipped_files": selection.skipped_files,
        "exclude_patterns": list(selection.exclude_patterns),
        "finding_count": len(findings),
        "severity_counts": severity_counts,
        "portability_score": score,
        "findings": [dataclasses.asdict(finding) for finding in findings],
    }


def write_markdown(result: dict, path: Path) -> None:
    lines = [
        "# Arm64 AI Portability Report",
        "",
        f"- Generated: `{result['generated_at']}`",
        f"- Project root: `{result['root']}`",
        f"- Files scanned: {result['files_scanned']}",
        f"- Text files skipped by exclusions: {result['files_skipped']}",
        f"- Findings: {result['finding_count']}",
        f"- Portability score: {result['portability_score']}/100",
        f"- Severity counts: `{json.dumps(result['severity_counts'], sort_keys=True)}`",
        f"- Exclude patterns: `{json.dumps(result['exclude_patterns'])}`",
        "",
    ]

    if not result["findings"]:
        lines.extend(
            [
                "No portability risks matched the current rules.",
                "",
                "Suggested next step: keep the validation evidence with the report, then run a real Arm64 test or benchmark before production use.",
                "",
            ]
        )
    else:
        high_or_medium = [finding for finding in result["findings"] if finding["severity"] in {"high", "medium"}]
        next_actions = list(dict.fromkeys(finding["recommendation"] for finding in high_or_medium))[:3]
        if next_actions:
            lines.extend(["## Recommended Next Actions", ""])
            for action in next_actions:
                lines.append(f"- {action}")
            lines.append("")

        lines.extend(["## Findings", ""])
        for index, finding in enumerate(result["findings"], start=1):
            lines.extend(
                [
                    f"### {index}. {finding['title']}",
                    "",
                    f"- Severity: `{finding['severity']}`",
                    f"- Rule: `{finding['rule_id']}`",
                    f"- Location: `{finding['path']}:{finding['line']}`",
                    f"- Excerpt: `{finding['excerpt']}`",
                    f"- Recommendation: {finding['recommendation']}",
                    "",
                ]
            )

    lines.extend(
        [
            "## Arm Migration Checklist",
            "",
            "- Provide a `linux/arm64` container or documented Arm cloud runner.",
            "- Include a CPU/Arm inference path that does not require CUDA.",
            "- Document any model quantization, pruning, or runtime choice used for Arm efficiency.",
            "- Add a small reproducible benchmark or validation command.",
            "- Keep the repository open-source with a visible license before submission.",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def gate_failures(result: dict, fail_on: str | None = None, fail_under_score: int | None = None) -> list[str]:
    failures: list[str] = []

    if fail_on:
        threshold_rank = SEVERITY_RANK[fail_on]
        blocked = [
            severity
            for severity, rank in SEVERITY_RANK.items()
            if rank <= threshold_rank and result["severity_counts"].get(severity, 0)
        ]
        if blocked:
            detail = ", ".join(f"{severity}={result['severity_counts'][severity]}" for severity in blocked)
            failures.append(f"findings at or above `{fail_on}` severity: {detail}")

    if fail_under_score is not None and result["portability_score"] < fail_under_score:
        failures.append(f"portability score {result['portability_score']}/100 is below required {fail_under_score}/100")

    return failures


def write_github_summary(result: dict, failures: list[str]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    lines = [
        "## Arm Portability Auditor",
        "",
        f"- Files scanned: {result['files_scanned']}",
        f"- Findings: {result['finding_count']}",
        f"- Portability score: {result['portability_score']}/100",
        f"- Severity counts: `{json.dumps(result['severity_counts'], sort_keys=True)}`",
        "",
    ]
    if failures:
        lines.extend(["### Gate Result", "", "Failed:", ""])
        lines.extend(f"- {failure}" for failure in failures)
    else:
        lines.extend(["### Gate Result", "", "Passed."])
    lines.append("")

    with Path(summary_path).open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit an AI project for Arm64 portability risks")
    parser.add_argument("target", type=Path, help="Project directory to scan")
    parser.add_argument("--markdown", type=Path, help="Write Markdown report")
    parser.add_argument("--json", dest="json_path", type=Path, help="Write JSON report")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Glob pattern to exclude from scanning. May be used more than once.",
    )
    parser.add_argument(
        "--fail-on",
        choices=FAIL_ON_CHOICES,
        help="Exit non-zero if findings at this severity or higher are present.",
    )
    parser.add_argument(
        "--fail-under-score",
        type=int,
        help="Exit non-zero if the portability score is below this threshold.",
    )
    parser.add_argument(
        "--github-summary",
        action="store_true",
        help="Append a compact report to GitHub Actions step summary when available.",
    )
    args = parser.parse_args()

    root = args.target.resolve()
    if not root.exists() or not root.is_dir():
        parser.error(f"target must be an existing directory: {root}")

    result = scan(root, exclude_patterns=args.exclude)
    if args.markdown:
        write_markdown(result, args.markdown)
    if args.json_path:
        args.json_path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    if not args.markdown and not args.json_path:
        print(json.dumps(result, indent=2, sort_keys=True))

    failures = gate_failures(result, fail_on=args.fail_on, fail_under_score=args.fail_under_score)
    if args.github_summary:
        write_github_summary(result, failures)
    if failures:
        for failure in failures:
            print(f"Arm portability gate failed: {failure}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
