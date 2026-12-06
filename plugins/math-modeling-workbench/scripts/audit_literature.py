#!/usr/bin/env python3
"""Audit literature-search coverage, verification, saturation, and modeling impact."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


MATRIX_HEADERS = {
    "need_id", "subproblem", "need_type", "query_zh", "query_en", "exact_query",
    "discovery_routes", "chain_search", "key_source_ids", "status", "evidence_gap",
    "model_impact", "saturation_evidence",
}
REQUIRED_NEEDS = {
    "exact-near-exact", "mechanism-experiment", "method-algorithm",
    "parameter-data-standard", "validation-failure",
}
FINAL_STATUSES = {"covered", "gap", "not-applicable", "已覆盖", "缺口", "不适用"}
COVERED_STATUSES = {"covered", "已覆盖"}
NA_STATUSES = {"not-applicable", "不适用"}
VERIFIED = {"verified", "已核验"}


def rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def split_items(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;；|]", value) if item.strip()]


def markdown_table_rows(text: str) -> int:
    count = 0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or stripped.count("|") < 3:
            continue
        if re.fullmatch(r"[|:\-\s]+", stripped):
            continue
        if "时间" in stripped and "查询" in stripped:
            continue
        count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--release", action="store_true", help="Treat coverage defects as release errors")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()

    project = args.project.resolve()
    matrix = project / "sources/literature-search-matrix.csv"
    registry = project / "sources/source-registry.csv"
    log = project / "sources/search-log.md"
    review = project / "analysis/literature-review.md"
    errors: list[str] = []
    warnings: list[str] = []

    def issue(message: str) -> None:
        (errors if args.release else warnings).append(message)

    matrix_rows: list[dict[str, str]] = []
    if not matrix.is_file():
        issue("missing sources/literature-search-matrix.csv")
    else:
        headers, matrix_rows = rows(matrix)
        missing = sorted(MATRIX_HEADERS - set(headers))
        if missing:
            issue("literature search matrix missing columns: " + ", ".join(missing))
        present_types = {row.get("need_type", "").strip().lower() for row in matrix_rows}
        for need in sorted(REQUIRED_NEEDS - present_types):
            issue(f"literature search matrix lacks required need type: {need}")

        for row in matrix_rows:
            need_id = row.get("need_id", "(blank)").strip() or "(blank)"
            need_type = row.get("need_type", "").strip().lower()
            status = row.get("status", "").strip().lower()
            if need_type not in REQUIRED_NEEDS:
                continue
            if status not in FINAL_STATUSES:
                issue(f"{need_id} has no final coverage status")
                continue
            if status in NA_STATUSES:
                if not row.get("evidence_gap", "").strip() or not row.get("model_impact", "").strip():
                    issue(f"{need_id} is not-applicable without rationale and modeling impact")
                continue
            if not row.get("query_zh", "").strip() or not row.get("query_en", "").strip():
                issue(f"{need_id} lacks both Chinese and English queries")
            routes = split_items(row.get("discovery_routes", ""))
            if len(routes) < 2:
                issue(f"{need_id} used fewer than two discovery routes")
            if not row.get("saturation_evidence", "").strip():
                issue(f"{need_id} lacks search-saturation evidence")
            if not row.get("model_impact", "").strip():
                issue(f"{need_id} does not state impact on the modeling route")
            if status in COVERED_STATUSES and not row.get("key_source_ids", "").strip():
                issue(f"{need_id} is covered but has no registered source IDs")
            if status not in COVERED_STATUSES and not row.get("evidence_gap", "").strip():
                issue(f"{need_id} is a gap but does not describe the unresolved evidence")
            if need_type == "exact-near-exact":
                if not row.get("exact_query", "").strip():
                    issue(f"{need_id} lacks exact-title/distinctive-phrase/numerical-fingerprint queries")
                route_text = row.get("discovery_routes", "").lower()
                if "google scholar" not in route_text and "谷歌学术" not in route_text:
                    issue(f"{need_id} does not record a Google Scholar discovery attempt")
                if not any(token in route_text for token in ("openalex", "crossref", "semantic scholar", "doi", "publisher", "出版社")):
                    issue(f"{need_id} lacks an independent scholarly-index or primary-source route")
                if not row.get("chain_search", "").strip():
                    issue(f"{need_id} lacks backward/forward/related-work chain-search evidence")

    registry_rows: list[dict[str, str]] = []
    if not registry.is_file():
        issue("missing sources/source-registry.csv")
    else:
        _, registry_rows = rows(registry)
        if not registry_rows:
            issue("source registry is empty after literature stage")
        source_ids = {row.get("source_id", "").strip() for row in registry_rows}
        for matrix_row in matrix_rows:
            for source_id in split_items(matrix_row.get("key_source_ids", "")):
                if source_id not in source_ids:
                    issue(f"matrix references unknown source_id: {source_id}")
        for row in registry_rows:
            if row.get("decision", "").strip().lower() in {"adopt", "adopted", "include", "included", "采用"}:
                if row.get("verification_status", "").strip().lower() not in VERIFIED:
                    issue(f"adopted source is not verified: {row.get('source_id', '(blank)')}")

    if not log.is_file():
        issue("missing sources/search-log.md")
        log_rows = 0
    else:
        log_rows = markdown_table_rows(log.read_text(encoding="utf-8", errors="replace"))
        if log_rows < 5:
            issue(f"search log has only {log_rows} substantive query rows; expected coverage of the five search needs")

    if not review.is_file():
        issue("missing analysis/literature-review.md")
        review_chars = 0
    else:
        review_text = review.read_text(encoding="utf-8", errors="replace")
        review_chars = len(re.sub(r"\s+", "", review_text))
        if review_chars < 1200:
            issue(f"literature synthesis is only {review_chars} non-whitespace characters")
        if not any(term in review_text for term in ("对本题建模路线的影响", "采用路线", "建模路线影响")):
            issue("literature synthesis lacks an explicit modeling-route impact section")

    result = {
        "project": str(project),
        "matrix_rows": len(matrix_rows),
        "registered_sources": len(registry_rows),
        "search_log_rows": log_rows,
        "literature_review_characters": review_chars,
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
