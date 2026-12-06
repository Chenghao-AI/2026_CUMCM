#!/usr/bin/env python3
"""Verify that a final PDF has complete, current rendered-page visual-QA evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from audit_report import read_pdf_pages


def marker(text: str, name: str) -> str | None:
    match = re.search(rf"(?im)^\s*{re.escape(name)}\s*:\s*(.+?)\s*$", text)
    return match.group(1).strip() if match else None


def page_numbers(value: str | None) -> set[int]:
    return {int(item) for item in re.findall(r"\d+", value or "")}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_visual_evidence(project: Path, report: Path, release: bool = False, render_dir: Path | None = None) -> dict[str, object]:
    project = project.resolve()
    report = report.resolve()
    render_dir = (render_dir or project / "paper/qa/rendered").resolve()
    errors: list[str] = []
    warnings: list[str] = []

    def issue(message: str) -> None:
        (errors if release else warnings).append(message)

    if not report.is_file():
        errors.append(f"report not found: {report}")
        pages: list[str] = []
    else:
        try:
            pages = read_pdf_pages(report)
        except Exception as exc:
            errors.append(f"could not read PDF pages: {exc}")
            pages = []

    qa_path = project / "paper/visual-qa.md"
    qa_text = qa_path.read_text(encoding="utf-8", errors="replace") if qa_path.is_file() else ""
    if not qa_text:
        issue("paper/visual-qa.md is missing or empty")
    elif report.is_file() and qa_path.stat().st_mtime < report.stat().st_mtime:
        issue("paper/visual-qa.md is older than the final PDF; inspect the latest build")
    if report.is_file():
        recorded_hash = (marker(qa_text, "pdf_sha256") or "").lower()
        actual_hash = sha256(report).lower()
        if recorded_hash != actual_hash:
            issue("visual QA pdf_sha256 is missing or does not match the final PDF")

    required_zero = ("edge_crossings", "text_overlaps", "clipped_objects", "table_overflows")
    for name in required_zero:
        if marker(qa_text, name) != "0":
            issue(f"visual QA does not certify {name}: 0")
    for name in ("first_page_fill", "code_listing_legibility", "every_page_thumbnail_scan"):
        value = (marker(qa_text, name) or "").lower()
        if "pass" not in value and "nearly-full" not in value:
            issue(f"visual QA lacks a pass verdict for {name}")

    recorded_total = marker(qa_text, "total_pages")
    if pages and recorded_total != str(len(pages)):
        issue(f"visual QA total_pages is {recorded_total or '(missing)'} but PDF has {len(pages)} pages")
    appendix_start = marker(qa_text, "appendix_start_page")
    if not appendix_start or not appendix_start.isdigit():
        issue("visual QA lacks a numeric appendix_start_page")

    flow_pages = {index + 1 for index, text in enumerate(pages) if re.search(r"流程|flowchart|workflow", text, re.IGNORECASE)}
    inspected_flow_pages = page_numbers(marker(qa_text, "flowchart_pages_inspected"))
    missing_flow_pages = sorted(flow_pages - inspected_flow_pages)
    if missing_flow_pages:
        issue("visual QA omitted flowchart/workflow pages: " + ", ".join(map(str, missing_flow_pages)))

    rendered: list[Path] = []
    if render_dir.is_dir():
        rendered = sorted(
            path for path in render_dir.iterdir()
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"} and re.search(r"page[-_ ]?0*\d+", path.stem, re.IGNORECASE)
        )
    if pages and len(rendered) != len(pages):
        issue(f"rendered-page inventory has {len(rendered)} images but PDF has {len(pages)} pages")
    rendered_numbers = [
        int(match.group(1))
        for path in rendered
        if (match := re.search(r"page[-_ ]?0*(\d+)", path.stem, re.IGNORECASE))
    ]
    if pages and sorted(rendered_numbers) != list(range(1, len(pages) + 1)):
        issue("rendered pages must be exactly one image for every page number from 1 through the PDF page count")
    if report.is_file() and rendered and min(path.stat().st_mtime for path in rendered) < report.stat().st_mtime:
        issue("one or more rendered page images are older than the final PDF")

    result = {
        "project": str(project),
        "report": str(report),
        "render_dir": str(render_dir),
        "pdf_pages": len(pages),
        "rendered_pages": len(rendered),
        "flow_pages_detected": sorted(flow_pages),
        "flow_pages_inspected": sorted(inspected_flow_pages),
        "errors": errors,
        "warnings": warnings,
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--render-dir", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()
    result = audit_visual_evidence(args.project, args.report, args.release, args.render_dir)
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
