#!/usr/bin/env python3
"""Compile a Chinese LaTeX competition report with MiKTeX XeLaTeX."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path


UNRESOLVED = (
    r"LaTeX Warning: Citation .* undefined",
    r"LaTeX Warning: Reference .* undefined",
    r"There were undefined references",
)


def candidates() -> list[Path]:
    found: list[Path] = []
    on_path = shutil.which("xelatex")
    if on_path:
        found.append(Path(on_path))
    miktex_home = os.environ.get("MIKTEX_HOME")
    if miktex_home:
        found.append(Path(miktex_home) / "miktex/bin/x64/xelatex.exe")
    local = os.environ.get("LOCALAPPDATA")
    program_files = os.environ.get("ProgramFiles")
    if local:
        found.append(Path(local) / "Programs/MiKTeX/miktex/bin/x64/xelatex.exe")
    if program_files:
        found.append(Path(program_files) / "MiKTeX/miktex/bin/x64/xelatex.exe")
    unique: list[Path] = []
    for item in found:
        resolved = item.resolve()
        if resolved.is_file() and resolved not in unique:
            unique.append(resolved)
    return unique


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex_file", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--passes", type=int, default=2)
    parser.add_argument("--output-json", type=Path)
    args = parser.parse_args()

    tex = args.tex_file.resolve()
    if not tex.is_file() or tex.suffix.lower() != ".tex":
        raise SystemExit(f"TeX source not found: {tex}")
    engines = candidates()
    if not engines:
        raise SystemExit("xelatex was not found on PATH or in common MiKTeX locations")
    engine = engines[0]
    output_dir = (args.output_dir.resolve() if args.output_dir else tex.parent)
    output_dir.mkdir(parents=True, exist_ok=True)

    combined = ""
    commands: list[list[str]] = []
    for _ in range(max(2, args.passes)):
        command = [
            str(engine),
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            f"-output-directory={output_dir}",
            tex.name,
        ]
        commands.append(command)
        run = subprocess.run(
            command,
            cwd=tex.parent,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        combined += run.stdout
        if run.returncode:
            print(run.stdout)
            return run.returncode

    pdf = output_dir / f"{tex.stem}.pdf"
    log = output_dir / f"{tex.stem}.log"
    log_text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else combined
    errors = []
    if not pdf.is_file():
        errors.append("compiled PDF is missing")
    for pattern in UNRESOLVED:
        if re.search(pattern, log_text):
            errors.append(f"unresolved LaTeX diagnostic: {pattern}")
    overfull = len(re.findall(r"Overfull \\hbox", log_text))
    warnings = []
    if overfull:
        warnings.append(f"compile log contains {overfull} overfull hbox warning(s); inspect rendered pages")

    result = {
        "tex": str(tex),
        "pdf": str(pdf),
        "engine": str(engine),
        "passes": len(commands),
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
