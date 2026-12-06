"""Generate the support-material manifest with SHA-256 hashes.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

PROJECT=Path(__file__).resolve().parents[1]
FILES=[
    ("models/src/smoke_geometry.py","core geometry","C01;C02;C03;C04;C05;C06"),
    ("models/src/optimize_strategies.py","optimization routines","C02;C03;C04;C05;C06"),
    ("models/src/run_models.py","initial experiment entry","C01;C02;C03;C04"),
    ("models/src/refine_candidates.py","controlled refinement","C02;C03;C04;C05"),
    ("models/src/probe_q5_extra_bombs.py","Q5 capacity probes","C05;C06"),
    ("models/src/augment_q5_solution.py","Q5 M3 augmentation","C05;C06"),
    ("models/src/refine_q5_joint.py","Q5 coupled UAV refinement","C05;C06"),
    ("models/src/optimize_q5_collective.py","Q5 all-cloud all-missile collaborative optimization","C05;C06"),
    ("models/src/validate_models.py","validation suite","C01;C02;C03;C04;C05;C06;C07"),
    ("models/src/finalize_solutions.py","canonical selection","C01;C02;C03;C04;C05;C06"),
    ("models/src/make_paper_figures.py","figure generation","C02;C05;C07"),
    ("experiments/results/EXP202-final-solutions.json","canonical final results","C01;C02;C03;C04;C05;C06"),
    ("experiments/results/EXP201-validation-summary.json","validation summary","C01;C02;C03;C04;C05;C06;C07"),
    ("experiments/results/EXP203-q5-joint-refinement.json","Q5 coupled refinement evidence","C05;C06"),
    ("experiments/results/EXP204-q4-multistart-refinement.json","Q4 multistart refinement evidence","C04"),
    ("experiments/results/EXP205-q5-collective-audit.json","Q5 semantic and spatial-collaboration audit","C05;C06"),
    ("experiments/validation-resolution.csv","resolution convergence","C07"),
    ("experiments/validation-criteria.csv","criterion sensitivity","C01;C02;C03;C04;C05"),
    ("experiments/validation-parameters.csv","parameter sensitivity","C01;C05"),
    ("experiments/validation-cross-method.csv","independent fixed-grid check","C07"),
    ("experiments/validation-q2-multistart.csv","solver variation","C02"),
    ("experiments/validation-constraints.csv","constraint audit","C02;C03;C04;C05;C06"),
    ("experiments/experiment-registry.csv","experiment registry","C01;C02;C03;C04;C05;C06;C07"),
    ("experiments/validation-report.md","validation report","C01;C02;C03;C04;C05;C06;C07"),
    ("paper/claim-evidence-matrix.csv","claim evidence matrix","C01;C02;C03;C04;C05;C06;C07"),
    ("sources/source-registry.csv","source registry","C01;C02;C03;C04;C05"),
    ("sources/literature-search-matrix.csv","literature search matrix","C01;C02;C03;C04;C05"),
    ("sources/search-log.md","search log","C01;C02;C03;C04;C05"),
    ("analysis/literature-review.md","literature synthesis","C01;C02;C03;C04;C05"),
    ("analysis/structural-diagnostics.md","whole-domain diagnostics","C01;C02;C03;C04;C05;C07"),
    ("state/decision-log.md","human decision log","C05;C06"),
    ("supporting/results/result1.xlsx","official result workbook Q3","C03"),
    ("supporting/results/result2.xlsx","official result workbook Q4","C04"),
    ("supporting/results/result3.xlsx","official result workbook Q5","C05;C06"),
    ("supporting/update_result_workbooks.py","official workbook builder","C03;C04;C05;C06"),
    ("supporting/AI工具使用详情.pdf","AI usage disclosure",""),
    ("supporting/README.md","reproduction guide","C01;C02;C03;C04;C05;C06;C07"),
    ("supporting/requirements.txt","Python dependencies",""),
]

rows=[]
for rel,role,claims in FILES:
    path=PROJECT/rel
    if not path.is_file(): raise FileNotFoundError(rel)
    rows.append({"path":rel,"role":role,"related_claims":claims,"generated_by":"registered workflow",
                 "required":"yes","include":"yes","sha256":hashlib.sha256(path.read_bytes()).hexdigest().upper(),"notes":"anonymous support material"})
with (PROJECT/"supporting/supporting-materials-manifest.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"manifest rows: {len(rows)}")
