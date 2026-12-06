#!/usr/bin/env python3
"""Build a deterministic anonymous ZIP from the support-material manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path


TRUE_VALUES = {"1", "yes", "true", "y", "是"}
TEXT_SUFFIXES = {".py", ".r", ".m", ".jl", ".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml", ".tex"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--identity-terms", type=Path)
    args = parser.parse_args()

    project = args.project.resolve()
    manifest = (args.manifest or project / "supporting/supporting-materials-manifest.csv").resolve()
    output = (args.output or project / "release/supporting-materials.zip").resolve()
    identity_file = (args.identity_terms or project / "state/identity-terms.txt").resolve()
    if not manifest.is_file():
        raise ValueError(f"manifest not found: {manifest}")

    with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if "sha256" not in fieldnames:
        raise ValueError("manifest is missing sha256 column")
    selected = [row for row in rows if row.get("include", "").strip().lower() in TRUE_VALUES]
    if not selected:
        raise ValueError("manifest contains no files marked for inclusion")

    identity_terms = []
    if identity_file.is_file():
        identity_terms = [line.strip() for line in identity_file.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]

    files: list[tuple[Path, str, str]] = []
    for row in selected:
        relative = row.get("path", "").strip()
        source = (project / relative).resolve()
        if project not in source.parents or not source.is_file():
            raise ValueError(f"manifest path is missing or escapes project: {relative}")
        archive_name = Path(relative).as_posix()
        if source.suffix.lower() in TEXT_SUFFIXES:
            text = source.read_text(encoding="utf-8", errors="replace")
            if re.search(r"[A-Za-z]:\\(?:Users|Documents and Settings)\\", text):
                raise ValueError(f"absolute local path leak in support file: {relative}")
            for term in identity_terms:
                if term in text:
                    raise ValueError(f"identity term found in support file {relative}: {term}")
        digest = sha256(source)
        recorded = row.get("sha256", "").strip().lower()
        if recorded and recorded != digest.lower():
            raise ValueError(f"manifest hash mismatch: {relative}")
        row["sha256"] = digest
        files.append((source, archive_name, digest))

    with manifest.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    output.parent.mkdir(parents=True, exist_ok=True)
    fixed_time = (2026, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, archive_name, _ in sorted(files, key=lambda item: item[1]):
            info = zipfile.ZipInfo(archive_name, fixed_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.read_bytes())
        info = zipfile.ZipInfo("supporting/supporting-materials-manifest.csv", fixed_time)
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, manifest.read_bytes())

    result = {
        "output": str(output),
        "size_bytes": output.stat().st_size,
        "sha256": sha256(output),
        "manifest_updated": str(manifest),
        "files": [{"path": archive_name, "sha256": digest} for _, archive_name, digest in files],
    }
    report = output.with_suffix(".build.json")
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
