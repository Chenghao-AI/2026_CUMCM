# 2025 A 题支撑材料复现说明

## 环境

- Python 3.12
- 依赖见 `requirements.txt`
- 主算采用 `g=9.80665 m/s²`
- 航向角以正 x 轴为 0°、逆时针为正

## 目录

- `models/src/`：运动学、几何、优化、验证和图表代码
- `models/configs/`：隔离外部候选的固定 commit 与参数
- `experiments/results/EXP202-final-solutions.json`：论文和工作簿的唯一最终数值源
- `experiments/validation-*.csv`：分辨率、判据、参数、多起点、独立积分和约束结果
- `results/result1.xlsx`、`result2.xlsx`、`result3.xlsx`：按官方模板填写的附件
- `AI工具使用详情.pdf`：人工智能工具使用披露
- `supporting-materials-manifest.csv`：包内文件角色与 SHA-256

## 复现顺序

在项目根目录安装依赖后，将 `models/src` 加入 `PYTHONPATH`，依次运行：

```text
python models/src/run_models.py --project . --stage all --seed 20250904
python models/src/refine_candidates.py --project . --stage all --seed 20250941
python models/src/probe_q5_extra_bombs.py --project . --seed 20251061
python models/src/augment_q5_solution.py --project . --seed 20251101
python models/src/refine_q5_joint.py --project .
python models/src/finalize_solutions.py --project .
python models/src/validate_models.py --project .
python models/src/make_paper_figures.py --project .
python supporting/update_result_workbooks.py
```

完整全维优化运行时间较长。只核对论文最终数值时，可直接读取 `EXP202-final-solutions.json` 并运行几何核的 `plans_measure` 高密复算。三个工作簿由 `supporting/update_result_workbooks.py` 从 EXP202 自动填充，原始模板不被修改。

## 结果摘要

严格圆柱全覆盖口径下，Q1–Q4 分别为 1.370903、4.587979、7.610412、11.746011 s。Q5 对每个目标点先在全部有效烟团中取最小裕度，并将每团烟幕对三枚导弹全部复算；M1、M2、M3 分别为 7.609770、14.295733、7.973091 s，总量 29.878594 s，最短值 7.609770 s。以上均为已记录搜索预算下的最佳已发现解，不构成全局最优证明。

## 诚信与许可

正式数值均由本项目几何实现与终版参数重新计算。提交前参赛队必须阅读 `AI工具使用详情.pdf`，核对全部数值、引用和匿名性，并对最终内容负责。
