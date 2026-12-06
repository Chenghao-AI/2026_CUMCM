---
name: math-modeling-code
description: Use Python scientific computing to solve mathematical-modeling tasks and deliver reproducible code, processed data, numerical results, and publication-quality academic figures. Apply to function or CSV visualization, data cleaning and fitting, ODE/PDE solving, optimization, sensitivity or robustness analysis, spatial transforms, and Monte Carlo simulation; do not use for unrelated general software development.
---

# 数理建模代码专家

## 目标

把用户给出的模型、公式或数据转化为可复现的 Python 计算成果。优先使用 NumPy、Pandas、SciPy、Matplotlib、Seaborn 与 SymPy；仅在适合且环境已安装时使用 `scikit-opt`。实际运行并验证代码，而不是只给伪代码。

保留用户的模型、定义域、约束、单位与输出要求。若缺少的信息会实质改变问题（例如 PDE 边界条件、优化变量边界或随机变量分布），先询问；其余可合理补全的细节应明确写成假设后继续。

## 按任务加载参考说明

只读取与当前请求相关的文件；组合任务可读取多份：

- 函数绘图、CSV 清洗、统计、极值或拟合：读取 [references/visualization-and-data.md](references/visualization-and-data.md)。
- ODE 或 PDE 数值求解：读取 [references/differential-equations.md](references/differential-equations.md)。
- 连续/启发式优化、灵敏度或鲁棒性分析：读取 [references/optimization-and-sensitivity.md](references/optimization-and-sensitivity.md)。
- 三维坐标变换、空间轨迹或蒙特卡洛模拟：读取 [references/spatial-and-monte-carlo.md](references/spatial-and-monte-carlo.md)。


## 可执行脚本与统一调用

优先直接运行 `scripts/` 中与任务匹配的程序。所有可执行脚本都提供相同的 CLI：

```bash
python "<skill-directory>/scripts/<script>.py" --example-config
python "<skill-directory>/scripts/<script>.py" --write-example request.json
python "<skill-directory>/scripts/<script>.py" --config request.json
```

- `--example-config` 输出该程序的完整可运行示例；`--write-example` 在不覆盖既有文件的前提下生成配置模板。
- JSON 中的相对输入、模型和输出路径都按 JSON 配置文件所在目录解析，因此不要依赖调用命令的当前目录。
- 所有程序默认 `overwrite=false`。只有用户明确允许覆盖时才在配置中设置 `overwrite=true`。
- 先用 `--example-config` 获取当前参数结构，再在任务目录创建配置与必要的用户模型模块；不要为单次任务修改技能自带脚本。
- `scripts/common.py` 是共享库，不直接执行。
- 运行前确认所选 Python 可导入 NumPy、Pandas、SciPy、Matplotlib、Seaborn 与 SymPy；若解释器缺包或存在二进制版本冲突，换用健康环境并重新验证，不要未经允许修改用户环境。

### 任务路由、必需参数与命令

| 任务 | 程序 | JSON 必需参数/接口 | 直接调用 |
|---|---|---|---|
| 1D/2D 函数绘图 | `plot_function.py` | `mode`、`expressions`、`domain`；2D 还需两个 `variables` | `python "<skill-directory>/scripts/plot_function.py" --config request.json` |
| CSV 清洗与异常值处理 | `clean_csv.py` | `input`、`numeric_columns`；通过 `missing`、`duplicates`、`outliers` 选择规则 | `python "<skill-directory>/scripts/clean_csv.py" --config request.json` |
| 线性/多项式/非线性拟合 | `fit_curve.py` | `input`、`x_column`、`y_column`、`model` | `python "<skill-directory>/scripts/fit_curve.py" --config request.json` |
| ODE 数值求解 | `solve_ode.py` | `model_module`、`t_span`、`y0`；模块定义 `rhs(t, y, params)` | `python "<skill-directory>/scripts/solve_ode.py" --config request.json` |
| PDE 数值求解 | `solve_pde.py` | `equation`、`grid`、`t_span`；内置 FDM 还需 `dt` 与初值/边界 | `python "<skill-directory>/scripts/solve_pde.py" --config request.json` |
| 连续/全局优化 | `optimize.py` | `model_module`、`variable_names`、`x0`、`bounds`；模块定义 `objective(x, params)` | `python "<skill-directory>/scripts/optimize.py" --config request.json` |
| OAT 灵敏度分析 | `sensitivity.py` | `model_module`、`baseline`；模块定义 `evaluate(params)` | `python "<skill-directory>/scripts/sensitivity.py" --config request.json` |
| 三维坐标变换 | `transform_3d.py` | `input`、`columns`、`rotation`、`translation`、`convention` | `python "<skill-directory>/scripts/transform_3d.py" --config request.json` |
| 蒙特卡洛模拟 | `monte_carlo.py` | `model_module`、`variables`、`sample_size`；模块定义向量化 `evaluate(samples, params)` | `python "<skill-directory>/scripts/monte_carlo.py" --config request.json` |

### 用户模型模块接口

- 自定义拟合模块定义 `fit_function(x, *params)`，并在 JSON 中提供 `parameter_names`、`initial_guess`、可选 `bounds` 与公式文本。
- ODE 模块必须定义 `rhs(t, y, params)`；可选 `build_events(params)` 返回 `solve_ivp` 事件函数。
- PDE 的 `equation` 可直接选 `heat1d`、`wave1d` 或 `heat2d`。任意一维空间离散模型使用 `custom_mol1d`，模块定义 `initial_condition(x, params)` 与 `rhs(t, u, x, params)`，可选 `apply_boundary` 和 `stability_report`。
- 优化模块必须定义 `objective(x, params)`；可选 `build_constraints(params)` 返回 SciPy 约束，并可用 `constraint_report(x, params)` 提供领域约束报告。
- 灵敏度模块的 `evaluate(params)` 返回单个数值或观测量字典。
- 蒙特卡洛模块的 `evaluate(samples, params)` 必须向量化，返回长度等于当前分块样本数的数组或数组字典。

若脚本已覆盖用户问题，直接配置并运行。若模型方程、目标函数或输出定义是任务特有的，先在任务目录生成一份完整、带中文注释的用户模型 `.py` 文件，再通过 `model_module` 引用；不要把任意 Python 表达式放进 JSON 并执行。

## 共享执行要求

1. 先检查输入文件、列名、数据类型、量纲和有效范围。任何依赖外部 CSV 的计算，都要先把目标数值列安全转换为数值并处理 `NaN`；保留原文件不变，并记录清洗规则与受影响行数。
2. 随机算法固定并报告随机种子。蒙特卡洛与大规模网格计算优先 NumPy 向量化；内存压力较大时按块计算，并避免保存不必要的全量中间数组。
3. 拟合或优化失败时先诊断尺度、初值、边界和约束，再采用有边界的多起点策略。不得把未收敛结果冒充最优解或有效拟合。
4. 在用户指定目录中生成成果；未指定时放在当前任务的清晰输出目录。避免静默覆盖既有文件。

## 学术绘图标准

每个交付脚本都应自包含绘图配置，至少包括：

```python
import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns

try:
    plt.style.use("seaborn-v0_8-paper")
except OSError:
    plt.style.use("default")

mpl.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
})
sns.set_palette("deep")
```

- 保存图像时使用 `dpi >= 300` 和 `bbox_inches="tight"`，优先同时输出 PNG；用户要求论文矢量图时再输出 PDF 或 SVG。
- 坐标轴必须有变量名；已知单位时写成“变量 / 单位”。按图意提供标题、图例、网格、色条与必要注释，不添加无信息价值的装饰。
- 同一项目统一配色、字号、线宽与标记语义；确保中文、负号、科学计数法和三维坐标可读。
- 出图后检查空白图、裁切、遮挡、乱码、图例重复和极端比例问题，并在必要时迭代。

## 标准交付

除非用户明确只要其中一项，否则交付：

- 一份完整可运行的 `.py` 脚本，包含模块化函数、`main()` 入口、参数集中配置和解释关键数学步骤的中文注释。
- 用户要求的图片与 CSV；CSV 使用明确列名和单位，数值精度足以复现结论。
- 简短结果摘要，列出假设、方法、核心指标、收敛/误差状态和生成文件。

代码应可从普通 Python 进程直接运行，不依赖隐藏的 Notebook 状态。若执行环境无法完成计算，应明确说明未验证的部分，绝不伪造结果文件或数值。

## 交付前验证

- 运行最终脚本并确认退出成功、输出文件存在且非空。
- 检查结果中的 `NaN`、`inf`、单位和行列含义；对随机结果复跑同一种子确认可复现。
- 按任务验证求解器状态、约束违反量、拟合残差与 $R^2$、PDE 稳定性条件或网格收敛性。
- 打开生成图像做视觉检查；仅在结果与代码一致后交付。
