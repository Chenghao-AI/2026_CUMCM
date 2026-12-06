# -*- coding: utf-8 -*-
"""+50% (a=0.675) 用主方案容差 rtol=2e-8 重跑，避免过严容差导致步长爆炸；多网格/多容差对照。"""
from __future__ import annotations
import os, sys, time
from pathlib import Path
from multiprocessing import Pool
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_sens_d045 import solve_one, A_BASE  # noqa

A50 = A_BASE * 1.5     # 0.675
# (N, rtol) 三种：主容差两网格 + 折中容差细网格
JOBS = [(6401, 2e-8), (12801, 2e-8), (12801, 1e-9)]


def _w(job):
    N, rt = job
    t0 = time.perf_counter()
    r = solve_one(A50, N, rt)
    return N, rt, r["t_h"], r["nfev"], time.perf_counter() - t0


if __name__ == "__main__":
    with Pool(3) as pool:
        for N, rt, t, nfev, wall in pool.imap_unordered(_w, JOBS):
            print(f"+50% N={N} rtol={rt:.0e}: t={t:.6f} h  nfev={nfev}  {wall:.1f}s", flush=True)
