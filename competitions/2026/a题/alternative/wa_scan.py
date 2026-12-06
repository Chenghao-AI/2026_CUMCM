# -*- coding: utf-8 -*-
"""阶段2：(Ce_target, shape_n) 二维粗网格并行扫描。
尺度参数由 Ce 解析反解（不自由），故扫描等价于在"物理平衡含水 × 文献形状"平面上找
烘干时间落在 48-72h 且前3h轨迹合理的参数。"""
import os
for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]:
    os.environ[_v] = "1"
import sys, time, itertools
import numpy as np
import pandas as pd
from multiprocessing import Pool, cpu_count
import wa_core as W

# 每模型形状参数 n 的文献先验范围（统一到本求解器参数化下）
SHAPE_BOUNDS = {
    "oswin":         (0.30, 0.90),
    "henderson":     (0.80, 2.20),
    "mod_henderson": (0.80, 2.20),
    "mod_halsey":    (1.00, 2.20),
    "mod_chungpfost":(3.00, 18.0),
    "mod_oswin":     (0.80, 2.50),
}
CE_GRID = np.round(np.arange(0.080, 0.1401, 0.005), 4)   # 0.080..0.140
Q2_3H = 3 * 3600.0

def _eval_one(args):
    model, ce, n, N, beta, end_days, rtol, maxstep = args
    try:
        r = W.integrate(model, n, ce, N=N, beta=beta, end_days=end_days,
                        rtol=rtol, atol_T=1e-7, atol_C=1e-9,
                        max_step_s=maxstep, rec_times=[Q2_3H])
        if not r["ok"]:
            return dict(model=model, Ce=ce, n=n, ok=0)
        rec = r.get("rec", [(np.nan,)*4])[0]
        return dict(model=model, Ce=ce, n=n, ok=1,
                    t_dry_h=r["t_dry_h"], reached=int(r["reached"]),
                    s=r["theta"]["s"], Tc_3h=rec[0], Ts_3h=rec[1],
                    Cc_3h=rec[2], Cs_3h=rec[3], nfe=r["nfe"])
    except Exception as e:
        return dict(model=model, Ce=ce, n=n, ok=-1, err=str(e)[:80])

def scan_model(model, n_ce=13, n_n=13, N=101, beta=2.5, end_days=4.0,
               rtol=1e-7, maxstep=600.0, workers=None, outdir="scan"):
    lo, hi = SHAPE_BOUNDS[model]
    ces = np.linspace(CE_GRID[0], CE_GRID[-1], n_ce)
    nns = np.linspace(lo, hi, n_n)
    jobs = [(model, float(ce), float(nn), N, beta, end_days, rtol, maxstep)
            for ce, nn in itertools.product(ces, nns)]
    workers = workers or int(os.environ.get("MMW_CPU_WORKERS", min(30, cpu_count())))
    t0 = time.time()
    with Pool(workers) as p:
        rows = p.map(_eval_one, jobs, chunksize=1)
    dt = time.time() - t0
    df = pd.DataFrame(rows)
    os.makedirs(outdir, exist_ok=True)
    fp = os.path.join(outdir, f"scan_{model}.csv")
    df.to_csv(fp, index=False, encoding="utf-8-sig")
    ok = df[df.ok == 1]
    inwin = ok[(ok.t_dry_h >= 48) & (ok.t_dry_h <= 72)]
    print(f"[{model}] {len(jobs)}点 / {workers}进程 / {dt:.1f}s "
          f"({dt/len(jobs)*workers:.2f}s·点等效)  成功{len(ok)} 落48-72h {len(inwin)}")
    if len(inwin):
        print(inwin.sort_values('t_dry_h')[['Ce','n','s','t_dry_h','Cc_3h','Cs_3h','Ts_3h']].head(12).to_string(index=False))
    return df, dt

if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "mod_halsey"
    nce = int(sys.argv[2]) if len(sys.argv) > 2 else 13
    nnn = int(sys.argv[3]) if len(sys.argv) > 3 else 13
    scan_model(model, nce, nnn)
