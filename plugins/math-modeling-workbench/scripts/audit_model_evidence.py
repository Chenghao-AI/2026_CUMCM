#!/usr/bin/env python3
"""Audit solver evidence, triangulation error sources, uncertainty labels, and benchmark discrepancies."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


EXPERIMENT_HEADERS = {
    "experiment_id", "claim_ids", "validation_role", "error_source_class",
    "solver_evidence_path", "benchmark_relation", "output_paths", "status",
}
CLAIM_HEADERS = {
    "claim_id", "claim_type", "experiment_ids", "support_level",
    "uncertainty_type", "comparison_status", "status",
}
SUPPORTED = {"supported", "partially-supported", "partially supported", "已支持", "部分支持"}
CENTRAL_TYPES = {"numeric", "estimate", "decision", "recommendation", "prediction", "数值", "决策", "建议", "预测"}
BENCHMARK_HEADERS = {
    "benchmark_id", "subproblem", "source_id_or_internal_route", "source_location",
    "reported_value", "unit", "layer", "current_spec", "benchmark_spec",
    "comparability", "experiment_ids", "adjudication", "status", "notes",
}
BENCHMARK_LAYERS = {
    "data", "governing-model", "parameters", "constraints", "units",
    "event-definition", "aggregation", "objective", "solver", "validation",
}
COMPARABILITY = {"same", "different", "unknown", "相同", "不同", "未知"}
AUDITED = {"audited", "completed", "pass", "已审计", "已完成", "通过"}


def rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def split(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;|,]", value or "") if item.strip()]


def existing_project_paths(project: Path, values: list[str], label: str, errors: list[str]) -> list[Path]:
    resolved: list[Path] = []
    for value in values:
        path = (project / value).resolve()
        if project not in path.parents or not path.exists():
            errors.append(f"{label} path is missing or escapes project: {value}")
        else:
            resolved.append(path)
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    registry_path = project / "experiments/experiment-registry.csv"
    claims_path = project / "paper/claim-evidence-matrix.csv"
    if not registry_path.is_file() or not claims_path.is_file():
        errors.append("experiment registry or claim-evidence matrix is missing")
        experiment_rows: list[dict[str, str]] = []
        claim_rows: list[dict[str, str]] = []
    else:
        experiment_headers, experiment_rows = rows(registry_path)
        claim_headers, claim_rows = rows(claims_path)
        missing_exp = sorted(EXPERIMENT_HEADERS - set(experiment_headers))
        missing_claim = sorted(CLAIM_HEADERS - set(claim_headers))
        if missing_exp:
            errors.append("experiment registry missing evidence columns: " + ", ".join(missing_exp))
        if missing_claim:
            errors.append("claim matrix missing evidence columns: " + ", ".join(missing_claim))

    experiments = {row.get("experiment_id", "").strip(): row for row in experiment_rows if row.get("experiment_id", "").strip()}
    completed = {key: row for key, row in experiments.items() if row.get("status", "").strip().lower() == "completed"}
    discrepancy_flag = False
    for experiment_id, row in completed.items():
        if not split(row.get("claim_ids", "")):
            warnings.append(f"completed experiment has no claim IDs: {experiment_id}")
        if not row.get("validation_role", "").strip():
            (errors if args.release else warnings).append(f"experiment lacks validation role: {experiment_id}")
        if not row.get("error_source_class", "").strip():
            (errors if args.release else warnings).append(f"experiment lacks error-source class: {experiment_id}")
        role = row.get("validation_role", "").lower()
        solver_path = row.get("solver_evidence_path", "").strip()
        if any(token in role for token in ("main", "primary", "主结果", "拟合", "optimization")) and not solver_path:
            (errors if args.release else warnings).append(f"main solver experiment lacks trace/profile evidence: {experiment_id}")
        if solver_path:
            target = (project / solver_path).resolve()
            if project not in target.parents or not target.exists():
                errors.append(f"solver evidence path is missing or escapes project: {experiment_id} -> {solver_path}")
        dependency_values = split(row.get("input_paths", "")) + split(row.get("config_path", ""))
        output_values = split(row.get("output_paths", ""))
        dependencies = existing_project_paths(project, dependency_values, f"experiment {experiment_id} input", errors)
        outputs = existing_project_paths(project, output_values, f"experiment {experiment_id} output", errors)
        command_sources = {
            Path(token.replace("\\", "/")).as_posix()
            for token in re.findall(r"[^\s'\"]+\.(?:py|r|m|jl|ipynb)", row.get("command", ""), re.IGNORECASE)
        }
        registered_dependencies = {Path(value.replace("\\", "/")).as_posix() for value in dependency_values}
        for command_source in sorted(command_sources - registered_dependencies):
            (errors if args.release else warnings).append(
                f"experiment {experiment_id} command source is not registered in input_paths/config_path: {command_source}"
            )
        if args.release and not dependencies:
            errors.append(f"completed experiment has no registered input/code dependency: {experiment_id}")
        if args.release and not outputs:
            errors.append(f"completed experiment has no registered output: {experiment_id}")
        input_files = [path for path in dependencies if path.is_file()]
        output_files = [path for path in outputs if path.is_file()]
        if input_files and output_files:
            newest_input = max(path.stat().st_mtime for path in input_files)
            oldest_output = min(path.stat().st_mtime for path in output_files)
            if oldest_output < newest_input:
                errors.append(f"experiment outputs are older than an input/code dependency; rerun required: {experiment_id}")
        relation = row.get("benchmark_relation", "").lower()
        if any(token in relation for token in ("diverg", "conflict", "material", "差异", "冲突")):
            discrepancy_flag = True

    for claim in claim_rows:
        if claim.get("status", "").strip().lower() not in SUPPORTED:
            continue
        claim_id = claim.get("claim_id", "(blank)")
        linked = split(claim.get("experiment_ids", ""))
        unknown = [item for item in linked if item not in completed]
        if unknown:
            errors.append(f"supported claim {claim_id} references incomplete or unknown experiments: {', '.join(unknown)}")
        if claim.get("claim_type", "").strip().lower() in CENTRAL_TYPES:
            if not linked:
                errors.append(f"central claim has no experiment: {claim_id}")
            if not claim.get("uncertainty_type", "").strip():
                (errors if args.release else warnings).append(f"central claim lacks uncertainty/range type: {claim_id}")
            classes = {completed[item].get("error_source_class", "").strip() for item in linked if item in completed}
            classes.discard("")
            if len(classes) < 2:
                warnings.append(f"central claim lacks differently biased triangulation or justification: {claim_id}")

    if discrepancy_flag:
        comparison_path = project / "analysis/benchmark-comparison.csv"
        if not comparison_path.is_file():
            (errors if args.release else warnings).append(
                "material benchmark disagreement lacks analysis/benchmark-comparison.csv"
            )
        else:
            comparison_headers, comparison_rows = rows(comparison_path)
            missing_headers = sorted(BENCHMARK_HEADERS - set(comparison_headers))
            if missing_headers:
                errors.append("benchmark comparison missing columns: " + ", ".join(missing_headers))
            if not comparison_rows:
                (errors if args.release else warnings).append("material benchmark disagreement has an empty comparison ledger")
            benchmark_groups: dict[str, list[dict[str, str]]] = {}
            for comparison_row in comparison_rows:
                key = comparison_row.get("benchmark_id", "").strip() or "(blank)"
                benchmark_groups.setdefault(key, []).append(comparison_row)
            for benchmark_id, group in benchmark_groups.items():
                present_layers = {row.get("layer", "").strip().lower() for row in group}
                missing_layers = sorted(BENCHMARK_LAYERS - present_layers)
                if missing_layers:
                    (errors if args.release else warnings).append(
                        f"benchmark {benchmark_id} lacks comparability layers: {', '.join(missing_layers)}"
                    )
                linked_tests: set[str] = set()
                for comparison_row in group:
                    layer = comparison_row.get("layer", "").strip() or "(blank)"
                    for field in ("subproblem", "source_id_or_internal_route", "source_location", "reported_value", "unit", "current_spec", "benchmark_spec", "comparability", "adjudication", "status"):
                        if not comparison_row.get(field, "").strip():
                            (errors if args.release else warnings).append(
                                f"benchmark {benchmark_id} layer {layer} lacks field: {field}"
                            )
                    if comparison_row.get("comparability", "").strip().lower() not in COMPARABILITY:
                        (errors if args.release else warnings).append(
                            f"benchmark {benchmark_id} layer {layer} has no same/different/unknown verdict"
                        )
                    if comparison_row.get("status", "").strip().lower() not in AUDITED:
                        (errors if args.release else warnings).append(
                            f"benchmark {benchmark_id} layer {layer} is not audited"
                        )
                    linked_tests.update(split(comparison_row.get("experiment_ids", "")))
                if not {item for item in linked_tests if item in completed}:
                    (errors if args.release else warnings).append(
                        f"benchmark {benchmark_id} has no completed controlled comparison/ablation experiment"
                    )

    structural_path = project / "analysis/structural-diagnostics.md"
    structural_rows = 0
    if not structural_path.is_file():
        (errors if args.release else warnings).append("analysis/structural-diagnostics.md is missing")
    else:
        text = structural_path.read_text(encoding="utf-8", errors="replace")
        structural_rows = sum(1 for line in text.splitlines() if line.startswith("|") and "---" not in line)
        placeholders = ("{{PROJECT_NAME}}", "TBD", "TODO", "待填写")
        if any(token in text for token in placeholders) or structural_rows < 8:
            (errors if args.release else warnings).append("structural diagnostics is incomplete")
        if "全局形态一致性门" not in text:
            (errors if args.release else warnings).append("structural diagnostics lacks the global-pattern consistency gate")
        gate_rows = [line for line in text.splitlines() if line.startswith("|") and re.search(r"\|\s*(pass|fail|通过|失败)\s*\|", line, re.I)]
        if not gate_rows:
            (errors if args.release else warnings).append("global-pattern consistency gate has no explicit pass/fail verdict")

    result = {
        "project": str(project),
        "completed_experiments": len(completed),
        "claims": len(claim_rows),
        "benchmark_discrepancy_flag": discrepancy_flag,
        "structural_diagnostic_rows": structural_rows,
        "errors": errors,
        "warnings": warnings,
    }
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
