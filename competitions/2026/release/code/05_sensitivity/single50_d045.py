# -*- coding: utf-8 -*-
"""+50% (a=0.675) 顺序单进程精算，避免并行内存冲突；结果逐个落盘。"""
from __future__ import annotations
import os, sys, json, time
from pathlib import Path
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_sens_d045 import solve_one, A_BASE, OUTDIR  # noqa

A50 = A_BASE * 1.5
OUT = OUTDIR / "single50_results.jsonl"


def run(N, rt):
    t0 = time.perf_counter()
    r = solve_one(A50, N, rt)
    rec = {"N": N, "rtol": rt, "t_h": r["t_h"], "nfev": r["nfev"],
           "wall_s": time.perf_counter() - t0}
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"+50% N={N} rtol={rt:.0e}: t={r['t_h']:.6f} h nfev={r['nfev']} {rec['wall_s']:.1f}s", flush=True)
    return rec


if __name__ == "__main__":
    OUT.write_text("", encoding="utf-8")
    run(9601, 2e-8)     # 中间网格，先出，用于判断收敛
    run(12801, 2e-8)    # 最细网格，最终值
