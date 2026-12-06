#!/usr/bin/env python3
"""Create a safe, isolated mathematical-modeling problem workspace."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
ASSET_ROOT = Path(__file__).resolve().parents[1] / "assets"
STAGES = ["intake", "framing", "literature", "data", "modeling", "validation", "writing", "review", "release"]


def safe_component(value: str, label: str) -> str:
    value = value.strip().lower().replace("_", "-").replace(" ", "-")
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff-]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    if not value or value in {".", ".."}:
        raise ValueError(f"invalid {label}")
    return value


def write_if_missing(path: Path, content: str) -> None:
    if not path.exists():
        path.write_text(content, encoding="utf-8")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ingest_inputs(source_dir: Path, input_dir: Path) -> list[dict[str, str | int]]:
    source_dir = source_dir.resolve()
    if not source_dir.is_dir():
        raise ValueError(f"input directory not found: {source_dir}")

    source_files = sorted(path for path in source_dir.rglob("*") if path.is_file())
    if not source_files:
        raise ValueError(f"input directory contains no files: {source_dir}")

    manifest: list[dict[str, str | int]] = []
    for source in source_files:
        relative = source.relative_to(source_dir)
        destination = input_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_hash = file_sha256(source)
        if destination.exists():
            if not destination.is_file() or file_sha256(destination) != source_hash:
                raise ValueError(f"refusing to overwrite different input file: {destination}")
        else:
            shutil.copy2(source, destination)
        manifest.append(
            {
                "relative_path": relative.as_posix(),
                "size_bytes": source.stat().st_size,
                "sha256": source_hash,
                "source_path": str(source),
            }
        )

    manifest_path = input_dir / "input-manifest.csv"
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["relative_path", "size_bytes", "sha256", "source_path"],
        )
        writer.writeheader()
        writer.writerows(manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, help="Confirmed contest year, e.g. 2023")
    parser.add_argument("--name", required=True, help="Confirmed problem label or short name, e.g. problem-b")
    parser.add_argument(
        "--input-dir",
        type=Path,
        help="Optional directory containing one problem statement and its attachments; copied recursively into input/",
    )
    args = parser.parse_args()

    year = safe_component(args.year, "year")
    name = safe_component(args.name, "name")
    project = (WORKSPACE_ROOT / "competitions" / year / name).resolve()
    competition_root = (WORKSPACE_ROOT / "competitions").resolve()
    if competition_root not in project.parents:
        raise ValueError("project path escaped competitions root")

    directories = [
        "input", "state", "analysis", "data/processed", "data/scripts",
        "models/src", "models/configs", "models/cards", "experiments/results", "figures",
        "paper/appendix", "paper/qa", "paper/qa/rendered", "reviews", "sources/papers", "sources/notes",
        "supporting", "release", "logs",
    ]
    for relative in directories:
        (project / relative).mkdir(parents=True, exist_ok=True)

    input_manifest: list[dict[str, str | int]] = []
    if args.input_dir is not None:
        input_manifest = ingest_inputs(args.input_dir, project / "input")

    replacements = {"{{PROJECT_NAME}}": name}
    templates = {
        "problem-brief.md": project / "analysis/problem-brief.md",
        "assumptions.md": project / "analysis/assumptions.md",
        "model-candidates.md": project / "analysis/model-candidates.md",
        "solution-architecture.md": project / "analysis/solution-architecture.md",
        "objective-semantics.csv": project / "analysis/objective-semantics.csv",
        "constraint-ledger.csv": project / "analysis/constraint-ledger.csv",
        "benchmark-comparison.csv": project / "analysis/benchmark-comparison.csv",
        "structural-diagnostics.md": project / "analysis/structural-diagnostics.md",
        "compute-requirements.json": project / "analysis/compute-requirements.json",
        "compute-plan.json": project / "experiments/compute-plan.json",
        "data-audit.md": project / "data/data-audit.md",
        "model-card.md": project / "models/cards/model-card-template.md",
        "experiment-registry.csv": project / "experiments/experiment-registry.csv",
        "report-template.tex": project / "paper/main.tex",
        "claim-evidence-matrix.csv": project / "paper/claim-evidence-matrix.csv",
        "page-budget.md": project / "paper/page-budget.md",
        "submission-checklist.md": project / "paper/submission-checklist.md",
        "supporting-materials-manifest.csv": project / "supporting/supporting-materials-manifest.csv",
        "source-registry.csv": project / "sources/source-registry.csv",
        "literature-search-matrix.csv": project / "sources/literature-search-matrix.csv",
        "search-log.md": project / "sources/search-log.md",
        "literature-review.md": project / "analysis/literature-review.md",
    }
    for source_name, destination in templates.items():
        content = (ASSET_ROOT / source_name).read_text(encoding="utf-8")
        for old, new in replacements.items():
            content = content.replace(old, new)
        write_if_missing(destination, content)

    now = datetime.now(timezone.utc).isoformat()
    state_path = project / "state/project-state.json"
    if not state_path.exists():
        state = {
            "schema_version": 4,
            "project": name,
            "year": year,
            "quality_profile": "contest-specific",
            "current_stage": "intake",
            "created_at": now,
            "updated_at": now,
            "stages": {
                stage: {
                    "status": "in_progress" if stage == "intake" else "pending",
                    "artifacts": [],
                    "blockers": [],
                    "verified_at": None,
                }
                for stage in STAGES
            },
        }
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    if input_manifest:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        intake_artifacts = state["stages"]["intake"]["artifacts"]
        for relative in ["input/input-manifest.csv", *[f"input/{item['relative_path']}" for item in input_manifest]]:
            if relative not in intake_artifacts:
                intake_artifacts.append(relative)
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    write_if_missing(
        project / "state/decision-log.md",
        f"# 决策日志：{name}\n\n| 时间 | 阶段 | 决策 | 选项与依据 | 决策人 | 影响 |\n|---|---|---|---|---|---|\n",
    )
    write_if_missing(project / "experiments/validation-report.md", "# 验证与敏感性分析\n")
    print(project)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
