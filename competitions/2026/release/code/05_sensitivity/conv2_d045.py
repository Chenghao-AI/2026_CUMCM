# -*- coding: utf-8 -*-
"""补充：+13.64%/+22.73% 两档的 N=6401/12801 收敛确认。"""
from __future__ import annotations
import os, sys
from pathlib import Path
from multiprocessing import Pool
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_sens_d045 import solve_one, A_BASE  # noqa

CASES_PCT = [3/22, 5/22]          # +13.64%, +22.73%
GRIDS = [6401, 12801]


def _w(task):
    p, N = task
    r = solve_one(A_BASE*(1+p), N, 1e-10)
    return p, N, r["t_h"], r["wall"], r["nfev"]


if __name__ == "__main__":
    tasks = [(p, N) for p in CASES_PCT for N in GRIDS]
    with Pool(processes=4) as pool:
        for p, N, t, wall, nfev in pool.imap_unordered(_w, tasks):
            print(f"pct={p*100:+.3f}% N={N}: t={t:.6f} h ({wall:.1f}s nfev={nfev})", flush=True)
