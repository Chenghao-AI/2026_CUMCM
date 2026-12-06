# 支撑材料说明

本支撑包用于复现 2025 年 B 题论文中的数据处理、主模型和验证结果。所有路径均相对项目根目录；原始竞赛附件未重复打包，运行前应保持题目附件位于 `input/` 的原登记位置。

## 环境

- Python 3.12
- 依赖见 `supporting/requirements.txt`
- 固定配置：`models/configs/r3-default.json`
- 实验登记：`experiments/experiment-registry.csv`

## 推荐运行顺序

在项目根目录执行 `powershell -ExecutionPolicy Bypass -File supporting/reproduce.ps1`。脚本依次生成规范化长表、主模型结果和 EXP002–EXP008 验证产物。EXP008 含三起点全局搜索和五段重新拟合，运行时间较长；随机种子和参数边界均由登记命令固定。

## 预期关键结果

- SiC M1：7.433989 μm；SiC M2：7.434989 μm。
- Si 双 Drude-Airy：3.409393 μm；全谱 RMSE 0.01285。
- SiC eps_inf ±2% 敏感性范围：7.359–7.509 μm。
- 所有结论的适用边界见 `paper/claim-evidence-matrix.csv`。

## 论文源文件

权威可编辑稿为 `paper/2025年B题-碳化硅外延层厚度的确定.tex`，其 `paper/sections/*.tex` 分节文件、`paper/figures-academic/*.png` 图件和 `paper/scripts/build_academic_figures.py` 作图程序均属于可编译源稿。支撑材料清单逐项登记这些依赖。在安装 MiKTeX、XeLaTeX 和 `ctex` 的 Windows 环境中，可由项目根目录运行工作台的 `compile_latex_report.py` 编译；最终 PDF 必须在编译后逐页渲染检查。迁移前 DOCX 不属于当前发布版本。
