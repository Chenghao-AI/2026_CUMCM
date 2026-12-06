#!/usr/bin/env python3
"""Generate a deterministic first-pass audit for CSV, TSV, or XLSX data."""

from __future__ import annotations

import argparse
import csv
import math
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Iterable


def read_delimited(path: Path, limit: int) -> tuple[list[str], list[list[object]], str]:
    last_error = None
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                dialect = csv.excel_tab if path.suffix.lower() == ".tsv" else csv.Sniffer().sniff(handle.read(8192))
                handle.seek(0)
                reader = csv.reader(handle, dialect)
                headers = [str(value).strip() for value in next(reader, [])]
                rows = [row for _, row in zip(range(limit), reader)]
            return headers, rows, encoding
        except (UnicodeError, csv.Error) as exc:
            last_error = exc
    raise ValueError(f"could not decode delimited file: {last_error}")


def read_xlsx(path: Path, limit: int) -> tuple[list[str], list[list[object]], str]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("XLSX audit requires openpyxl") from exc
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook[workbook.sheetnames[0]]
    iterator: Iterable[tuple[object, ...]] = sheet.iter_rows(values_only=True)
    headers = ["" if value is None else str(value).strip() for value in next(iterator, ())]
    rows = [list(row) for _, row in zip(range(limit), iterator)]
    return headers, rows, f"xlsx sheet={sheet.title}"


def is_number(value: object) -> bool:
    if value is None or str(value).strip() == "":
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def global_profile(values: list[object]) -> dict[str, float] | None:
    numeric = [float(value) for value in values if is_number(value) and math.isfinite(float(value))]
    if len(numeric) < 4:
        return None
    edge = max(2, len(numeric) // 10)
    differences = [right - left for left, right in zip(numeric, numeric[1:])]
    positive_share = sum(delta > 0 for delta in differences) / len(differences)
    negative_share = sum(delta < 0 for delta in differences) / len(differences)
    first = numeric[:edge]
    last = numeric[-edge:]
    full_range = max(numeric) - min(numeric)
    return {
        "start": numeric[0],
        "end": numeric[-1],
        "delta": numeric[-1] - numeric[0],
        "first_decile_median": median(first),
        "last_decile_median": median(last),
        "tail_range_ratio": (max(last) - min(last)) / full_range if full_range > 0 else 0.0,
        "positive_step_share": positive_share,
        "negative_step_share": negative_share,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-rows", type=int, default=100000)
    args = parser.parse_args()
    path = args.input.resolve()
    if path.suffix.lower() in {".csv", ".tsv"}:
        headers, rows, source_note = read_delimited(path, args.max_rows)
    elif path.suffix.lower() == ".xlsx":
        headers, rows, source_note = read_xlsx(path, args.max_rows)
    else:
        raise ValueError("supported formats: .csv, .tsv, .xlsx")

    width = max([len(headers), *(len(row) for row in rows)] or [0])
    headers += [f"unnamed_{index + 1}" for index in range(len(headers), width)]
    normalized = [list(row) + [None] * (width - len(row)) for row in rows]
    duplicate_rows = len(normalized) - len({tuple(str(value) for value in row) for row in normalized})

    lines = [
        f"# 数据审计：{path.name}", "", f"- 读取方式：{source_note}",
        f"- 已扫描行数：{len(normalized)}", f"- 列数：{width}", f"- 完全重复行：{duplicate_rows}", "",
        "| 列 | 缺失 | 唯一值 | 数值占比 | 数值最小值 | 数值最大值 |", "|---|---:|---:|---:|---:|---:|",
    ]
    for index, header in enumerate(headers):
        values = [row[index] for row in normalized]
        nonblank = [value for value in values if value is not None and str(value).strip() != ""]
        missing = len(values) - len(nonblank)
        numeric = [float(value) for value in nonblank if is_number(value)]
        unique = len(Counter(str(value) for value in nonblank))
        ratio = len(numeric) / len(nonblank) if nonblank else 0.0
        lines.append(
            f"| {header or '(blank header)'} | {missing} | {unique} | {ratio:.1%} | "
            f"{min(numeric) if numeric else ''} | {max(numeric) if numeric else ''} |"
        )
    lines.extend([
        "", "## 全域顺序形态初筛", "",
        "以下指标保留原始行顺序，用于提示趋势、收敛/发散、平台或尾部变化；它们不能替代结合题意的全域作图和分组诊断。",
        "", "| 数值列 | 起点 | 终点 | 终点-起点 | 首10%中位数 | 末10%中位数 | 末10%极差/全域极差 | 正步占比 | 负步占比 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    profile_count = 0
    for index, header in enumerate(headers):
        profile = global_profile([row[index] for row in normalized])
        if profile is None:
            continue
        profile_count += 1
        lines.append(
            f"| {header or '(blank header)'} | {profile['start']:.6g} | {profile['end']:.6g} | "
            f"{profile['delta']:.6g} | {profile['first_decile_median']:.6g} | {profile['last_decile_median']:.6g} | "
            f"{profile['tail_range_ratio']:.3g} | {profile['positive_step_share']:.1%} | {profile['negative_step_share']:.1%} |"
        )
    if profile_count == 0:
        lines.append("| （无足够长的数值列） |  |  |  |  |  |  |  |  |")
    lines.extend(["", "## 需要人工解释的风险", "", "- 单位、业务含义、时间顺序、异常值合理性和抽样偏差需要结合赛题判断。", "- 本报告是结构审计，不自动证明数据适合建模。", ""])
    output = args.output or path.with_name(path.stem + "-audit.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
