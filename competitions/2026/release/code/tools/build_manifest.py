# -*- coding: utf-8 -*-
"""生成支撑材料文件清单 MANIFEST.csv（相对路径、字节数、SHA-256、作用、对应论文章节），
并可做匿名/本机路径泄漏自检。

用法:
    python tools/build_manifest.py                # 生成 MANIFEST.csv
    python tools/build_manifest.py --check-leak   # 额外扫描本机绝对路径与身份信息
"""
from __future__ import annotations
import argparse, csv, hashlib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "MANIFEST.csv"

# 相对路径(正斜杠) -> (作用, 对应论文章节/图表)
META = {
    "data/附件1.xlsx": ("赛题附件1：烘房温湿度、初始与边界条件", "题目附件一"),
    "data/附件2.xlsx": ("赛题附件2：半径与物性参数", "题目附件二"),
    "data/processed/raw-inputs.json": ("附件清洗后的求解器输入(环境/半径/物性)", "§10 敏感性输入"),
    "data/processed/environment.csv": ("预处理后的烘房环境曲线", "§10–11"),
    "data/processed/radius.csv": ("预处理后的半径网格", "§10–11"),
    "data/processed/data-summary.json": ("预处理数据说明", "§10–11"),
    "01_problem1/program1_q1_constant_coeff.py": ("问题一主程序：节点型有限体积+变阶BDF，固定物性", "§6；表1–4、图4–5"),
    "01_problem1/Q1_Radau_validation.py": ("问题一 Radau IIA 五阶交叉验证", "表2、算法对照"),
    "01_problem1/Q1_grid_convergence.py": ("问题一 1001/2001/4001/8001 网格收敛性", "§6 网格无关性"),
    "02_problem23/program2_q2_q3_1600_robin_high_accuracy.py": ("问题二/三主程序：中心型有限体积+五阶Radau、变物性、纯Robin", "§7–8；表5–8、图7；57.1768h"),
    "02_problem23/Q23_BDF_validation.py": ("问题二/三 BDF 交叉验证", "表5、表9"),
    "03_problem4/Q4.py": ("问题四主程序(均匀收缩)：随体坐标移动边界+BE/BDF2+Picard+Thomas，需numba", "§9；表10；50.826352h、R终1.20cm"),
    "03_problem4/Q4_Radau_validation.py": ("问题四线法 Radau 交叉验证，需numba", "表11"),
    "03_problem4/program4_moisture_strain.py": ("§11.2 非均匀收缩：局部失水驱动径向应变(纯SciPy)", "图13–14；伸长率0.42954、平台期6.221151h"),
    "03_problem4/最新版.jl": ("问题四 Julia 原始实现(均匀收缩)，供对照", "§9 原型"),
    "04_cross_validation/compare_six_algorithms.py": ("汇总六套算法/网格结果生成交叉验证对照表(最后运行)", "支撑材料算法对照"),
    "05_sensitivity/drying_solver.py": ("通用守恒型径向求解器依赖库", "图8、图9公共依赖"),
    "05_sensitivity/run_robin_coefficient_sensitivity.py": ("§10.1 表面h、hm单因素敏感性(-50%~+50%)", "图8"),
    "05_sensitivity/run_sens_d045.py": ("§10.2 扩散指数a=0.45敏感性主算(12点、多网格)", "图9"),
    "05_sensitivity/make_final_d045.py": ("合并各网格结果生成图9最终数据与图", "图9"),
    "05_sensitivity/conv_d045.py": ("图9大扰动档高密网格精算", "图9可复算性"),
    "05_sensitivity/conv2_d045.py": ("图9大扰动档高密网格精算", "图9可复算性"),
    "05_sensitivity/fast50_d045.py": ("图9 +50%档高密网格精算", "图9可复算性"),
    "05_sensitivity/single50_d045.py": ("图9单点高密网格精算", "图9可复算性"),
    "06_extension_boundary/q23_boundary_latent_high_precision.py": ("§11.1 三情景表面温度/冷膜灾难对比", "表13、图10"),
    "06_extension_boundary/wa_core.py": ("Modified Oswin 水活度边界核心求解器", "§11.1"),
    "06_extension_boundary/wa_sens3.py": ("水活度θ1/θ2/θ3敏感性扫描(先运行,产出csv)", "图12"),
    "06_extension_boundary/plot_sens3.py": ("读取csv绘制θ1/θ2/θ3敏感性图(后运行)", "图12"),
    "07_flowcharts/generate_algorithm_flowcharts.py": ("图1/3/6算法流程图等价位图(正文为TikZ)", "图1、3、6"),
    "README.md": ("运行说明、目录与论文章节对应、复现结论", "支撑材料说明"),
    "requirements.txt": ("Python依赖清单", "运行环境"),
    "run_all.py": ("一键按序运行脚本", "运行入口"),
    "tools/build_manifest.py": ("生成文件清单与匿名自检(本脚本)", "附录文件列表"),
}
DEFAULT_ROLE = ("支撑文件", "")
SKIP_DIRS = {"results", "__pycache__", ".git"}
TEXT_EXT = {".py", ".jl", ".md", ".txt", ".json", ".csv"}
LEAK_PATTERNS = [
    re.compile(r"[A-Za-z]:\\(?:Users|Documents and Settings)\\"),
    re.compile(r"24307"),
    re.compile(r"姓名|队员|赛区|学号|大学|学院"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    rows = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(ROOT).parts
        if rel_parts[0] in SKIP_DIRS or p.name == OUT.name:
            continue
        rel = p.relative_to(ROOT).as_posix()
        role, section = META.get(rel, DEFAULT_ROLE)
        rows.append([rel, p.stat().st_size, sha256(p), role, section])
    return rows


def check_leak():
    hits = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.split("/")[0] in SKIP_DIRS:
            continue
        if rel == "tools/build_manifest.py":
            continue  # 自检正则本身必然包含待匹配模式，跳过
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for pat in LEAK_PATTERNS:
                if pat.search(line):
                    hits.append((rel, i, pat.pattern, line.strip()[:100]))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-leak", action="store_true")
    args = ap.parse_args()

    rows = collect()
    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["relative_path", "size_bytes", "sha256", "role", "paper_section"])
        w.writerows(rows)
    total = sum(r[1] for r in rows)
    print(f"已生成 {OUT.relative_to(ROOT)}：{len(rows)} 个文件，合计 {total/1024:.1f} KB")
    missing = [r[0] for r in rows if r[3] == DEFAULT_ROLE[0]]
    if missing:
        print("提示：以下文件未在 META 中登记作用，请补充：")
        for m in missing:
            print("   -", m)

    if args.check_leak:
        hits = check_leak()
        if hits:
            print(f"\n[泄漏自检] 发现 {len(hits)} 处疑似本机路径/身份信息，请人工确认：")
            for rel, i, pat, line in hits:
                print(f"   {rel}:{i}  [{pat}]  {line}")
            return 1
        print("\n[泄漏自检] 未发现本机绝对路径或身份信息。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
