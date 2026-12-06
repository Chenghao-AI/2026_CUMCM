# -*- coding: utf-8 -*-
"""一键按论文顺序运行全部核心程序。

用法:
    python run_all.py            # 核心四问主程序（论文精度，耗时较长）
    python run_all.py --quick    # 粗网格快速贯通，仅验证环境与流程（数值不代表论文精度）
    python run_all.py --full     # 主程序 + 交叉验证 + 敏感性 + 扩展模型（最耗时）
    python run_all.py --q4-python "路径/python.exe"   # 用含 numba 的解释器专门运行 Q4

所有结果写入本目录下 results/。脚本只使用标准库，且不包含任何本机绝对路径。
"""
from __future__ import annotations
import argparse, importlib.util, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def has_numba(exe: str) -> bool:
    try:
        r = subprocess.run([exe, "-c", "import numba"], capture_output=True)
        return r.returncode == 0
    except Exception:
        return False


def step(group, rel, args_default, args_quick, need_numba=False):
    """声明一个运行步骤。args_* 为传给脚本的命令行参数列表。"""
    return dict(group=group, rel=rel, default=args_default,
                quick=args_quick, need_numba=need_numba)


def build_plan(mode: str):
    full = mode == "full"
    # group: core=核心主程序; val=交叉验证; sens=敏感性; ext=扩展模型
    plan = [
        step("core", "01_problem1/program1_q1_constant_coeff.py",
             [], ["--nodes", "201"]),
        step("val", "01_problem1/Q1_Radau_validation.py", [], []),
        step("val", "01_problem1/Q1_grid_convergence.py", [], []),

        step("core", "02_problem23/program2_q2_q3_1600_robin_high_accuracy.py",
             ["--no-animation"], ["--n-cells", "81", "--no-animation"]),
        step("val", "02_problem23/Q23_BDF_validation.py", [], []),

        step("core", "03_problem4/program4_moisture_strain.py",
             ["--no-visualization"], ["--n", "100", "--dt", "60", "--no-visualization"]),
        step("core", "03_problem4/Q4.py",
             ["--skip-convergence"],
             ["--n-cells", "100", "--dt", "10", "--tmax-h", "72", "--skip-convergence"],
             need_numba=True),
        step("val", "03_problem4/Q4_Radau_validation.py", [], [], need_numba=True),

        step("sens", "05_sensitivity/run_robin_coefficient_sensitivity.py", [], []),
        step("sens", "05_sensitivity/run_sens_d045.py", [], []),

        step("ext", "06_extension_boundary/q23_boundary_latent_high_precision.py",
             [], ["--n-cells", "64", "--check-cells", "32"]),
        step("ext", "06_extension_boundary/wa_sens3.py", ["fine"], ["coarse"]),
        step("ext", "06_extension_boundary/plot_sens3.py", [], []),

        # 交叉验证汇总必须最后运行（依赖前面生成的 6 个 *_summary.json）
        step("val", "04_cross_validation/compare_six_algorithms.py", [], []),
    ]
    selected = []
    for s in plan:
        if s["group"] == "core" or full:
            selected.append(s)
    return selected


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="粗网格快速贯通")
    ap.add_argument("--full", action="store_true", help="运行全部程序（含验证/敏感性/扩展）")
    ap.add_argument("--q4-python", default=None, help="含 numba 的 Python 解释器，专用于 Q4")
    args = ap.parse_args()
    mode = "full" if args.full else ("quick" if args.quick else "core")

    main_exe = sys.executable
    q4_exe = args.q4_python or main_exe
    q4_numba = has_numba(q4_exe)

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    plan = build_plan(mode)
    print(f"=== run_all 模式: {mode}; 共 {len(plan)} 个步骤; 输出目录 results/ ===")
    done, skipped, failed = [], [], []
    for i, s in enumerate(plan, 1):
        script = HERE / s["rel"]
        exe = q4_exe if s["need_numba"] else main_exe
        if s["need_numba"] and not q4_numba:
            print(f"\n[{i}/{len(plan)}] 跳过 {s['rel']}（当前解释器无 numba；"
                  f"可安装 numba 或用 --q4-python 指定，详见 README）")
            skipped.append(s["rel"])
            continue
        params = s["quick"] if mode == "quick" else s["default"]
        cmd = [exe, str(script), *params]
        print(f"\n[{i}/{len(plan)}] 运行 {s['rel']}  参数: {' '.join(params) or '(默认)'}")
        r = subprocess.run(cmd, cwd=str(HERE), env=env)
        if r.returncode == 0:
            done.append(s["rel"])
        else:
            failed.append((s["rel"], r.returncode))
            print(f"!! {s['rel']} 退出码 {r.returncode}，继续后续步骤")

    print("\n================ 汇总 ================")
    print(f"成功 {len(done)}；跳过 {len(skipped)}；失败 {len(failed)}")
    for x in skipped:
        print("  跳过(无numba):", x)
    for x, c in failed:
        print(f"  失败(退出码{c}):", x)
    print("结果目录:", HERE / "results")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
