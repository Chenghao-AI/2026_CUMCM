# 文献检索日志：2024 年 A 题

检索日期为 2026-09-05。公开资料使用内置浏览器、Crossref/出版社/机构公开页；未使用账号、Cookie 或绕过访问限制。OpenAlex 返回 HTTP 429，已记录为失败路线，未反复冲击限流。

| 时间 | 需求 | 查询 | 语言 | 路由 | 结果与筛选决定 |
|---|---|---|---|---|---|
| 23:36 | exact-near-exact | `"2024" "板凳龙" 数学建模` | 中 | Google Scholar | 7 条；前 5 条含 S003/S004/S006 及双语版本。打开全文而非只读摘要；文化类误命中排除。 |
| 23:38 | exact-near-exact | `bench dragon path optimization speed control` | 英 | Crossref API | 前 8 条新增 S013--S017 等 5 个直接同题成果；登记元数据，未拿摘要数值作证据。 |
| 23:39 | exact-near-exact | `板凳龙 路径优化 速度控制` | 中 | 出版社/DOI | 打开 S003--S006 全文；确认方法与中央数值分歧，全部转为隔离基准。 |
| 23:40 | mechanism-experiment | `阿基米德等距螺线 定长弦 速度递推` | 中 | Google Scholar + 同题参考文献链 | 同题全文均采用螺线与距离递推；S003/S004提供刚体/板宽敏感性，未找到真实连接间隙实验，登记缺口。 |
| 23:41 | mechanism-experiment | `Archimedean spiral fixed chord articulated chain kinematics` | 英 | Crossref + 期刊全文 | 结果一层更宽但未引入题面可识别动力学参数；决定保持纯运动学并做尺寸情景。 |
| 23:42 | method-algorithm | `continuous collision detection articulated rigid bodies` | 英 | Crossref API | 得到 S010/S018；S010全文明确离散采样可能漏碰与穿透，采用事件夹逼设计。 |
| 23:43 | method-algorithm | `bounded curvature shortest path tangent circular arcs` | 英 | Crossref + DOI | 得到 Dubins S007 与分类 S011；只作为替代路线理论，不覆盖题面双圆弧限定。 |
| 23:44 | method-algorithm | `bracketing root finding guaranteed convergence` | 英 | 作者主页 + Crossref | 核验 Brent S008；用于单调根与事件根，不把“二分法”当模型创新。 |
| 23:45 | parameter-data-standard | `2024 全国大学生数学建模竞赛 报名和参赛须知` | 中 | 组委会官网 | 下载 S002；确认论文/支撑材料分离、匿名、源程序和 MD5 提交事实。 |
| 23:46 | parameter-data-standard | `2024 A题 板凳龙 参数 result1.xlsx result2.xlsx result4.xlsx` | 中 | 本地题面 + 官方页面 | 逐页核验 S001 与三个模板；没有外部观测数据，几何参数只取题面。 |
| 23:47 | validation-failure | `板凳龙 碰撞检测 螺线近似 圆弧 B样条 速度递推` | 中 | S003--S006 全文交叉阅读 | 发现圆弧近似、栅格、节点距离代碰撞、B样条替题、固定峰值点等风险；登记为强制消融。 |
| 23:48 | validation-failure | `discrete versus continuous collision detection tunneling first contact` | 英 | S010全文 + DOI前向链 | 确认离散方法会漏碰；把“粗扫+连续事件根+步长收敛”写入架构。 |
| 23:49 | all | 五类查询在 OpenAlex 重复核验 | 中英 | OpenAlex API | HTTP 429；停止重试。已有 Scholar、Crossref、出版社/机构与组委会多路证据，不影响阶段结论。 |

## 引文链与饱和说明

- 反向链：S003 的阿基米德螺线、多重搜索、遗传算法与敏感性参考；S004 的题面与栅格参考；S006 的等距螺线、包围盒、二分搜索参考。
- 前向/相关链：Google Scholar `related`/版本入口；Crossref 同题标题扩展出 S013--S017；连续碰撞由 S010 扩至铰接体 S018；有界曲率由 S007 扩至 S011。
- 饱和判断：同题路线已反复收敛到位置递推、速度约束、碰撞、螺距、调头和速度上限六个模块；新增来源主要改变碰撞近似、优化器或给出冲突数值，没有出现需要新增状态变量或实测参数的机制。五类证据均已覆盖，剩余真实连接间隙/操作误差无公开实测，已转为敏感性缺口。

