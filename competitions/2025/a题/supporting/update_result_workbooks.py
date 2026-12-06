"""Populate the three official result workbooks from EXP202.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04.
"""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
FINAL = json.loads(
    (ROOT / "experiments/results/EXP202-final-solutions.json").read_text(encoding="utf-8")
)
OUT = ROOT / "supporting/results"


def save_question_3() -> None:
    path = OUT / "result1.xlsx"
    wb = load_workbook(path)
    ws = wb.active
    plans = FINAL["Q3"]["M1"]["plans"]
    for row, plan in zip(range(2, 5), plans):
        values = [
            plan["heading_deg"], plan["speed"], row - 1,
            *plan["release_position"], *plan["detonation_position"],
            plan["individual_duration"],
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row, col).value = value
    wb.save(path)


def save_question_4() -> None:
    path = OUT / "result2.xlsx"
    wb = load_workbook(path)
    ws = wb.active
    plans = FINAL["Q4"]["M1"]["plans"]
    for row, plan in zip(range(2, 5), plans):
        values = [
            plan["uav"], plan["heading_deg"], plan["speed"],
            *plan["release_position"], *plan["detonation_position"],
            plan["individual_duration"],
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row, col).value = value
    wb.save(path)


def save_question_5() -> None:
    path = OUT / "result3.xlsx"
    wb = load_workbook(path)
    ws = wb.active
    by_uav: dict[str, list[dict]] = {f"FY{i}": [] for i in range(1, 6)}
    for missile in ("M1", "M2", "M3"):
        for plan in FINAL["Q5"][missile]["plans"]:
            by_uav[plan["uav"]].append(plan)
    row = 2
    for uav in by_uav:
        plans = by_uav[uav]
        for slot in range(1, 4):
            plan = plans[slot - 1] if slot <= len(plans) else None
            values = [uav, None, None, slot, None, None, None, None, None, None, None, None]
            if plan is not None:
                values = [
                    uav, plan["heading_deg"], plan["speed"], slot,
                    *plan["release_position"], *plan["detonation_position"],
                    plan["individual_duration"], plan["missile"],
                ]
            for col, value in enumerate(values, 1):
                ws.cell(row, col).value = value
            row += 1
    wb.save(path)


if __name__ == "__main__":
    save_question_3()
    save_question_4()
    save_question_5()
