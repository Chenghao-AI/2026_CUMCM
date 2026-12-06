#!/usr/bin/env python3
"""Audit a competition paper, appendix, evidence registries, and support package."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path

from audit_report import contains_heading, read_report
from audit_visual_qa import audit_visual_evidence


TRUE_VALUES = {"1", "yes", "true", "y", "是"}


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def split_ids(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;,|]", value or "") if item.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def strip_tex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def latex_dependencies(project: Path, tex_sources: list[Path]) -> set[Path]:
    """Resolve TeX inputs, code listings, bibliographies, and figures from paper/ as compile cwd."""
    paper_dir = project / "paper"
    dependencies: set[Path] = set(tex_sources)
    patterns = {
        "tex": re.compile(r"\\(?:input|include)\s*\{([^}]+)\}"),
        "listing": re.compile(r"\\lstinputlisting(?:\[[^]]*\])?\s*\{([^}]+)\}"),
        "graphic": re.compile(r"\\includegraphics(?:\[[^]]*\])?\s*\{([^}]+)\}"),
        "bib": re.compile(r"\\bibliography\s*\{([^}]+)\}"),
    }
    for tex in tex_sources:
        content = strip_tex_comments(tex.read_text(encoding="utf-8", errors="replace"))
        for kind, pattern in patterns.items():
            for raw in pattern.findall(content):
                for item in raw.split(",") if kind == "bib" else [raw]:
                    relative = item.strip()
                    if not relative or "#" in relative or "\\" in relative:
                        continue
                    base = (paper_dir / relative).resolve()
                    candidates = [base]
                    if kind == "tex" and not base.suffix:
                        candidates.append(base.with_suffix(".tex"))
                    elif kind == "bib" and not base.suffix:
                        candidates.append(base.with_suffix(".bib"))
                    elif kind == "graphic" and not base.suffix:
                        candidates.extend(base.with_suffix(suffix) for suffix in (".pdf", ".png", ".jpg", ".jpeg", ".eps"))
                    found = next((candidate for candidate in candidates if candidate.is_file()), None)
                    if found is not None and (found == project or project in found.parents):
                        dependencies.add(found)
    return dependencies


CHINESE_NUMERALS = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}


def is_bold_span(span: dict[str, object]) -> bool:
    font = str(span.get("font", "")).lower()
    flags = int(span.get("flags", 0) or 0)
    return bool(flags & 16) or any(token in font for token in ("bold", "black", "demi", "heiti", "simhei", "cmbx", "bx"))


def choose_main_tex(project: Path, report: Path, tex_sources: list[Path]) -> Path | None:
    """Choose the report source while allowing standalone TeX supplements."""
    candidates = [
        path
        for path in tex_sources
        if "\\documentclass" in strip_tex_comments(path.read_text(encoding="utf-8", errors="replace"))
    ]
    expected = project / "paper" / f"{report.stem}.tex"
    if expected in candidates:
        return expected
    conventional = project / "paper/main.tex"
    if conventional in candidates:
        return conventional
    return candidates[0] if len(candidates) == 1 else None


def audit_abstract_emphasis(report: Path, claims: list[dict[str, str]], release: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    def issue(message: str) -> None:
        (errors if release else warnings).append(message)

    expected: list[tuple[str, list[str]]] = []
    seen: set[str] = set()
    for claim in claims:
        subproblem = claim.get("subproblem", "").strip()
        match = re.fullmatch(r"[Qq](\d+)", subproblem)
        if not match or subproblem.lower() in seen:
            continue
        seen.add(subproblem.lower())
        number = int(match.group(1))
        tokens = [f"Q{number}", f"问题{number}"]
        if number in CHINESE_NUMERALS:
            tokens.append(f"问题{CHINESE_NUMERALS[number]}")
        expected.append((subproblem, tokens))
    if not expected:
        return errors, warnings
    try:
        import fitz  # type: ignore

        with fitz.open(report) as document:
            page = document[0]
            spans = [
                span
                for block in page.get_text("dict").get("blocks", [])
                for line in block.get("lines", [])
                for span in line.get("spans", [])
                if str(span.get("text", "")).strip()
            ]
    except Exception as exc:
        issue(f"could not inspect abstract font emphasis: {exc}")
        return errors, warnings

    located: list[tuple[str, int]] = []
    for subproblem, tokens in expected:
        index = next((i for i, span in enumerate(spans) if any(token.lower() in re.sub(r"\s+", "", str(span.get("text", ""))).lower() for token in tokens)), None)
        if index is None:
            issue(f"abstract page lacks a question-ordered paragraph label for {subproblem}")
            continue
        located.append((subproblem, index))
        if not is_bold_span(spans[index]):
            issue(f"abstract question label is not bold for {subproblem}")
    located.sort(key=lambda item: item[1])
    if [name for name, _ in located] != [name for name, _ in expected if any(name == found for found, _ in located)]:
        issue("abstract question paragraphs are not in claim/subproblem order")
    for position, (subproblem, start) in enumerate(located):
        stop = located[position + 1][1] if position + 1 < len(located) else len(spans)
        has_bold_number = any(
            is_bold_span(span) and re.search(r"\d", str(span.get("text", "")))
            for span in spans[start + 1:stop]
        )
        if not has_bold_number:
            issue(f"abstract paragraph for {subproblem} has no bold numerical result")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--profile", choices=["general", "cumcm-2026"], default="general")
    parser.add_argument("--support-package", type=Path)
    parser.add_argument("--release", action="store_true", help="Treat missing release evidence as blocking")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()

    project = args.project.resolve()
    report = args.report.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not project.is_dir():
        errors.append(f"project not found: {project}")
    if not report.is_file():
        errors.append(f"report not found: {report}")
        text, pages, metadata = "", None, {}
    else:
        try:
            text, pages, metadata = read_report(report)
        except Exception as exc:
            errors.append(str(exc))
            text, pages, metadata = "", None, {}
    compact_text = re.sub(r"\s+", "", text)

    visual_qa = project / "paper/visual-qa.md"
    if visual_qa.exists():
        visual_text = visual_qa.read_text(encoding="utf-8", errors="replace")
        required_visual_markers = {
            "flowchart_pages_inspected:": r"flowchart_pages_inspected:\s*\S+",
            "edge_crossings: 0": r"edge_crossings:\s*0\b",
            "text_overlaps: 0": r"text_overlaps:\s*0\b",
            "appendix_start_page:": r"appendix_start_page:\s*\d+",
        }
        for label, pattern in required_visual_markers.items():
            if not re.search(pattern, visual_text, re.IGNORECASE):
                (errors if args.release else warnings).append(f"visual QA record lacks verified marker: {label}")
    else:
        (errors if args.release else warnings).append("paper/visual-qa.md is missing; render and inspect every flowchart and representative appendix pages")

    visual_result = audit_visual_evidence(project, report, release=args.release)
    errors.extend(visual_result["errors"])
    warnings.extend(visual_result["warnings"])

    tex_sources = sorted((project / "paper").rglob("*.tex")) if (project / "paper").is_dir() else []
    if not tex_sources:
        (errors if args.release else warnings).append("authoritative LaTeX report source is missing from paper/")
    elif report.is_file() and report.suffix.lower() == ".pdf":
        newest_tex = max(tex_sources, key=lambda path: path.stat().st_mtime)
        if report.stat().st_mtime < newest_tex.stat().st_mtime:
            errors.append(f"release PDF is older than TeX dependency: {newest_tex.relative_to(project).as_posix()}")
        main_source = choose_main_tex(project, report, tex_sources)
        if main_source is None:
            (errors if args.release else warnings).append(
                "could not identify the authoritative TeX source from the PDF stem or paper/main.tex"
            )
        log_path = main_source.with_suffix(".log") if main_source else project / "paper/main.log"
        dependencies = latex_dependencies(project, tex_sources)
        newer_dependencies = sorted(path for path in dependencies if path.stat().st_mtime > report.stat().st_mtime)
        if newer_dependencies:
            errors.append(
                "release PDF is older than referenced TeX/listing/figure dependencies: "
                + ", ".join(path.relative_to(project).as_posix() for path in newer_dependencies[:8])
            )
        if not log_path.exists():
            (errors if args.release else warnings).append("LaTeX compile log is missing")
        else:
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            if re.search(r"Citation .* undefined|Reference .* undefined|There were undefined references", log_text):
                errors.append("LaTeX compile log contains unresolved citations or references")
    elif args.release:
        errors.append("release report must be the PDF compiled from the authoritative TeX source")

    source_files = [path for root in (project / "models/src", project / "data/scripts") if root.is_dir() for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".py", ".r", ".m", ".jl", ".ipynb", ".xlsx", ".xlsm"}]
    tex_combined = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in tex_sources)
    if source_files:
        if "附录" not in text:
            errors.append("programs were used but the paper has no appendix")
        if "支撑材料" not in text:
            errors.append("paper appendix does not contain a supporting-material file list")
        if not any(term in compact_text for term in ("完整、可运行", "完整可运行", "源程序代码", "完整源程序", "完整代码")):
            warnings.append("paper does not explicitly state that complete runnable source code is included")
        for source in source_files:
            if re.sub(r"\s+", "", source.name) not in compact_text:
                (errors if args.release else warnings).append(f"paper appendix does not list program file: {source.relative_to(project).as_posix()}")
    elif "本论文没有用到程序" not in text:
        warnings.append("no program file detected and the appendix does not state that no program was used")

    experiment_registry = project / "experiments/experiment-registry.csv"
    experiments: dict[str, dict[str, str]] = {}
    if experiment_registry.exists():
        experiments = {row.get("experiment_id", "").strip(): row for row in read_rows(experiment_registry) if row.get("experiment_id", "").strip()}
    else:
        errors.append("experiment registry is missing")

    claims_path = project / "paper/claim-evidence-matrix.csv"
    claims: list[dict[str, str]] = []
    if claims_path.exists():
        claims = read_rows(claims_path)
        if not claims:
            (errors if args.release else warnings).append("claim-evidence matrix is empty")
        for claim in claims:
            claim_id = claim.get("claim_id", "(blank)")
            if claim.get("status", "").strip().lower() not in {"supported", "partially-supported", "partially supported", "not-testable", "not testable", "已支持", "部分支持", "不可检验"}:
                warnings.append(f"claim has no recognized evidence status: {claim_id}")
            for experiment_id in split_ids(claim.get("experiment_ids", "")):
                row = experiments.get(experiment_id)
                if row is None:
                    errors.append(f"claim {claim_id} references unknown experiment: {experiment_id}")
                elif row.get("status", "").strip().lower() != "completed":
                    errors.append(f"claim {claim_id} references incomplete experiment: {experiment_id}")
    else:
        (errors if args.release else warnings).append("claim-evidence matrix is missing")
    emphasis_errors, emphasis_warnings = audit_abstract_emphasis(report, claims, args.release)
    errors.extend(emphasis_errors)
    warnings.extend(emphasis_warnings)

    manifest_path = project / "supporting/supporting-materials-manifest.csv"
    included: list[str] = []
    appendix_listings: list[str] = []
    if manifest_path.exists():
        for row in read_rows(manifest_path):
            if row.get("include", "").strip().lower() in TRUE_VALUES:
                relative = row.get("path", "").strip()
                included.append(relative)
                if row.get("appendix_listing", "").strip().lower() in TRUE_VALUES:
                    appendix_listings.append(relative)
                target = (project / relative).resolve()
                if project not in target.parents or not target.is_file():
                    errors.append(f"support manifest path is missing or escapes project: {relative}")
                digest = row.get("sha256", "").strip()
                if args.release and not digest:
                    errors.append(f"support manifest lacks SHA-256: {relative}")
                if digest and target.is_file() and sha256(target).lower() != digest.lower():
                    errors.append(f"support manifest SHA-256 does not match file: {relative}")
        if not included:
            (errors if args.release else warnings).append("support manifest contains no included files")
        if source_files and not appendix_listings:
            (errors if args.release else warnings).append("support manifest marks no core program for complete appendix listing")
        for relative in appendix_listings:
            filename = Path(relative).name.replace("_", r"\_")
            if Path(relative).name not in tex_combined and filename not in tex_combined:
                (errors if args.release else warnings).append(f"core program is not embedded by the TeX appendix: {relative}")
    else:
        (errors if args.release else warnings).append("supporting-materials manifest is missing")

    package = args.support_package.resolve() if args.support_package else None
    if package:
        if not package.is_file():
            errors.append(f"support package not found: {package}")
        elif package.stat().st_size > 20 * 1024 * 1024 and args.profile == "cumcm-2026":
            errors.append("support package exceeds 20 MB")
        elif package.suffix.lower() == ".zip":
            with zipfile.ZipFile(package) as archive:
                names = set(archive.namelist())
            for relative in included:
                if Path(relative).as_posix() not in names:
                    errors.append(f"support package lacks manifest file: {relative}")
    elif args.release:
        errors.append("release audit requires --support-package")

    identity_path = project / "state/identity-terms.txt"
    if identity_path.exists():
        terms = [line.strip() for line in identity_path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]
        for term in terms:
            if term in text or any(term.lower() in value.lower() for value in metadata.values()):
                errors.append(f"paper contains prohibited identity term: {term}")

    if args.profile == "cumcm-2026" and pages is not None:
        if pages and "摘要" not in re.sub(r"\s+", "", pages[0]):
            errors.append("electronic paper page 1 is not the abstract page")
        if contains_heading("\n".join(pages[:5]), "目录"):
            errors.append("electronic paper contains a directory")

    result = {
        "project": str(project),
        "report": str(report),
        "profile": args.profile,
        "latex_source_count": len(tex_sources),
        "source_file_count": len(source_files),
        "registered_experiment_count": len(experiments),
        "support_file_count": len(included),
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
