# 2025 B 题训练经验的插件集成审计

## 审计目标

验证用户在 2025 B 题全过程中指出的问题是否已经进入新赛题的默认端到端路径，而不是只留在旧聊天、单题代码或赛题报告中。判定标准是：新聊天只提供一份全新赛题及附件并显式选择插件后，相应规则能被总编排器触发，有初始化资产承载，有确定性审计或独立评审复核，且活动技能中不硬编码 SiC、Airy、Drude、B060、B157 或本题答案。

## 集成覆盖表

| 训练中暴露的问题 | 通用化后的判断 | 默认触发位置 | 持久化证据 | 自动/独立校验 | 结论 |
|---|---|---|---|---|---|
| 首次只做收件和路线候选，文献检索不够深 | 主路线前强制五类中英文检索、Google Scholar、独立索引、引文链和饱和判断 | orchestrator 第 5、7 步；literature-research | `literature-search-matrix.csv`、search log、source registry、literature review | `audit_literature.py --release`；independent-review | 已集成 |
| 同题/近同题结果可能高度可复用，也可能互相冲突 | 隔离标杆数值，按数据、模型、参数、目标、求解器和验证六层分解 | orchestrator 第 8 步；benchmark discrepancy protocol | benchmark ledger、benchmark comparison | model-evidence audit | 已集成 |
| 模型终值接近但整条曲线趋势错误 | 全域趋势、收敛、尾部、平台、转折和组间次序为硬门 | data/model/validation/writing/review | data audit、structural diagnostics、全域图 | model-evidence audit；independent-review | 已集成 |
| 稳健损失可能压掉真正结构 | 记录被降权区域，使用未截断或分区平衡损失压力测试 | data-analysis、model-development | structural diagnostics、实验登记 | mechanism/loss audit | 已集成 |
| 多机制混在一起导致错误归因 | 按因果顺序逐项加入机制并做嵌套消融 | model-development | model cards、ablation outputs | validation-and-sensitivity | 已集成 |
| 优化器收敛被误当成模型正确 | 分开检查轨迹、边界、停止、可行性、多起点和模型有效性 | model-development、validation | solver evidence path、experiment registry | audit_model_evidence | 已集成 |
| 第二算法并不真正独立 | 登记误差源和共享依赖，不允许只换算法名 | orchestrator、validation | solution architecture、claim matrix | independent-review | 已集成 |
| 置信、敏感性、情景、求解器波动混称 | 区间类型分型并追溯到最终结论 | validation、paper-writing | experiment registry、claim matrix | model-evidence/report review | 已集成 |
| 论文只有 6/12 页、公式和算法讲解过度压缩 | 30 页上限下要求 28--30 页实质正文与参考文献，低于 28 页查缺失证据 | orchestrator、paper-writing | page budget、LaTeX sections | report audit；independent-review | 已集成 |
| 首页结论不够完整或用范围代替答案 | 按题序给出模型、算法、确定点答案和决定性验证 | paper-writing | LaTeX first page、claim matrix | PDF 全页视觉检查 | 已集成 |
| 缺少公式来源、流程图和分析图 | 公式来源/中间推导、求解流程图、全域/拟合/收敛/敏感性/消融图分别承担判断 | paper-writing | `.tex`、figure registry、support manifest | compile/render/report review | 已集成 |
| DOCX/直接 PDF 难以稳定复现 | `.tex` 为权威源，XeLaTeX/ctex 编译后逐页检查 | orchestrator、paper-writing | `paper/main.tex`、compile log、rendered pages | submission audit | 已集成 |
| 论文、附录和支撑包不同步 | 作为一个发布产品，数值和文件哈希统一 | orchestrator、paper-writing | support manifest、ZIP、experiment registry | audit_submission/build_support_package | 已集成 |
| 新聊天无法仅凭一条提示启动 | 收件箱递归扫描、身份识别、项目初始化和阶段恢复由总编排器承担 | orchestrator、init_problem | input manifest、project-state | validate_project、隔离冒烟测试 | 已集成 |

## 普适性检查

- 活动技能、脚本和资产中未出现 SiC、碳化硅、Airy、Drude、B060、B157 或 2025 B 题的专题规则；这些词只允许出现在设计复盘文档和示例项目中。
- 页数目标只在官方正文上限为 30 页且属于典型多问题论文时启用，不适用于所有竞赛。
- Google Scholar 用于发现而非最终核验；访问受阻时记录结果并转向 DOI、出版商、开放索引或合法仓储。
- 不以固定引用数量衡量检索质量，而以需求覆盖、来源多样性、引文链、饱和依据和建模影响判定。
- 无精确同题时仍继续近邻实验、机理、算法、参数/标准和失败验证检索，不能因“没有同题”直接结束。

## 行为验证

1. `init_problem.py` 必须为全新项目生成 `sources/literature-search-matrix.csv` 与 `paper/main.tex`。
2. 未填写的五类文献矩阵执行 `audit_literature.py --release` 必须失败；即使人为把 literature 阶段标为 completed，`validate_project.py` 也必须拒绝模板空壳。
3. 已完成的 2025 B 项目执行同一审计必须通过，并显示 5 类需求、11 个来源、7 条查询记录及无错误。
4. 插件及八个技能必须通过官方结构验证。
5. 安装缓存与源码的 manifest、总编排、文献技能、审计脚本和资产哈希必须一致。
6. 新聊天测试必须在主路线选择前完成文献阶段；旧聊天不能作为插件刷新是否成功的证据。

## 审计结论

在上述行为测试全部通过后，2025 B 题经验可判定为“进入默认编排、具有持久化载体、存在失败拦截、保持题目无关性”，而不是只写入聊天经验。任何后续新题若再次出现检索后置、全域形态失配未回退、论文证据压缩或支撑包不同步，应视为新的行为回归并更新本审计。
