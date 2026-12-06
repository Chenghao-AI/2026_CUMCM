# 最终论文视觉质量检查

pdf_sha256: d9a6da54a450f7fdb771e45496d278d21eedd3e8086d5dfcd1408c868f6403a4
total_pages: 36
appendix_start_page: 29
edge_crossings: 0
text_overlaps: 0
clipped_objects: 0
table_overflows: 0
first_page_fill: pass; 摘要按四问组织，关键数值加粗，页面主体充实且未越界
code_listing_legibility: pass; 第30--36页代码字号一致、边界完整、无裁切
every_page_thumbnail_scan: pass; 已检查36页逐页图及4张联系表
flowchart_pages_inspected: 2

## 检查范围

- 第1页：标题、四问摘要、关键词、页码均完整；没有目录或身份信息。
- 第2页：求解路线流程图逐节点检查；连线方向清楚，未穿越节点或文字。
- 第3--14页：数据图、物性表、边界推导、守恒离散、事件定位与全量范围表均在版心内。
- 第15--23页：Q1--Q4的表格、径向剖面、两张全域热图与状态诊断图均清晰；图例、坐标轴和单位可辨。
- 第24--28页：收敛、敏感性、误差预算、最终答案、AI声明与参考文献连续完整；正文截至第28页。
- 第29--36页：完整程序清单与三份核心程序均位于附录；代码边框、行号及换页无叠盖。

## 渲染说明

最终PDF使用PyMuPDF 1.27.2按1.6倍比例渲染到`paper/qa/rendered-mupdf/`，文件严格为`page-01.png`至`page-36.png`。Poppler在当前Windows环境缺少Adobe-GB1映射，会漏绘中文，因此未把其输出作为最终视觉证据。联系表位于`paper/qa/contact-sheets/`。
