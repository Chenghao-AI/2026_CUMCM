#!/usr/bin/env python3
"""Audit objective semantics and requirement-to-constraint traceability."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


TRUE_VALUES = {"1", "yes", "true", "y", "是"}
FINAL_VALUES = {"audited", "completed", "pass", "已审计", "已完成", "通过"}
PLACEHOLDER = re.compile(r"TODO|TBD|待补|占位|unknown|未知", re.IGNORECASE)
OBJECTIVE_HEADERS = {
    "metric_id", "subproblem", "metric_name", "event_predicate", "evaluation_domain",
    "quantifier_order", "aggregation_rule", "overlap_rule", "multi_resource",
    "label_semantics", "cross_effect_scope", "synthetic_case", "synthetic_expected",
    "implementation_path", "test_experiment_ids", "status", "notes",
}
CONSTRAINT_HEADERS = {
    "constraint_id", "subproblem", "source_location", "verbatim_requirement",
    "formal_constraint", "scope", "boundary_case", "implementation_path",
    "test_experiment_ids", "status", "notes",
}


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def split_ids(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;；,|]", value or "") if item.strip()]


def usable(value: str) -> bool:
    return bool(value and value.strip() and not PLACEHOLDER.search(value))


def load_experiments(project: Path) -> dict[str, str]:
    path = project / "experiments/experiment-registry.csv"
    if not path.is_file():
        return {}
    _, rows = read_csv(path)
    return {row.get("experiment_id", "").strip(): row.get("status", "").strip().lower() for row in rows}


def audit_project(project: Path, release: bool = False) -> dict[str, object]:
    project = project.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    objectives_path = project / "analysis/objective-semantics.csv"
    constraints_path = project / "analysis/constraint-ledger.csv"
    experiments = load_experiments(project)

    def issue(message: str) -> None:
        (errors if release else warnings).append(message)

    objective_rows: list[dict[str, str]] = []
    if not objectives_path.is_file():
        issue("analysis/objective-semantics.csv is missing")
    else:
        headers, objective_rows = read_csv(objectives_path)
        missing = sorted(OBJECTIVE_HEADERS - set(headers))
        if missing:
            errors.append("objective-semantics matrix missing columns: " + ", ".join(missing))
        if not objective_rows:
            issue("objective-semantics matrix has no audited metric")
        required = [
            "metric_id", "subproblem", "metric_name", "event_predicate", "evaluation_domain",
            "quantifier_order", "aggregation_rule", "overlap_rule", "implementation_path",
            "test_experiment_ids", "status",
        ]
        seen: set[str] = set()
        for row in objective_rows:
            metric_id = row.get("metric_id", "").strip() or "(blank)"
            if metric_id in seen:
                errors.append(f"duplicate objective metric_id: {metric_id}")
            seen.add(metric_id)
            for field in required:
                if not usable(row.get(field, "")):
                    issue(f"objective metric {metric_id} lacks audited field: {field}")
            if row.get("status", "").strip().lower() not in FINAL_VALUES:
                issue(f"objective metric {metric_id} is not audited")
            implementation = row.get("implementation_path", "").strip()
            if implementation and not (project / implementation).is_file():
                errors.append(f"objective metric {metric_id} implementation is missing: {implementation}")
            test_ids = split_ids(row.get("test_experiment_ids", ""))
            for experiment_id in test_ids:
                if experiment_id not in experiments:
                    errors.append(f"objective metric {metric_id} references unknown experiment: {experiment_id}")
                elif experiments[experiment_id] != "completed":
                    errors.append(f"objective metric {metric_id} references incomplete experiment: {experiment_id}")
            if row.get("multi_resource", "").strip().lower() in TRUE_VALUES:
                for field in ("label_semantics", "cross_effect_scope", "synthetic_case", "synthetic_expected"):
                    if not usable(row.get(field, "")):
                        issue(f"multi-resource objective {metric_id} lacks field: {field}")
                if len(test_ids) < 2:
                    issue(
                        f"multi-resource objective {metric_id} needs at least two registered tests "
                        "covering semantic truth cases and cross-effect/cooperation ablation"
                    )

    constraint_rows: list[dict[str, str]] = []
    if not constraints_path.is_file():
        issue("analysis/constraint-ledger.csv is missing")
    else:
        headers, constraint_rows = read_csv(constraints_path)
        missing = sorted(CONSTRAINT_HEADERS - set(headers))
        if missing:
            errors.append("constraint ledger missing columns: " + ", ".join(missing))
        if not constraint_rows:
            issue("constraint ledger has no formalized requirement")
        required = [
            "constraint_id", "subproblem", "source_location", "verbatim_requirement",
            "formal_constraint", "scope", "boundary_case", "implementation_path",
            "test_experiment_ids", "status",
        ]
        seen: set[str] = set()
        for row in constraint_rows:
            constraint_id = row.get("constraint_id", "").strip() or "(blank)"
            if constraint_id in seen:
                errors.append(f"duplicate constraint_id: {constraint_id}")
            seen.add(constraint_id)
            for field in required:
                if not usable(row.get(field, "")):
                    issue(f"constraint {constraint_id} lacks audited field: {field}")
            if row.get("status", "").strip().lower() not in FINAL_VALUES:
                issue(f"constraint {constraint_id} is not audited")
            implementation = row.get("implementation_path", "").strip()
            if implementation and not (project / implementation).is_file():
                errors.append(f"constraint {constraint_id} implementation is missing: {implementation}")
            for experiment_id in split_ids(row.get("test_experiment_ids", "")):
                if experiment_id not in experiments:
                    errors.append(f"constraint {constraint_id} references unknown experiment: {experiment_id}")
                elif experiments[experiment_id] != "completed":
                    errors.append(f"constraint {constraint_id} references incomplete experiment: {experiment_id}")

    claim_path = project / "paper/claim-evidence-matrix.csv"
    if claim_path.is_file() and objective_rows:
        _, claims = read_csv(claim_path)
        claim_subproblems = {row.get("subproblem", "").strip().lower() for row in claims if row.get("claim_type", "").strip().lower() in {"numeric", "estimate", "decision", "optimization"}}
        objective_subproblems = {row.get("subproblem", "").strip().lower() for row in objective_rows}
        for subproblem in sorted(claim_subproblems - objective_subproblems):
            issue(f"central claim subproblem lacks an objective-semantics row: {subproblem}")

    return {
        "project": str(project),
        "objective_rows": len(objective_rows),
        "constraint_rows": len(constraint_rows),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()
    result = audit_project(args.project, release=args.release)
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
