# 支撑材料 · 完整可运行源程序说明

本目录为论文全部数值结果对应的**完整、可直接运行**的源程序与输入数据。所有路径均基于
脚本自身位置（`__file__`）自动定位，**不依赖任何本机绝对路径**，把整个 `code/` 文件夹拷贝到
任意电脑、任意目录下均可运行；运行结果统一写入本目录下的 `results/`。

> 匿名说明：源代码与数据中不含任何参赛者或单位身份信息，也不含任何指向本机用户目录的
> 绝对路径（即盘符下的 Users 用户目录形式）。可用 `python tools/build_manifest.py --check-leak` 复核。

---

## 一、目录结构与论文对应关系

| 目录 | 文件 | 作用 | 对应论文章节 / 图表 |
|---|---|---|---|
| `data/` | `附件1.xlsx`、`附件2.xlsx` | 赛题原始附件（烘房温湿度、初始与边界条件、半径/物性） | 题目附件一、二 |
| `data/processed/` | `raw-inputs.json`、`environment.csv`、`radius.csv`、`data-summary.json` | 由附件清洗得到的求解器输入（环境曲线、半径网格） | §10 敏感性分析输入 |
| `01_problem1/` | `program1_q1_constant_coeff.py` | **问题一主程序**：节点型有限体积 + 变阶 BDF，固定物性，0–1800 s | §6；表1–表4、图4–5 |
| | `Q1_Radau_validation.py` | 问题一 Radau IIA 五阶交叉验证（import 主程序） | 表2“Radau”列、算法对照 |
| | `Q1_grid_convergence.py` | 问题一 1001/2001/4001/8001 网格收敛性 | §6 网格无关性 |
| `02_problem23/` | `program2_q2_q3_1600_robin_high_accuracy.py` | **问题二、三主程序**：中心型有限体积 + 五阶 Radau、变物性、纯 Robin；一次运行连续给出 Q2(到3 h) 与 Q3(事件到中心 C≤0.15) | §7–8；表5–表8、图7；Q3 烘干 57.1768 h |
| | `Q23_BDF_validation.py` | 问题二、三 BDF 交叉验证 | 表5、表9 |
| `03_problem4/` | `Q4.py` | **问题四主程序（均匀收缩）**：随体坐标移动边界 + 后向 Euler/BDF2 + Picard + Thomas 三对角，numba 加速 | §9；表10；烘干 50.826352 h、终半径 1.20 cm |
| | `Q4_Radau_validation.py` | 问题四线法 Radau 交叉验证 | 表11 |
| | `program4_moisture_strain.py` | **§11.2 非均匀收缩**：局部失水驱动径向应变（纯 SciPy，无需 numba） | 图13–14；最小局部伸长率 0.42954、平台期 6.221151 h |
| | `最新版.jl` | 问题四 Julia 原始实现（均匀收缩），供逐行对照 | §9 原型 |
| `04_cross_validation/` | `compare_six_algorithms.py` | 汇总六套算法/网格结果，生成交叉验证对照表 | 支撑材料“相对差异≈10⁻⁸%”结论；需在主程序与验证程序跑完后运行 |
| `05_sensitivity/` | `drying_solver.py` | 通用守恒型径向求解器**依赖库**（载入输入、物性、有限体积、时间积分） | 图8、图9 公共依赖 |
| | `run_robin_coefficient_sensitivity.py` | §10.1 表面传热/传质系数 h、h_m 单因素敏感性（−50%~+50%，步长10%） | 图8 |
| | `run_sens_d045.py` | §10.2 扩散指数 a=0.45 敏感性主算（12 个取值、多网格） | 图9 |
| | `make_final_d045.py` | 合并各网格结果，生成图9最终曲线/数据 | 图9 |
| | `conv_d045.py`、`conv2_d045.py`、`fast50_d045.py`、`single50_d045.py` | 大扰动档的高密网格精算脚本，保证图9每个点可追溯、可复算 | 图9 高扰动档 |
| `06_extension_boundary/` | `q23_boundary_latent_high_precision.py` | §11.1 三情景（原 Robin / 失配潜热 / Modified Oswin）表面温度对比，“冷膜灾难”诊断 | 表13、图10 |
| | `wa_core.py` | Modified Oswin 水活度边界**核心求解器**（表面加密网格、时间积分） | §11.1 |
| | `wa_sens3.py` | 水活度参数 θ1、θ2、θ3 敏感性扫描，**先运行**，产出 `results/wa_sens3/sens_*.csv` | 图12 |
| | `plot_sens3.py` | 读取上述 csv 绘制 θ1/θ2/θ3 敏感性图，**后运行** | 图12 |
| `07_flowcharts/` | `generate_algorithm_flowcharts.py` | 图1/图3/图6 算法流程图的等价 matplotlib 位图（论文正文用 LaTeX TikZ 矢量图） | 图1、3、6 |
| `tools/` | `build_manifest.py` | 生成文件清单 `MANIFEST.csv`（含 SHA-256）并做匿名/路径泄漏自检 | 对应论文附录文件列表 |
| `results/` | — | 统一输出目录。已附**问题一完整网格复现结果**（表1/2 csv、图、result1.xlsx、summary）与三张流程图作为复现样例；其余程序运行后在此生成各自子目录，可随时清空重算 | — |

---

## 二、运行环境

- Python 3.10 及以上（开发与验证使用 3.12 / 3.14）。
- 依赖：`numpy scipy pandas matplotlib openpyxl`；**仅 `03_problem4/Q4.py`、`Q4_Radau_validation.py`
  额外需要 `numba`**（问题四的非均匀收缩程序不需要 numba）。
- 安装依赖：

```bash
python -m pip install -r requirements.txt
```

- 中文字体：图中文字使用 Microsoft YaHei / SimHei（Windows 自带）；其它系统如出现中文方块，
  安装任一中文字体即可，不影响数值结果。

## 三、运行方式

所有程序均可独立运行，**无需任何命令行参数**即按论文采用的高精度默认配置计算，并把结果写入
`results/`。例如：

```bash
python 01_problem1/program1_q1_constant_coeff.py
python 02_problem23/program2_q2_q3_1600_robin_high_accuracy.py --no-animation
python 03_problem4/program4_moisture_strain.py
# 仅 Q4 主程序需要在含 numba 的环境中运行：
python 03_problem4/Q4.py --skip-convergence
```

### 一键运行

```bash
python run_all.py                # 核心：问题一~四主程序（论文精度，耗时较长）
python run_all.py --quick        # 快速贯通：粗网格，仅用于验证环境与流程（数值不代表论文精度）
python run_all.py --full         # 全部：主程序 + 交叉验证 + 敏感性 + 扩展模型（最耗时）
```

`run_all.py` 会自动检测当前解释器是否含 numba：若不含，则跳过 `Q4.py` 并给出明确提示，其余程序
照常运行；也可用 `--q4-python <解释器路径>` 指定一个含 numba 的解释器专门运行 Q4。

### 带先后顺序的两组程序

1. 水活度 θ 参数敏感性（图12）：先 `python 06_extension_boundary/wa_sens3.py fine` 生成 csv，
   再 `python 06_extension_boundary/plot_sens3.py` 成图。
2. 六算法交叉验证：先运行各主程序与验证程序（在 `results/` 生成 6 个 `*_summary.json`），
   最后 `python 04_cross_validation/compare_six_algorithms.py`。

### 常用可选参数（各程序 argparse 内有完整说明）

- 问题二/三：`--n-cells`（内部单元数，默认 1600）、`--no-animation`（关闭动画以提速）。
- 问题四 Q4：`--n-cells`、`--dt`（秒）、`--skip-convergence`（跳过收敛性批次，只出主结果）。
- 非均匀收缩：`--n`、`--dt`（秒）、`--no-visualization`。

---

## 四、复现验证结论（整理时已在本机实测）

- **问题一**：默认 4001 节点完整复现，1800 s 径向温度 33.5753 / 33.7720 / 34.3642 / 35.3621 /
  36.7856 °C，与论文表3逐位吻合；含水率场与表4一致。结果样例见 `results/`。
- **问题二/三**：管线贯通；即便粗网格，Q2 三小时终值（中心 49.8495 °C、表面 49.9664 °C、
  中心 C 1.7662、表面 C 1.0081）已与论文一致，Q3 烘干时间随网格加密收敛到 57.1768 h。
- **问题四（均匀收缩）**：numba 环境下端到端跑通，终半径 1.20 cm，烘干时间随加密收敛到
  50.826352 h。
- **非均匀收缩**：端到端跑通，干物质守恒误差达机器精度（约 2.2e-16），最小局部径向伸长率
  随加密收敛到 0.42954。
- **扩展模型**：三情景表面温度对比与 Modified Oswin 水活度求解均跑通，现象与论文 §11 一致。

> 说明：`results/` 中保留的是**问题一论文精度复现样例**；为控制支撑材料体积，未随附其它问题的
> 大体积完整场文件（如 `.npz`、动画），这些都是程序运行后自动再生成的输出，不影响源代码完整性。

## 五、文件清单与完整性校验

运行下面命令会扫描全部源代码与输入数据，生成 `MANIFEST.csv`（相对路径、字节数、SHA-256、作用、
对应论文章节），并对本机绝对路径与身份信息做泄漏自检：

```bash
python tools/build_manifest.py            # 生成 MANIFEST.csv
python tools/build_manifest.py --check-leak
```
