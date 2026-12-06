#!/usr/bin/env python3
"""Audit Markdown, TeX, text, DOCX, or PDF reports for release issues."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path


def strip_xml(xml: str) -> str:
    xml = re.sub(r"</w:p>|</w:tr>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    return re.sub(r"<[^>]+>", " ", xml)


def read_pdf_pages(path: Path) -> list[str]:
    try:
        import fitz  # type: ignore

        with fitz.open(path) as document:
            return [page.get_text() for page in document]
    except Exception:
        try:
            from pypdf import PdfReader  # type: ignore

            return [page.extract_text() or "" for page in PdfReader(str(path)).pages]
        except Exception as exc:
            raise RuntimeError(f"PDF text extraction failed: {exc}") from exc


def read_first_page_layout(path: Path) -> dict[str, float | int]:
    """Return text-density geometry for the first page when PyMuPDF is available."""
    import fitz  # type: ignore

    with fitz.open(path) as document:
        if not document:
            return {"characters": 0, "vertical_span_ratio": 0.0, "bottom_ratio": 0.0}
        page = document[0]
        ys: list[float] = []
        for block in page.get_text("dict").get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if span.get("text", "").strip():
                        ys.extend([float(span["bbox"][1]), float(span["bbox"][3])])
        compact = re.sub(r"\s+", "", page.get_text())
        if not ys or page.rect.height <= 0:
            return {"characters": len(compact), "vertical_span_ratio": 0.0, "bottom_ratio": 0.0}
        return {
            "characters": len(compact),
            "vertical_span_ratio": (max(ys) - min(ys)) / float(page.rect.height),
            "bottom_ratio": max(ys) / float(page.rect.height),
        }


def read_report(path: Path) -> tuple[str, list[str] | None, dict[str, str]]:
    suffix = path.suffix.lower()
    metadata: dict[str, str] = {}
    if suffix == ".docx":
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", errors="replace")
            core = archive.read("docProps/core.xml").decode("utf-8", errors="replace") if "docProps/core.xml" in archive.namelist() else ""
        author = re.search(r"<dc:creator>(.*?)</dc:creator>", core, re.DOTALL)
        if author:
            metadata["author"] = author.group(1).strip()
        margins = re.findall(r"<w:pgMar\b([^>]*)/?>", xml)
        if margins:
            for side in ("top", "bottom", "left", "right"):
                values = re.findall(rf'w:{side}="(\d+)"', " ".join(margins))
                if values:
                    metadata[f"margin_{side}_twips"] = min(values, key=int)
        return strip_xml(xml), None, metadata
    if suffix == ".pdf":
        pages = read_pdf_pages(path)
        try:
            import fitz  # type: ignore

            with fitz.open(path) as document:
                metadata = {key: str(value or "") for key, value in document.metadata.items()}
        except Exception:
            pass
        return "\n".join(pages), pages, metadata
    return path.read_text(encoding="utf-8", errors="replace"), None, metadata


def contains_heading(text: str, term: str) -> bool:
    return bool(re.search(rf"(?:^|\n)\s*(?:[一二三四五六七八九十]+[、.]|\d+(?:\.\d+)*\s*)?{re.escape(term)}(?:\s|$|：|:)", text, re.IGNORECASE))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--profile", choices=["general", "cumcm-2026"], default="general")
    parser.add_argument("--release", action="store_true", help="Treat final-paper completeness checks as blocking")
    parser.add_argument("--allow-exemplar-discussion", action="store_true", help="Allow explicit exemplar comparison in the submitted report")
    parser.add_argument("--identity-terms", type=Path, help="UTF-8 file containing one prohibited identity term per line")
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()
    path = args.report.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not path.is_file():
        errors.append(f"report not found: {path}")
        text, pages, metadata = "", None, {}
    else:
        try:
            text, pages, metadata = read_report(path)
        except Exception as exc:
            errors.append(str(exc))
            text, pages, metadata = "", None, {}
    lower = text.lower()
    compact_lower = re.sub(r"\s+", "", lower)

    placeholder_patterns = [r"\bTODO\b", r"\bTBD\b", r"<待补[^>]*>", r"待补充", r"占位符"]
    if path.suffix.lower() != ".tex":
        placeholder_patterns.append(r"\{\{[^}]+\}\}")
    else:
        placeholder_patterns.append(r"\{\{[A-Z_][A-Z0-9_]*\}\}")
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in placeholder_patterns):
        errors.append("report contains unresolved placeholders")
    if re.search(r"[A-Za-z]:\\(?:Users|Documents and Settings)\\", text):
        errors.append("report leaks an absolute local Windows path")
    if any(term in text for term in ("保证国奖", "必获国奖", "国奖级报告")):
        warnings.append("report contains an unsupported award-level claim")
    if not args.allow_exemplar_discussion:
        exemplar_terms = ("国奖论文", "获奖论文", "范文对比", "参考论文对比", "exemplar paper", "award paper")
        found = [term for term in exemplar_terms if term.lower() in lower]
        if found:
            (errors if args.release else warnings).append(
                "submitted report discusses exemplar/award-paper comparison: " + ", ".join(found)
            )
    internal_terms = ("用户确认", "阶段门", "审计闭环", "失败工单", "本插件", "提示词")
    found_internal = [term for term in internal_terms if term in text]
    if found_internal:
        (errors if args.release else warnings).append(
            "submitted report contains internal workflow language: " + ", ".join(found_internal)
        )

    section_terms = {
        "abstract": ["摘要", "摘 要", r"摘\quad 要", "abstract"],
        "problem": ["问题重述", "problem statement"],
        "analysis": ["问题分析", "总体分析", "分析", "analysis"],
        "assumptions": ["模型假设", "假设", "assumptions"],
        "model": ["模型", "model formulation", "methodology"],
        "algorithm": ["求解", "算法", "algorithm", "solver"],
        "validation": ["模型检验", "敏感性", "误差分析", "validation", "sensitivity"],
        "limitations": ["局限", "缺点", "limitations"],
        "conclusion": ["结论", "结果汇总", "conclusion"],
        "references": ["参考文献", "references", "thebibliography"],
    }
    for section, terms in section_terms.items():
        if not any(term.lower() in lower or re.sub(r"\s+", "", term.lower()) in compact_lower for term in terms):
            warnings.append(f"could not detect section: {section}")

    if not re.search(r"\d", text):
        warnings.append("report contains no detectable quantitative result")
    minimum_chars = 8000 if args.profile == "cumcm-2026" else 4000
    if len(re.sub(r"\s+", "", text)) < minimum_chars:
        warnings.append(f"report may be evidence-starved: fewer than {minimum_chars} non-whitespace characters")
    if not re.search(r"(?:图|Figure)\s*\d+|\\begin\{figure\}", text, re.IGNORECASE):
        warnings.append("report has no detectable numbered figure")
    if not re.search(r"(?:表|Table)\s*\d+|\\begin\{(?:table|longtable)\}", text, re.IGNORECASE):
        warnings.append("report has no detectable numbered table")

    if args.identity_terms and args.identity_terms.exists():
        terms = [line.strip() for line in args.identity_terms.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]
        for term in terms:
            if term in text or any(term.lower() in value.lower() for value in metadata.values()):
                errors.append(f"report contains prohibited identity term: {term}")
    author = metadata.get("author", "").strip()
    if author and author.lower() not in {"anonymous", "", "none"}:
        warnings.append("document metadata contains a non-empty author field")

    if args.profile == "cumcm-2026":
        if path.stat().st_size > 20 * 1024 * 1024:
            errors.append("electronic paper exceeds 20 MB")
        if pages is None:
            warnings.append("page-level CUMCM checks require a PDF; repeat audit on the final PDF")
            if path.suffix.lower() == ".docx":
                for side in ("top", "bottom", "left", "right"):
                    value = metadata.get(f"margin_{side}_twips")
                    if value is None:
                        warnings.append(f"could not verify DOCX {side} margin")
                    elif int(value) < 1417:
                        errors.append(f"DOCX {side} margin is below 2.5 cm")
        else:
            if not pages:
                errors.append("PDF has no pages")
            else:
                first = pages[0]
                if "摘要" not in re.sub(r"\s+", "", first):
                    errors.append("electronic paper page 1 is not detectable as the abstract page")
                if "承诺书" in first or "编号专用" in first:
                    errors.append("electronic paper contains prohibited commitment/numbering front matter")
                if len(re.sub(r"\s+", "", first)) > 2500:
                    warnings.append("abstract page is unusually dense; verify title, abstract, and keywords fit on one page")
                try:
                    first_layout = read_first_page_layout(path)
                    if first_layout["characters"] < 700:
                        (errors if args.release else warnings).append(
                            f"abstract page is too sparse for a substantive near-full first page: {first_layout['characters']} characters"
                        )
                    if first_layout["vertical_span_ratio"] < 0.68 or first_layout["bottom_ratio"] < 0.82:
                        (errors if args.release else warnings).append(
                            "abstract page does not occupy a near-full vertical reading area: "
                            f"span={first_layout['vertical_span_ratio']:.3f}, bottom={first_layout['bottom_ratio']:.3f}"
                        )
                except Exception as exc:
                    (errors if args.release else warnings).append(f"could not verify first-page layout density: {exc}")
            early = "\n".join(pages[:5])
            if contains_heading(early, "目录"):
                errors.append("body contains a prohibited directory")
            appendix_index = next(
                (
                    index
                    for index, page in enumerate(pages[1:], start=1)
                    if contains_heading(page, "附录")
                    or re.search(r"(?:^|\n)\s*(?:附录\s*[A-Z0-9.]|Appendix\b)", page, re.IGNORECASE)
                    or re.search(r"(?:^|\n)\s*[A-Z]\s+支撑材料说明", page)
                ),
                None,
            )
            body_pages = appendix_index if appendix_index is not None else len(pages)
            if body_pages > 30:
                errors.append(f"body exceeds 30 pages: detected {body_pages}")
            if body_pages < 28:
                (errors if args.release else warnings).append(
                    f"body plus references is only {body_pages} pages; target 28--30 pages by adding necessary "
                    "derivations, intermediate results, algorithm diagrams, analytical figures, and validation, never filler"
                )
            if appendix_index is None:
                (errors if args.release else warnings).append("no appendix heading detected in the final PDF")

    result = {
        "report": str(path),
        "profile": args.profile,
        "page_count": len(pages) if pages is not None else None,
        "body_reference_pages": body_pages if args.profile == "cumcm-2026" and pages is not None and pages else None,
        "characters": len(text),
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
