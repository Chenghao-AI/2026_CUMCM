#!/usr/bin/env python3
"""Validate mathematical-modeling workspace structure and stage evidence."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


STAGES = ["intake", "framing", "literature", "data", "modeling", "validation", "writing", "review", "release"]
REQUIRED_DIRS = ["input", "state", "analysis", "data", "models", "experiments", "figures", "paper", "reviews", "sources"]
QUALITY_DIRS = ["models/cards", "paper/appendix", "paper/qa", "supporting", "release"]
STAGE_ARTIFACTS = {
    "framing": ["analysis/problem-brief.md", "analysis/assumptions.md", "analysis/model-candidates.md"],
    "literature": ["analysis/literature-review.md", "sources/source-registry.csv", "sources/search-log.md", "sources/literature-search-matrix.csv"],
    "modeling": ["models/derivation.md", "experiments/experiment-registry.csv"],
    "validation": ["experiments/validation-report.md"],
}
QUALITY_ARTIFACTS = {
    "framing": ["analysis/solution-architecture.md", "analysis/objective-semantics.csv", "analysis/constraint-ledger.csv", "analysis/benchmark-comparison.csv"],
    "modeling": ["models/cards"],
    "writing": ["paper/claim-evidence-matrix.csv", "paper/page-budget.md", "paper/submission-checklist.md"],
}
REGISTRY_HEADERS = {
    "experiment_id", "subproblem", "model", "command", "seed", "input_paths",
    "output_paths", "metrics", "status",
}
QUALITY_REGISTRY_HEADERS = {
    "claim_ids", "validation_role", "error_source_class",
    "solver_evidence_path", "benchmark_relation",
}
SOURCE_REGISTRY_HEADERS = {
    "source_id", "title", "authors", "year", "venue", "doi", "url",
    "access_type", "accessed_at", "local_path", "relevance",
    "verification_status", "citation_key", "decision", "notes",
}
CLAIM_HEADERS = {
    "claim_id", "subproblem", "claim_text", "claim_type", "model_or_method",
    "experiment_ids", "support_level", "uncertainty_type", "comparison_status",
    "limitations", "paper_location", "status",
}
LITERATURE_MATRIX_HEADERS = {
    "need_id", "subproblem", "need_type", "query_zh", "query_en", "exact_query",
    "discovery_routes", "chain_search", "key_source_ids", "status", "evidence_gap",
    "model_impact", "saturation_evidence",
}
LITERATURE_NEEDS = {
    "exact-near-exact", "mechanism-experiment", "method-algorithm",
    "parameter-data-standard", "validation-failure",
}
LITERATURE_FINAL = {"covered", "gap", "not-applicable", "已覆盖", "缺口", "不适用"}
LITERATURE_NA = {"not-applicable", "不适用"}


def csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def split_paths(value: str) -> list[str]:
    return [item.strip() for item in value.replace("|", ";").split(";") if item.strip()]


def split_items(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;；|]", value) if item.strip()]


def validate_completed_literature(project: Path, errors: list[str]) -> None:
    """Reject template-only literature artifacts when the stage is marked complete."""
    matrix = project / "sources/literature-search-matrix.csv"
    if not matrix.is_file():
        return
    headers, rows = csv_rows(matrix)
    missing = sorted(LITERATURE_MATRIX_HEADERS - set(headers))
    if missing:
        errors.append("completed literature stage matrix missing columns: " + ", ".join(missing))
        return
    by_type = {row.get("need_type", "").strip().lower(): row for row in rows}
    for need in sorted(LITERATURE_NEEDS - set(by_type)):
        errors.append(f"completed literature stage lacks required need type: {need}")
    for need in sorted(LITERATURE_NEEDS & set(by_type)):
        row = by_type[need]
        need_id = row.get("need_id", "(blank)").strip() or "(blank)"
        status = row.get("status", "").strip().lower()
        if status not in LITERATURE_FINAL:
            errors.append(f"completed literature stage has unfinished matrix row: {need_id}")
            continue
        if status in LITERATURE_NA:
            if not row.get("evidence_gap", "").strip() or not row.get("model_impact", "").strip():
                errors.append(f"completed literature stage has unjustified not-applicable row: {need_id}")
            continue
        if not row.get("query_zh", "").strip() or not row.get("query_en", "").strip():
            errors.append(f"completed literature stage lacks bilingual queries: {need_id}")
        if len(split_items(row.get("discovery_routes", ""))) < 2:
            errors.append(f"completed literature stage used fewer than two discovery routes: {need_id}")
        if not row.get("saturation_evidence", "").strip():
            errors.append(f"completed literature stage lacks saturation evidence: {need_id}")
        if not row.get("model_impact", "").strip():
            errors.append(f"completed literature stage lacks modeling impact: {need_id}")
        if need == "exact-near-exact":
            route_text = row.get("discovery_routes", "").lower()
            if not row.get("exact_query", "").strip():
                errors.append(f"completed literature stage lacks exact/fingerprint queries: {need_id}")
            if "google scholar" not in route_text and "谷歌学术" not in route_text:
                errors.append(f"completed literature stage lacks a Google Scholar attempt: {need_id}")
            if not any(token in route_text for token in ("openalex", "crossref", "semantic scholar", "doi", "publisher", "出版社")):
                errors.append(f"completed literature stage lacks an independent index or primary route: {need_id}")
            if not row.get("chain_search", "").strip():
                errors.append(f"completed literature stage lacks citation-chain evidence: {need_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not project.is_dir():
        errors.append(f"project directory not found: {project}")
    for relative in REQUIRED_DIRS:
        if not (project / relative).is_dir():
            errors.append(f"missing directory: {relative}")

    state_path = project / "state/project-state.json"
    state = None
    schema_version = 1
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        schema_version = int(state.get("schema_version", 1))
    except Exception as exc:
        errors.append(f"invalid state/project-state.json: {exc}")

    strict_quality = schema_version >= 2
    strict_logic = schema_version >= 3
    strict_compute = schema_version >= 4

    def quality_issue(message: str) -> None:
        (errors if strict_quality else warnings).append(message)

    def logic_issue(message: str) -> None:
        (errors if strict_logic else warnings).append(message)

    for relative in QUALITY_DIRS:
        if not (project / relative).is_dir():
            quality_issue(f"missing quality-profile directory: {relative}")

    if state:
        if state.get("current_stage") not in STAGES:
            errors.append("current_stage is invalid")
        stage_data = state.get("stages")
        if not isinstance(stage_data, dict) or any(stage not in stage_data for stage in STAGES):
            errors.append("state does not contain all required stages")
        else:
            for stage, artifacts in STAGE_ARTIFACTS.items():
                if stage_data[stage].get("status") == "completed":
                    for relative in artifacts:
                        path = project / relative
                        if not path.is_file() or path.stat().st_size == 0:
                            errors.append(f"completed stage {stage} lacks artifact: {relative}")
            for stage, artifacts in QUALITY_ARTIFACTS.items():
                if stage_data[stage].get("status") == "completed":
                    for relative in artifacts:
                        path = project / relative
                        exists = path.is_dir() and any(path.iterdir()) if path.is_dir() else path.is_file() and path.stat().st_size > 0
                        if not exists:
                            quality_issue(f"completed stage {stage} lacks quality artifact: {relative}")
            for stage, payload in stage_data.items():
                if not isinstance(payload, dict):
                    errors.append(f"invalid stage payload: {stage}")
                    continue
                for relative in payload.get("artifacts", []):
                    if not (project / relative).exists():
                        errors.append(f"state references missing artifact: {relative}")
            if stage_data["writing"].get("status") == "completed":
                tex_sources = list((project / "paper").glob("*.tex"))
                final_pdfs = list((project / "paper").glob("*.pdf"))
                if not tex_sources:
                    quality_issue("writing stage completed but no authoritative LaTeX source exists")
                if not final_pdfs:
                    quality_issue("writing stage completed but no compiled PDF exists")
                if tex_sources and final_pdfs and max(path.stat().st_mtime for path in final_pdfs) < max(path.stat().st_mtime for path in tex_sources):
                    quality_issue("writing stage completed but the newest PDF is older than the newest TeX source")
            if stage_data["literature"].get("status") == "completed":
                validate_completed_literature(project, errors)
            if stage_data["modeling"].get("status") == "completed":
                for relative in ("analysis/compute-requirements.json", "state/compute-profile.json", "experiments/compute-plan.json"):
                    path = project / relative
                    if not path.is_file() or path.stat().st_size == 0:
                        (errors if strict_compute else warnings).append(f"completed modeling stage lacks compute artifact: {relative}")
                try:
                    from audit_logic_semantics import audit_project as audit_logic

                    logic_result = audit_logic(project, release=strict_logic)
                    errors.extend(logic_result["errors"])
                    warnings.extend(logic_result["warnings"])
                except Exception as exc:
                    logic_issue(f"logic-semantics audit failed to run: {exc}")
                try:
                    from audit_compute_evidence import audit_project as audit_compute

                    compute_result = audit_compute(project, release=strict_compute)
                    errors.extend(compute_result["errors"])
                    warnings.extend(compute_result["warnings"])
                except Exception as exc:
                    quality_issue(f"compute-evidence audit failed to run: {exc}")
            if stage_data["review"].get("status") == "completed":
                reviews = sorted((project / "reviews").glob("review-*.md"))
                if not reviews:
                    errors.append("review stage completed but no timestamped review exists")
                elif not any(token in reviews[-1].read_text(encoding="utf-8", errors="replace") for token in ("reject", "revise", "ready-with-known-limitations")):
                    warnings.append("latest review has no recognized decision")
            if stage_data["release"].get("status") == "completed":
                if stage_data["release"].get("blockers"):
                    errors.append("release stage completed with unresolved blockers")
                packages = list((project / "release").glob("*.zip")) + list((project / "release").glob("*.rar"))
                if not packages:
                    errors.append("release completed but no support package exists")

    registry = project / "experiments/experiment-registry.csv"
    if registry.exists():
        headers, rows = csv_rows(registry)
        missing = sorted(REGISTRY_HEADERS - set(headers))
        if missing:
            errors.append("experiment registry missing columns: " + ", ".join(missing))
        missing_quality = sorted(QUALITY_REGISTRY_HEADERS - set(headers))
        if missing_quality:
            quality_issue("experiment registry missing quality columns: " + ", ".join(missing_quality))
        for row in rows:
            if row.get("status", "").strip().lower() != "completed":
                continue
            for relative in split_paths(row.get("output_paths", "")):
                if not (project / relative).exists():
                    errors.append(f"completed experiment {row.get('experiment_id')} lacks output: {relative}")
    else:
        warnings.append("experiment registry not created")

    source_registry = project / "sources/source-registry.csv"
    if source_registry.exists():
        headers, rows = csv_rows(source_registry)
        missing = sorted(SOURCE_REGISTRY_HEADERS - set(headers))
        if missing:
            errors.append("source registry missing columns: " + ", ".join(missing))
        for row in rows:
            if row.get("decision", "").strip().lower() in {"adopt", "adopted", "include", "included", "采用"}:
                if row.get("verification_status", "").strip().lower() not in {"verified", "已核验"}:
                    errors.append(f"adopted source is not verified: {row.get('source_id')}")
    else:
        warnings.append("source registry not created")

    claims = project / "paper/claim-evidence-matrix.csv"
    if claims.exists():
        headers, rows = csv_rows(claims)
        missing = sorted(CLAIM_HEADERS - set(headers))
        if missing:
            quality_issue("claim-evidence matrix missing columns: " + ", ".join(missing))
        if state and state.get("stages", {}).get("writing", {}).get("status") == "completed" and not rows:
            quality_issue("writing completed but claim-evidence matrix has no claims")
    elif state and state.get("stages", {}).get("writing", {}).get("status") == "completed":
        quality_issue("writing completed but claim-evidence matrix is missing")

    support_manifest = project / "supporting/supporting-materials-manifest.csv"
    if support_manifest.exists():
        _, rows = csv_rows(support_manifest)
        for row in rows:
            if row.get("include", "").strip().lower() in {"1", "yes", "true", "y", "是"}:
                relative = row.get("path", "").strip()
                if not relative or not (project / relative).is_file():
                    errors.append(f"support manifest includes missing file: {relative or '(blank)'}")
    elif strict_quality:
        warnings.append("supporting-materials manifest not created")

    input_dir = project / "input"
    if input_dir.is_dir() and not any(input_dir.iterdir()):
        warnings.append("input directory is empty")

    print(json.dumps({"project": str(project), "schema_version": schema_version, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
