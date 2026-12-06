# -*- coding: utf-8 -*-
"""大正扰动档空间网格收敛诊断：a 增大 -> 低C区D极小 -> 需更细网格。"""
from __future__ import annotations
import os, sys, json
from pathlib import Path
from multiprocessing import Pool
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_sens_d045 import solve_one, A_BASE  # noqa

# linspace(-0.5,0.5,12) 的三个最大正扰动档
CASES_PCT = [7/22, 9/22, 0.5]                 # +31.82%, +40.91%, +50%
GRIDS = [3201, 6401, 12801]
RTOL = 1e-10


def _w(task):
    p, N = task
    a = A_BASE * (1 + p)
    r = solve_one(a, N, RTOL)
    return p, N, r["t_h"], r["wall"], r["nfev"]


if __name__ == "__main__":
    tasks = [(p, N) for p in CASES_PCT for N in GRIDS]
    res = {}
    with Pool(processes=min(9, os.cpu_count() or 4)) as pool:
        for p, N, t, wall, nfev in pool.imap_unordered(_w, tasks):
            res[(round(p, 9), N)] = t
            print(f"pct={p*100:+.3f}% N={N}: t={t:.6f} h  ({wall:.1f}s, nfev={nfev})", flush=True)
    print("\n=== 收敛序列与阶 ===")
    for p in CASES_PCT:
        seq = [res.get((round(p, 9), N)) for N in GRIDS]
        line = f"pct={p*100:+.2f}%: " + "  ".join(
            f"N{N}={t:.4f}" if t else f"N{N}=NA" for t, N in zip(seq, GRIDS))
        if all(seq) and abs(seq[1]-seq[2]) > 1e-9 and abs(seq[0]-seq[1]) > 1e-12:
            import numpy as np
            order = np.log(abs(seq[0]-seq[1])/abs(seq[1]-seq[2]))/np.log(2)
            line += f"   order={order:.2f}"
        print(line)
    Path(__file__).resolve().parent  # noop
