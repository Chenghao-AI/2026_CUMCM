# -*- coding: utf-8 -*-
"""
用 mmw-compute (Python3.12 + numba) 环境运行：
重算问题四移动边界模型，导出绘图所需的细腻时空场（viz_r=201 径向点），
供 redraw_six_figs_cn.py 重绘两张 time-radius 热力图。
不修改 Q4.py 的任何数学，只调用其 run_case。

用法（PowerShell）：
  & "C:\\Users\\24307\\miniconda3\\envs\\mmw-compute\\python.exe" compute_q4_fields.py [n_cells] [dt]
默认 n_cells=1600, dt=0.5s，与队友成品图一致。
"""
import sys
import time
from pathlib import Path

import numpy as np

CODE = Path(r"C:\Users\24307\Desktop\2026_math_model\competitions\2026\代码")
sys.path.insert(0, str(CODE))
import Q4  # noqa: E402

ENV = Path(r"C:\Users\24307\Desktop\2026_math_model\题目\附件\附件1.xlsx")
RAD = Path(r"C:\Users\24307\Desktop\2026_math_model\题目\附件\附件2.xlsx")
HERE = Path(__file__).resolve().parent
OUT = HERE / "q4_viz_fields.npz"

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1600
DT = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
TMAX = 72.0

print(f"[Q4] n_cells={N}, dt={DT}s, tmax={TMAX}h ...", flush=True)
t0 = time.perf_counter()
sol = Q4.run_case(ENV, RAD, n=N, dt=DT, tmax_h=TMAX)
wall = time.perf_counter() - t0

print(f"[Q4] dry_time = {sol['dry_time']/3600:.4f} h", flush=True)
print(f"[Q4] end_r    = {sol['end_r']*100:.4f} cm", flush=True)
print(f"[Q4] frames={sol['out_t'].size}, viz_r points={sol['viz_r'].size}", flush=True)
print(f"[Q4] nonconverged_steps={sol['nonconverged_steps']}, "
      f"max_picard_iter={sol['max_picard_iterations']}", flush=True)
print(f"[Q4] wall time = {wall:.1f} s", flush=True)

np.savez_compressed(
    OUT,
    out_t=sol["out_t"],
    out_r=sol["out_r"],
    viz_r=sol["viz_r"],
    viz_y=sol["viz_y"],
    viz_t=sol["viz_t"],
    dry_time=np.asarray(sol["dry_time"]),
)
print(f"[Q4] saved -> {OUT}", flush=True)
