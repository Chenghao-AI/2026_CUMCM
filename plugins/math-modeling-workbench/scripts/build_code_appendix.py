#!/usr/bin/env python3
"""Generate a complete Markdown support-file list and source-code appendix."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path


TRUE_VALUES = {"1", "yes", "true", "y", "是"}
CODE_SUFFIXES = {".py", ".r", ".m", ".jl", ".sql", ".sh", ".ps1", ".tex"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def notebook_code(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cells = []
    for index, cell in enumerate(notebook.get("cells", []), start=1):
        if cell.get("cell_type") == "code":
            cells.append(f"# Cell {index}\n" + "".join(cell.get("source", [])))
    return "\n\n".join(cells)


def fence_for(path: Path) -> str:
    return {".py": "python", ".r": "r", ".m": "matlab", ".jl": "julia", ".sql": "sql", ".sh": "bash", ".ps1": "powershell", ".tex": "latex", ".ipynb": "python"}.get(path.suffix.lower(), "text")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--identity-terms", type=Path)
    args = parser.parse_args()

    project = args.project.resolve()
    manifest = (args.manifest or project / "supporting/supporting-materials-manifest.csv").resolve()
    output = (args.output or project / "paper/appendix/code-listing.md").resolve()
    identity_file = (args.identity_terms or project / "state/identity-terms.txt").resolve()
    if not manifest.is_file():
        raise ValueError(f"manifest not found: {manifest}")

    with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row.get("include", "").strip().lower() in TRUE_VALUES]
    if not rows:
        raise ValueError("manifest contains no included files")

    identity_terms = []
    if identity_file.is_file():
        identity_terms = [line.strip() for line in identity_file.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]

    included_paths = {Path(row.get("path", "")).as_posix() for row in rows}
    program_files = [path for root in (project / "models/src", project / "data/scripts") if root.is_dir() for path in root.rglob("*") if path.is_file() and path.suffix.lower() in CODE_SUFFIXES | {".ipynb"}]
    missing = [path.relative_to(project).as_posix() for path in program_files if path.relative_to(project).as_posix() not in included_paths]
    if missing:
        raise ValueError("program files missing from support manifest: " + ", ".join(missing))

    lines = ["# 附录：支撑材料与完整源程序", "", "## A. 支撑材料文件列表", "", "| 路径 | 作用 | 关联结论 | SHA-256 |", "|---|---|---|---|"]
    resolved: list[tuple[dict[str, str], Path, str]] = []
    for row in rows:
        relative = row.get("path", "").strip()
        path = (project / relative).resolve()
        if project not in path.parents or not path.is_file():
            raise ValueError(f"manifest path is missing or escapes project: {relative}")
        digest = sha256(path)
        resolved.append((row, path, digest))
        lines.append(f"| `{Path(relative).as_posix()}` | {row.get('role', '')} | {row.get('related_claims', '')} | `{digest}` |")

    appendix_rows = [
        item for item in resolved
        if item[0].get("appendix_listing", "").strip().lower() in TRUE_VALUES
    ]
    if program_files and not appendix_rows:
        raise ValueError("programs exist but no manifest row is marked appendix_listing=yes")

    lines.extend(["", "## B. 完整、可运行的核心源程序代码", "", "以下核心代码与支撑材料中的源文件逐字节对应；其余程序、二进制数据和大篇幅中间结果仅列在文件清单中。", ""])
    listed = 0
    for row, path, digest in appendix_rows:
        suffix = path.suffix.lower()
        if suffix not in CODE_SUFFIXES | {".ipynb"}:
            raise ValueError(f"appendix_listing is not a source-code file: {path.relative_to(project)}")
        content = notebook_code(path) if suffix == ".ipynb" else path.read_text(encoding="utf-8", errors="strict")
        if re.search(r"[A-Za-z]:\\(?:Users|Documents and Settings)\\", content):
            raise ValueError(f"absolute local path leak in source file: {path.relative_to(project)}")
        for term in identity_terms:
            if term in content:
                raise ValueError(f"identity term found in source file {path.relative_to(project)}: {term}")
        relative = path.relative_to(project).as_posix()
        lines.extend([f"### B.{listed + 1} `{relative}`", "", f"SHA-256: `{digest}`", "", f"```{fence_for(path)}", content.rstrip(), "```", ""])
        listed += 1
    if listed == 0:
        lines.extend(["本论文没有用到程序。", ""])

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
