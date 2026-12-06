# Nexent 方法迁移说明

原始仓库：`https://github.com/ModelEngine-Group/nexent.git`

本工作区没有继续运行完整 Nexent 平台，而是将其适用于数学建模的设计模式迁移到 Codex 原生插件：

- NL2Agent 需求澄清 → 赛题接收与问题定义阶段门
- Manager/Managed Agent → 总控 Skill 与六个专业阶段 Skill
- PlanRepo → `project-state.json` 与决策日志
- Context Manager → Skill 渐进加载和按阶段读取资料
- Verification → 项目、数据和论文确定性检查脚本
- Evaluation → 独立评审量表、阻断项和修订循环

删除的 Nexent 克隆包括其 Git 历史、前后端、部署、数据库、测试、文档站和 SDK。它们不参与本地数学建模插件运行，删除后约节省 180 MB，并避免工作区搜索误入平台源码。

如需恢复原仓库，可在本目录重新执行：

```powershell
git clone https://github.com/ModelEngine-Group/nexent.git C:\Users\24307\Desktop\2026_math_model\nexent_math_model
```

插件中保留的精炼映射见：
`plugins/math-modeling-workbench/skills/math-modeling-orchestrator/references/nexent-patterns.md`。

