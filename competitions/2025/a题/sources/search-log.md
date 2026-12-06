# 文献检索日志：2025 年 A 题

| 时间 | need_id | 信息需求 | 查询式（原样记录） | 入口/数据库 | 命中、排除与理由 | 引文链/相关工作 | 后续动作 |
|---|---|---|---|---|---|---|---|
| 2026-09-04 | LIT001 | 完全同题 | `"2025年高教社杯" "烟幕干扰弹的投放策略"` | Google Scholar | 1 条正式期刊结果：陈玉容等 2026；未出现独立 Q2-Q5 正式论文 | 打开出版商全文页、DOI、所有版本与参考文献 | 下载 CC BY 4.0 PDF；隔离报告数值 |
| 2026-09-04 | LIT001 | 同题英文与附件指纹 | `2025 CUMCM smoke jamming bomb delivery strategy`; `result1.xlsx result2.xlsx result3.xlsx 烟幕` | Web/Scholar 变体 | 只回到同一论文或非正式解题材料；后者不纳入正式证据 | S001 标题英文、附件字段 | 判定正式同题证据饱和 |
| 2026-09-04 | LIT001 | 元数据复核 | DOI `10.12677/orf.2026.162018` | Hans/Crossref/OpenAlex | 出版商全文、DOI、期卷页一致；Crossref 作者字段不完整，采用出版商三作者 | OpenAlex W7147036082；S001 参考文献 | 登记 fulltext_and_metadata_verified |
| 2026-09-04 | LIT002 | 烟幕遮蔽机理 | `烟幕弹 遮蔽效能 仿真`; `有效遮蔽区域`; `smoke screening efficiency simulation` | 兵工学报官网/Web | S002 以 CFD+离散相+面密度定义有效区并与试验/拉赫特曼模型比较 | S001 refs 4、9、11、17 | 题面参数不足，CFD 只用于局限与敏感性设计 |
| 2026-09-04 | LIT003 | 非光滑全局优化 | `differential evolution global optimization original paper DOI Storn Price` | Google Scholar/Web/Crossref/Springer | S003 原始论文 DOI 与作者年份核验；S004 官方实现文档 | SciPy 引用 Storn-Price 与 Lampinen 约束方法 | 采用 DE，多种子/Sobol/局部精修 |
| 2026-09-04 | LIT004 | 参数标准 | `site:nist.gov standard acceleration of gravity 9.80665 m/s2` | NIST | S005 官方表列 9.80665 m/s² | NIST SI 指南 | 采用标准值并以 9.8 复算 |
| 2026-09-04 | LIT004 | 2025 论文规范 | `2025年全国大学生数学建模竞赛论文格式规范（2025年修订稿）` | CUMCM 站内检索/Web | 官网当前只保留 2026 修订稿；S006 为标明来源 CUMCM 的 2025 全文转载 | 与 2023/2026 相邻版本交叉核对 | 采用 2025 的 20 页建议并记录来源局限 |
| 2026-09-04 | LIT004 | AI 合规 | `全国大学生数学建模竞赛人工智能工具使用规定（2025年试行）` | 中国大学生在线/CUMCM 搜索 | S007 给出完整 6 条规定 | 2026 官方参赛规则继续引用该规定 | 论文与支撑材料加入 AI 披露 |
| 2026-09-04 | LIT005 | 失败与验证 | `烟幕模型 失效 风场 浓度`; `Monte Carlo threshold sensitivity`; `differential evolution stochastic convergence` | S001/S002/S004 全文与官方摘要 | 识别 90% 主观阈值、0.1 s 离散、随机优化、理想球云与真实风场差异 | S001 灵敏度；S002 实验比较；S004 算法说明 | 预注册多口径、步长/采样/种子/参数敏感性 |
| 2026-09-04 | LIT001 | Q2-Q5 可复现同题基准 | `2025 CUMCM A smoke screen strict cylinder GitHub`; 题名与附件指纹组合 | GitHub | S009 提供 Q1-Q5 代码、结果 JSON 和 MIT 许可；非同行评审且含硬件/搜索预算依赖，不能作为正式证据 | README、源码、结果文件及仓库内对比文档 | 固定 commit，隔离数值；用本项目几何核独立复算并记录差异 |

## 尚未解决的证据缺口

- 尚无正式同题 Q2–Q5 全文可作为独立数值基准；S009 仅是非同行评审开源实现，因此所有正式优化结论仍依赖本项目的多种子、加密几何和独立复核。
- 题面没有真实烟幕浓度、风场、消光系数和制导头判据；不能把 CFD 或探测概率模型写成已识别的主模型。
- “有效遮蔽”的圆柱覆盖比例和问题 5 的多导弹聚合目标均未定义，必须由用户在路线门确认，并做替代口径敏感性。
- 2025 格式规范原始官网旧页面在当前站点检索中未保留，采用标明来源为 CUMCM 的存档转载；发布前仍应以用户所在赛区保存的 2025 原件复核（如有）。
