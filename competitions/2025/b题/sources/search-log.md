# 文献检索日志：2025 年 B 题

| 时间 | 信息需求 | 查询式/入口 | 检索范围 | 命中与筛选 | 后续动作 |
|---|---|---|---|---|---|
| 2026-09-02 | 是否存在与赛题高度相似的公开成果 | `silicon carbide epitaxial layer thickness FTIR reflectance interference` | Web、Crossref、Google Scholar | 命中多篇 2026 年同题论文；S005–S009 | 核验 DOI、摘要、全文和数据特征 |
| 2026-09-02 | Google Scholar 同题成果 | `"silicon carbide epitaxial layer thickness" FTIR reflectance` | Google Scholar | 17 条；多篇明确包含 10°/15°、400–4000 cm⁻¹ | 精确题名复检并排除仅标题相似项 |
| 2026-09-02 | 相位反演方案 | `"Phase-resolved determination of SiC epitaxial layer thickness"` | Google Scholar、Crossref、Elsevier | S006；包络归一化、Fourier 初值、最小二乘精修，摘要给出 7.44 μm | 复用算法骨架，不复用数值 |
| 2026-09-02 | 同数据全流程方案 | DOI `10.1080/10589759.2026.2653119` | Taylor & Francis 开放全文、Crossref | S005；谱图均值和双角度特征与附件精确吻合 | 审计方法、判据和结果冲突 |
| 2026-09-02 | 多光束修正 | `multibeam interference corrected FTIR SiC thickness` | Google Scholar、SPIE、Crossref | S007、S009；Airy/Fabry-Pérot、Fourier、粗糙度修正 | 仅采用物理模型，拒绝任意加权判据 |
| 2026-09-02 | 工业标准 | `GB/T 42905-2023 碳化硅外延层厚度测试 红外反射法` | 国家标准全文公开系统 | S001，状态现行，2024-03-01 实施 | 正式引用条款前核对全文 |
| 2026-09-02 | 基础实验与光学常数 | `SiC homoepilayer thickness infrared reflectance dielectric function` | Crossref、期刊官网、开放书章 | S002–S004、S010–S011 | 采用 MDF/Lorentz-Drude 与独立 SEM/Hall/C-V 验证思路 |

## 尚未解决的证据缺口

- 题目附件没有独立的 SEM、台阶仪或生长标称厚度，无法直接验证绝对准确度；只能用双角度、频段留出、模型比较和不确定性评估建立内部证据。
- S006、S007、S009 的全文受站点访问限制或人机验证阻断，目前仅使用经 DOI 核验的摘要，不引用其未见细节。
- GB/T 42905-2023 的官方元数据已核验；若论文需要引用具体试验条件或计算条款，必须进一步核对官方全文。
- 同一或高度相似数据的公开结果约为 6.88–6.93 μm、7.44 μm、13.30 μm，说明预处理、折射率约束和模型可辨识性是主要风险。
