from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


PROJECT = Path(__file__).resolve().parents[2]
RESULTS = PROJECT / "experiments" / "results"
FIGURES = PROJECT / "paper" / "figures"
OUTPUT = PROJECT / "paper" / "2025年B题-碳化硅外延层厚度的确定.docx"
FONT_CN = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_CN_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
CONTENT_DXA = 9029  # A4 with 2.54 cm margins, named academic_a4_override.


def font(size, bold=False):
    path = FONT_CN_BOLD if bold and FONT_CN_BOLD.exists() else FONT_CN
    return ImageFont.truetype(str(path), size)


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def chart_canvas(title, width=1600, height=940):
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((80, 35), title, font=font(38, True), fill="#18324A")
    return image, draw


def plot_panel(draw, box, x, series, title, xlabel="波数 / cm^-1", ylabel="反射率 / %"):
    left, top, right, bottom = box
    draw.rectangle(box, outline="#B6C1CB", width=2)
    draw.text((left, top - 34), title, font=font(23, True), fill="#1F4D78")
    all_y = np.concatenate([np.asarray(y) for _, y, _ in series])
    ymin, ymax = float(np.nanmin(all_y)), float(np.nanmax(all_y))
    pad = max((ymax - ymin) * 0.08, 0.5)
    ymin -= pad; ymax += pad
    xmin, xmax = float(np.min(x)), float(np.max(x))
    for j in range(5):
        yy = top + (bottom - top) * j / 4
        value = ymax - (ymax - ymin) * j / 4
        draw.line((left, yy, right, yy), fill="#E8EDF2", width=1)
        draw.text((left - 70, yy - 11), f"{value:.1f}", font=font(17), fill="#52606D")
    for j in range(5):
        xx = left + (right - left) * j / 4
        value = xmin + (xmax - xmin) * j / 4
        draw.line((xx, top, xx, bottom), fill="#EEF2F5", width=1)
        draw.text((xx - 32, bottom + 8), f"{value:.0f}", font=font(17), fill="#52606D")
    colors = ["#1769AA", "#D1495B", "#2A9D8F", "#E9A03B"]
    for idx, (label, y, style) in enumerate(series):
        y = np.asarray(y)
        xx = left + (np.asarray(x) - xmin) / (xmax - xmin) * (right - left)
        yy = bottom - (y - ymin) / (ymax - ymin) * (bottom - top)
        points = list(zip(xx.tolist(), yy.tolist()))
        draw.line(points, fill=colors[idx % len(colors)], width=3 if style == "solid" else 2)
        lx = right - 210
        ly = top + 15 + idx * 30
        draw.line((lx, ly + 10, lx + 48, ly + 10), fill=colors[idx % len(colors)], width=4)
        draw.text((lx + 58, ly), label, font=font(18), fill="#263238")
    draw.text(((left + right) / 2 - 60, bottom + 42), xlabel, font=font(18), fill="#263238")
    draw.text((left - 88, top - 4), ylabel, font=font(17), fill="#263238")


def make_figures():
    FIGURES.mkdir(parents=True, exist_ok=True)
    spectra = load_csv(PROJECT / "data" / "processed" / "spectra-long.csv")
    grouped = {}
    for row in spectra:
        grouped.setdefault(row["series_id"], [[], []])
        grouped[row["series_id"]][0].append(float(row["wavenumber_cm1"]))
        grouped[row["series_id"]][1].append(float(row["reflectance_pct"]))

    image, draw = chart_canvas("四组红外反射光谱及双角度一致性")
    panels = [(120, 150, 760, 500), (880, 150, 1520, 500), (120, 590, 760, 900), (880, 590, 1520, 900)]
    for box, sid in zip(panels, ("SiC_10deg", "SiC_15deg", "Si_10deg", "Si_15deg")):
        x = np.asarray(grouped[sid][0])[::8]
        y = np.asarray(grouped[sid][1])[::8]
        plot_panel(draw, box, x, [(sid.replace("deg", "°"), y, "solid")], sid.replace("deg", "°"))
    image.save(FIGURES / "fig1-spectra.png", quality=95)

    predictions = load_csv(RESULTS / "EXP001-fit-curves.csv")
    selected = {}
    for row in predictions:
        if row["sample"] == "SiC" and row["model"] == "double_beam":
            selected.setdefault(row["series_id"], [[], [], []])
            selected[row["series_id"]][0].append(float(row["wavenumber_cm1"]))
            selected[row["series_id"]][1].append(float(row["observed_reflectance"]) * 100)
            selected[row["series_id"]][2].append(float(row["fitted_reflectance"]) * 100)
    si_predictions = load_csv(RESULTS / "EXP008-si-convergence-predictions.csv")
    for row in si_predictions:
        if row["model"] == "drude_airy":
            selected.setdefault(row["series_id"], [[], [], []])
            selected[row["series_id"]][0].append(float(row["wavenumber_cm1"]))
            selected[row["series_id"]][1].append(float(row["observed_reflectance"]) * 100)
            selected[row["series_id"]][2].append(float(row["fitted_reflectance"]) * 100)
    image, draw = chart_canvas("主模型拟合：SiC 双光束，Si 动态 Drude-Airy")
    for box, sid in zip(panels, ("SiC_10deg", "SiC_15deg", "Si_10deg", "Si_15deg")):
        x, obs, fitv = (np.asarray(v)[::5] for v in selected[sid])
        plot_panel(draw, box, x, [("观测", obs, "solid"), ("拟合", fitv, "solid")], sid.replace("deg", "°"))
    image.save(FIGURES / "fig2-fits.png", quality=95)

    comparison = {}
    for row in si_predictions:
        if row["model"] in {"constant_airy", "drude_airy"}:
            comparison.setdefault(row["series_id"], {}).setdefault(row["model"], [[], [], []])
            values = comparison[row["series_id"]][row["model"]]
            values[0].append(float(row["wavenumber_cm1"]))
            values[1].append(float(row["observed_reflectance"]) * 100)
            values[2].append(float(row["fitted_reflectance"]) * 100)
    image, draw = chart_canvas("硅片收敛包络：常折射率模型与动态复折射率模型", 1600, 720)
    si_panels = [(120, 150, 760, 610), (880, 150, 1520, 610)]
    for box, sid in zip(si_panels, ("Si_10deg", "Si_15deg")):
        x, obs, fit_dynamic = (np.asarray(v)[::5] for v in comparison[sid]["drude_airy"])
        _, _, fit_constant = (np.asarray(v)[::5] for v in comparison[sid]["constant_airy"])
        plot_panel(draw, box, x, [("观测", obs, "solid"), ("动态Drude-Airy", fit_dynamic, "solid"),
                                  ("常n Airy", fit_constant, "solid")], sid.replace("deg", "°"))
    image.save(FIGURES / "fig6-si-convergence.png", quality=95)

    exp2 = json.loads((RESULTS / "EXP002-validation-results.json").read_text(encoding="utf-8"))
    rows = [r for r in exp2["profile_scenarios"] if r["model"] == "double_beam"]
    labels = [r["scenario"].replace("SiC_", "").replace("deg", "°") for r in rows]
    values = [r["thickness_um"] for r in rows]
    image, draw = chart_canvas("SiC 厚度的频段、角度、光学参数与质控敏感性", 1600, 820)
    left, top, right, bottom = 180, 150, 1510, 690
    draw.line((left, top, left, bottom), fill="#566573", width=3)
    draw.line((left, bottom, right, bottom), fill="#566573", width=3)
    ymin, ymax = 7.34, 7.54
    for j in range(5):
        yy = bottom - (bottom - top) * j / 4
        val = ymin + (ymax - ymin) * j / 4
        draw.line((left, yy, right, yy), fill="#E5E9ED", width=1)
        draw.text((90, yy - 12), f"{val:.2f}", font=font(19), fill="#52606D")
    step = (right - left) / len(values)
    for i, (label, value) in enumerate(zip(labels, values)):
        x0 = left + i * step + step * 0.2
        x1 = left + (i + 1) * step - step * 0.2
        y0 = bottom - (value - ymin) / (ymax - ymin) * (bottom - top)
        draw.rectangle((x0, y0, x1, bottom), fill="#2E74B5")
        draw.text((x0 - 2, y0 - 28), f"{value:.3f}", font=font(17, True), fill="#1F4D78")
        draw.text((x0 - 12, bottom + 12), label, font=font(15), fill="#263238")
    draw.text((20, 110), "厚度 / μm", font=font(20), fill="#263238")
    image.save(FIGURES / "fig3-sensitivity.png", quality=95)

    exp5 = json.loads((RESULTS / "EXP005-partial-coherence.json").read_text(encoding="utf-8"))
    exp8 = json.loads((RESULTS / "EXP008-si-convergence.json").read_text(encoding="utf-8"))
    image, draw = chart_canvas("多光束证据：复杂度改善与高阶相干保留系数", 1600, 760)
    sic_fit = next(item for item in exp5["fits"] if item["sample"] == "SiC")
    cards = [
        {"name": "SiC 外延片", "line1": f"η = {sic_fit['coherence_retention']:.2f}",
         "line2": f"ΔRIC = {sic_fit['ric_difference_vs_double']:+.2f}", "verdict": "高阶项可检测，影响很小"},
        {"name": "Si 参考片", "line1": "RMSE -89.4%",
         "line2": f"ΔIC = {exp8['comparisons']['drude_airy_delta_ic_vs_drude_double']:+.0f}",
         "verdict": "色散与Airy均不可省略"},
    ]
    for i, fit in enumerate(cards):
        x0 = 250 + i * 700
        draw.rounded_rectangle((x0, 180, x0 + 480, 620), radius=24, fill="#F4F6F9", outline="#B8C4CE", width=3)
        draw.text((x0 + 135, 220), fit["name"], font=font(30, True), fill="#18324A")
        draw.text((x0 + 55, 315), fit["line1"], font=font(36, True), fill="#9B1C1C")
        draw.text((x0 + 55, 400), fit["line2"], font=font(29, True), fill="#334E68")
        draw.text((x0 + 55, 500), fit["verdict"], font=font(22, True), fill="#52606D")
    draw.text((265, 665), "注：SiC 使用稳健 RIC；Si 使用全频段平方误差的信息准则，二者不作数值横比。", font=font(21), fill="#52606D")
    image.save(FIGURES / "fig4-model-selection.png", quality=95)

    exp7 = json.loads((RESULTS / "EXP007-dynamic-extrema.json").read_text(encoding="utf-8"))
    central = [row for row in exp7["results"] if row["scenario"] == "fitted_anchor"]
    image, draw = chart_canvas("动态折射率极值序列与全谱 M1 的交叉估计", 1600, 820)
    left, top, right, bottom = 190, 145, 1500, 675
    draw.line((left, top, left, bottom), fill="#566573", width=3)
    draw.line((left, bottom, right, bottom), fill="#566573", width=3)
    ymin, ymax = 7.35, 7.53
    for j in range(7):
        yy = bottom - (bottom - top) * j / 6
        val = ymin + (ymax - ymin) * j / 6
        draw.line((left, yy, right, yy), fill="#E5E9ED", width=1)
        draw.text((95, yy - 12), f"{val:.2f}", font=font(18), fill="#52606D")
    windows = [61, 101, 151]
    colors = {"SiC_10deg": "#1769AA", "SiC_15deg": "#D1495B"}
    offsets = {"SiC_10deg": -38, "SiC_15deg": 38}
    for row in central:
        x = left + 220 + windows.index(row["window_points"]) * 380 + offsets[row["series_id"]]
        y = bottom - (row["thickness_um"] - ymin) / (ymax - ymin) * (bottom - top)
        draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill=colors[row["series_id"]])
    m1 = exp7["summary"]["full_spectrum_m1_um"]
    ym1 = bottom - (m1 - ymin) / (ymax - ymin) * (bottom - top)
    draw.line((left, ym1, right, ym1), fill="#2A9D8F", width=4)
    draw.text((right - 320, ym1 - 32), f"全谱 M1 = {m1:.3f} μm", font=font(20, True), fill="#26796B")
    for i, w in enumerate(windows):
        x = left + 220 + i * 380
        draw.text((x - 85, bottom + 18), f"平滑窗口 {w} 点", font=font(18), fill="#263238")
    draw.ellipse((260, 720, 280, 740), fill=colors["SiC_10deg"]); draw.text((290, 714), "10° 极小值序列", font=font(18), fill="#263238")
    draw.ellipse((650, 720, 670, 740), fill=colors["SiC_15deg"]); draw.text((680, 714), "15° 极小值序列", font=font(18), fill="#263238")
    draw.text((20, 105), "厚度 / μm", font=font(20), fill="#263238")
    image.save(FIGURES / "fig5-extrema-triangulation.png", quality=95)


def set_run_font(run, name="宋体", size=10.5, bold=None, color="000000"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for tag, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{tag}"))
        if node is None:
            node = OxmlElement(f"w:{tag}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value)); node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    tbl_w.set(qn("w:w"), str(sum(widths))); tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = OxmlElement("w:tblInd"); tbl_ind.set(qn("w:w"), "120"); tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)
    grid = table._tbl.tblGrid
    for child in list(grid): grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol"); col.set(qn("w:w"), str(width)); grid.append(col)
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width / 1440)
            tc_w = cell._tc.get_or_add_tcPr().first_child_found_in("w:tcW")
            tc_w.set(qn("w:w"), str(width)); tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def shade_cell(cell, fill):
    shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def add_table(doc, headers, rows, widths, font_size=9):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_repeat_table_header(table.rows[0])
    for cell, text in zip(table.rows[0].cells, headers):
        shade_cell(cell, "E8EEF5")
        p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(text)); set_run_font(r, "黑体", font_size, True, "18324A")
    for values in rows:
        cells = table.add_row().cells
        for cell, text in zip(cells, values):
            p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.05
            r = p.add_run(str(text)); set_run_font(r, "宋体", font_size)
    set_table_geometry(table, widths)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    return table


def add_body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    if indent: p.paragraph_format.first_line_indent = Cm(0.74)
    r = p.add_run(text); set_run_font(r)
    return p


def add_formula(doc, text, number=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text); set_run_font(r, "Cambria Math", 11)
    if number:
        r2 = p.add_run(f"    ({number})"); set_run_font(r2, "Cambria Math", 10)


def add_caption(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text); set_run_font(r, "宋体", 9, False, "4A5560")


def add_figure(doc, path, width, alt_text):
    shape = doc.add_picture(str(path), width=width)
    shape._inline.docPr.set("descr", alt_text)
    shape._inline.docPr.set("title", alt_text)
    return shape


def configure_doc(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0); section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54); section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54); section.right_margin = Cm(2.54)
    section.header_distance = Cm(1.25); section.footer_distance = Cm(1.25)
    section.different_first_page_header_footer = True
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "宋体"; normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6); normal.paragraph_format.line_spacing = 1.25
    code = styles.add_style("Code", 1)
    code.font.name = "Consolas"; code._element.rPr.rFonts.set(qn("w:eastAsia"), "等线")
    code.font.size = Pt(6.5)
    code.paragraph_format.space_before = Pt(0); code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.line_spacing = Pt(7.5)
    for level, size, before, after in ((1, 16, 18, 10), (2, 13, 12, 6), (3, 12, 8, 4)):
        style = styles[f"Heading {level}"]
        style.font.name = "黑体"; style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.size = Pt(size); style.font.bold = True
        style.font.color.rgb = RGBColor.from_string("1F4D78" if level > 1 else "18324A")
        style.paragraph_format.space_before = Pt(before); style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = header.add_run("2025 年 B 题  |  碳化硅外延层厚度的确定")
    set_run_font(hr, "宋体", 8.5, False, "667788")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("第 "); set_run_font(run, "宋体", 8.5, False, "667788")
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)
    run = footer.add_run(" 页"); set_run_font(run, "宋体", 8.5, False, "667788")
    section.first_page_header.paragraphs[0].text = ""


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    if level == 1 and text not in {"摘要", "参考文献"}:
        p.paragraph_format.page_break_before = True
    r = p.add_run(text); set_run_font(r, "黑体", {1:16,2:13,3:12}[level], True,
                                      "18324A" if level == 1 else "1F4D78")
    return p


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_code_appendix(doc):
    manifest = PROJECT / "supporting" / "supporting-materials-manifest.csv"
    rows = [row for row in load_csv(manifest) if row["include"].strip().lower() in {"yes", "true", "1", "是"}]
    add_heading(doc, "附录：支撑材料与完整源程序", 1)
    add_body(doc, "本附录列出论文正式结果对应的全部支撑文件及 SHA-256，并给出数据处理和模型计算的完整、可运行源程序。原始竞赛附件不重复打包；复现入口为 supporting/reproduce.ps1。", indent=False)
    add_heading(doc, "A. 支撑材料文件列表", 2)
    table_rows = []
    for row in rows:
        path = PROJECT / row["path"]
        digest = row.get("sha256", "") or file_sha256(path)
        table_rows.append((row["path"], row["role"], row["related_claims"], digest))
    add_table(doc, ["路径", "作用", "关联主张", "SHA-256"], table_rows,
              [2600, 2400, 1100, 3929], font_size=6.3)
    add_heading(doc, "A.1 SHA-256 连续校验清单", 3)
    for start in range(0, len(table_rows), 12):
        p = doc.add_paragraph(style="Code")
        lines = [f"{digest}  {path}" for path, _, _, digest in table_rows[start:start + 12]]
        r = p.add_run("\n".join(lines)); set_run_font(r, "Consolas", 6.5)
    add_heading(doc, "B. 完整、可运行的源程序代码", 2)
    code_rows = [row for row in rows if Path(row["path"]).suffix.lower() in {".py", ".ps1"}]
    for index, row in enumerate(code_rows, start=1):
        relative = row["path"]
        path = PROJECT / relative
        add_heading(doc, f"B.{index} {relative}", 3)
        add_body(doc, f"SHA-256：{row.get('sha256', '') or file_sha256(path)}", indent=False)
        lines = path.read_text(encoding="utf-8").splitlines()
        numbered = [f"{line_no:04d}  {line}" for line_no, line in enumerate(lines, start=1)]
        for start in range(0, len(numbered), 45):
            p = doc.add_paragraph(style="Code")
            p.paragraph_format.keep_together = False
            r = p.add_run("\n".join(numbered[start:start + 45]))
            set_run_font(r, "Consolas", 6.5)


def build_docx():
    make_figures()
    exp1 = json.loads((RESULTS / "EXP001-model-results.json").read_text(encoding="utf-8"))
    exp2 = json.loads((RESULTS / "EXP002-validation-results.json").read_text(encoding="utf-8"))
    exp3 = json.loads((RESULTS / "EXP003-seed-robustness.json").read_text(encoding="utf-8"))
    exp4 = json.loads((RESULTS / "EXP004-multibeam-diagnostics.json").read_text(encoding="utf-8"))
    exp5 = json.loads((RESULTS / "EXP005-partial-coherence.json").read_text(encoding="utf-8"))
    exp6 = json.loads((RESULTS / "EXP006-block-holdout.json").read_text(encoding="utf-8"))
    exp8 = json.loads((RESULTS / "EXP008-si-convergence.json").read_text(encoding="utf-8"))
    fits = {(x["sample"], x["model"]): x for x in exp1["fits"]}

    doc = Document(); configure_doc(doc)
    doc.core_properties.title = "碳化硅外延层厚度的确定"
    doc.core_properties.subject = "2025年B题数学建模论文"
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(10)
    r = p.add_run("碳化硅外延层厚度的确定")
    set_run_font(r, "黑体", 24, True, "18324A")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(22)
    r = p.add_run("基于频域相位、Lorentz-Drude 色散与部分相干模型的双角度反演")
    set_run_font(r, "宋体", 12, False, "52606D")

    add_heading(doc, "摘要", 1)
    abstract = (
        "针对红外反射光谱测定碳化硅外延层厚度的问题，本文构建混合反演框架，贯通条纹频率估计与全谱物理拟合。首先由 Snell 定律和往返相位差推导严格双光束模型，利用 Fourier、Hilbert 相位和动态折射率极值序列获得初值与交叉估计；随后以 Lorentz-Drude 复介电函数描述材料色散，用 Airy 无穷级数和连续波段留出检验多光束效应。SiC 双光束结果为 7.434 μm，极值序列交叉估计为 7.461 μm，多光束校正为 7.435 μm；高阶项可检测但厚度仅变化 +0.013%。对硅片，常折射率模型无法解释条纹振幅随波数收敛；改用外延层—衬底双 Drude 复折射率和完全相干 Airy 模型后，双角度 RMSE 降低 89.4%，五段留出均优于常折射率基线，厚度为 3.409 μm。按 0.26m_e 有效质量换算，等效载流子浓度约为 3.60×10^17 与 3.90×10^19 cm^-3，但因缺少 Hall 或截面真值，仅作模型参数解释。SiC 折射率锚点 ±2% 对应 7.359–7.509 μm，本文将其称为参数敏感性包络，不宣称绝对测量准确度。"
    )
    add_body(doc, abstract, indent=False)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(12)
    r = p.add_run("关键词："); set_run_font(r, "黑体", 10.5, True)
    r = p.add_run("碳化硅外延层；红外反射；厚度反演；Lorentz-Drude；多光束干涉；稳健拟合")
    set_run_font(r)

    add_heading(doc, "1 问题重述与问题分析", 1)
    add_body(doc, "红外光照射外延片时，空气/外延层表面反射光与外延层/衬底界面返回光之间产生随波数变化的干涉条纹。红外反射法已形成国家标准 [1]。题目要求在一次返回近似下建立厚度模型，计算两组 SiC 双角度数据并评价可靠性；进一步给出多光束干涉的形成条件，判断硅片与 SiC 数据中的高阶反射是否可辨识，并在必要时校正厚度。")
    add_body(doc, "本文采用文献锚定的 R3 混合路线：频域相位提供稳健初值，频率相关复折射率消除常折射率偏差，双角度共享厚度提高可辨识性，双光束、完全相干 Airy 与部分相干模型使用同一稳健目标比较 [2-6,9-10]。所有正式数值均由附件独立重算；高度相似的公开研究分别报告约 6.876 μm、7.44 μm 与 13.30 μm [5-7]，冲突结果仅作为可辨识性警示，不作为本题数值来源。")
    add_heading(doc, "1.1 任务分解", 2)
    add_table(doc, ["子问题", "建模目标", "输出与验证"], [
        ("Q1", "由光程差和 Fresnel 系数建立严格双光束模型", "厚度公式；量纲、退化与合成恢复"),
        ("Q2", "由附件 1、2 联合反演 SiC 厚度", "M1 主值；跨角度、频段、参数与随机种子稳健性"),
        ("Q3a", "推导多光束形成和可观测条件", "Airy 几何级数；相干、吸收、反射率、平行度与分辨率"),
        ("Q3b", "判断附件 3、4 是否存在多光束", "M1/M2/M3 比较；RIC 与连续波段留出"),
        ("Q3c", "回查并校正 SiC 结果", "校正前后厚度、物理量级和工程显著性")
    ], [1050, 3900, 4079], font_size=8.3)
    add_caption(doc, "表 1  子问题、建模目标与验证闭环")
    add_heading(doc, "1.2 解题路线与证据闭环", 2)
    add_body(doc, "路线的关键不是简单叠加算法，而是把每一步的角色限定清楚：M0 回答“条纹在哪里、厚度大致多少”；M1 回答“双光束假设下厚度是多少”；M2 回答“完全相干高阶往返会怎样改变结果”；M3 检验真实谱更接近哪个端点。最终结论必须同时通过物理嵌套关系、复杂度惩罚、未见波段预测和敏感性实验。")
    add_body(doc, "这样设计还避免了两类常见错误：其一，让色散参数任意吸收条纹相位，得到表面拟合好但厚度不可辨识的解；其二，仅凭训练残差略降便宣称多光束显著。本文用文献锚点、有界搜索、M1 暖启动和留出预测依次限制这两类风险。")

    add_heading(doc, "2 数据审计与预处理", 1)
    add_body(doc, "四个附件各含 7469 个观测，波数范围为 399.6747–4000.122 cm^-1，中位步长约 0.482 cm^-1；无空值、公式或 Excel 错误。四条谱的首点反射率均为 0，附件 2 有 262 个点高于 100%，集中在低波数标定异常段。为保持证据链，清洗阶段不删除或篡改任何数值，仅在长表中登记质量标记。")
    add_figure(doc, FIGURES / "fig1-spectra.png", Cm(15.7), "四组原始红外反射光谱，分别为SiC与Si样片的10度和15度测量")
    add_caption(doc, "图 1  四组原始红外反射光谱（绘图下采样不影响计算）")
    add_body(doc, "主拟合选取 1500–4000 cm^-1：该区间避开 SiC 最强声子吸收区，也自然排除了附件 2 中超过 100% 的标定异常点。稳健性实验另考察 1200–4000、1500–3500 和 1800–4000 cm^-1，防止单一频段选择决定结论。")
    add_heading(doc, "2.1 数据质量与处理原则", 2)
    add_table(doc, ["检查项", "发现", "处理"], [
        ("网格", "四谱均为 7469 点，波数严格递增且网格一致", "保留原网格；适合双角度逐点联合"),
        ("缺失/公式", "无缺失、公式或 Excel 错误", "不插补、不平滑替换原值"),
        ("边界点", "四谱首点反射率均为 0", "登记质量标记；主频段不受影响"),
        ("超范围值", "附件2低波数段有262点大于100%", "不改原值；稳健损失与质控消融"),
        ("谱间一致性", "SiC 双角度相关约0.9987，Si约0.9943", "共享厚度，保留角度专属基线")
    ], [1800, 3700, 3529], font_size=8.2)
    add_body(doc, "预处理只完成格式标准化、单位统一和质量标记，不对原始反射率作不可逆修补。用于 FFT/Hilbert 的去趋势和加窗属于算法内部变换；用于全谱拟合的观测值仍来自规范化长表。由此可将“数据事实”“算法变换”和“模型输出”三层严格分开。")

    add_heading(doc, "3 模型假设与符号", 1)
    add_body(doc, "假设外延层在测量光斑内厚度均匀、界面近似平行；空气折射率取 1；同一样片在两个入射角下共享厚度与材料光学参数；仪器响应在所选高波数区可用每个角度独立的正尺度、常数偏置与线性慢变项描述。SiC 的声子参数采用核验文献中的数量级锚点，载流子参数只在预登记边界内搜索。")
    add_table(doc, ["符号", "含义", "单位"], [
        ("nu", "真空波数", "cm^-1"), ("d", "外延层或薄层厚度", "μm（计算中换算为 cm）"),
        ("theta0, theta1", "空气侧与层内折射角", "°"), ("n=n_r+i*k", "复折射率", "无量纲"),
        ("beta", "层内单程相位", "rad"), ("eta", "高阶相干保留系数", "0-1")
    ], [1200, 5500, 2329])
    add_heading(doc, "3.1 高风险假设与可检验后果", 2)
    add_table(doc, ["假设", "若不成立的后果", "本文检验"], [
        ("光斑内厚度可用单值表示", "楔角或非均匀性使条纹对比度下降", "M3 相干保留系数、连续波段留出"),
        ("标称角度可视为已知", "厚度产生系统偏移", "10°/15° 单独拟合并比较"),
        ("所选频段为弱吸收区", "复折射率和幅值误差增大", "三种拟合频段消融"),
        ("光学常数锚点合理", "厚度与折射率耦合", "eps_inf ±2% 扰动"),
        ("相邻误差可能相关", "常规独立样本区间过窄", "残差自相关、块删失和连续留出")
    ], [2500, 3300, 3229], font_size=8.2)
    add_body(doc, "上述假设均不通过文字自证。论文只在相应实验支持的范围内下结论：例如，分块删失支持内部重复性，却不能替代 SEM 真值；M3 的 η 支持端点比较，却不能解释为直接测得的相干长度。")

    add_heading(doc, "4 问题一：双光束厚度模型", 1)
    add_body(doc, "由 Snell 定律 n0*sin(theta0)=n1*sin(theta1)，可将外延层内沿法向的有效折射因子写为")
    add_formula(doc, "q(nu, theta0) = sqrt[n1(nu)^2 - sin(theta0)^2]", 1)
    add_body(doc, "空气/外延层表面反射光与界面第一次返回光的传播相位差为")
    add_formula(doc, "Phi(nu, theta0) = 4*pi*d*nu*q(nu, theta0) + phi_r(nu)", 2)
    add_body(doc, "当相邻条纹间 q 与反射相位变化缓慢时，若条纹关于波数的周期为 Δν̃，则")
    add_formula(doc, "d ~= 1/(2*q*delta_nu) = f_nu/(2*q)", 3)
    add_body(doc, "式（3）揭示厚度由条纹频率与折射率共同决定，也说明直接把 n 当常数会产生系统偏差。本文以 FFT 和 Hilbert 相位实现式（3），再进入色散全谱模型。")
    add_heading(doc, "4.1 从光程差到条纹频率", 2)
    add_body(doc, "设外延层内折射角为 θ1，一次往返的几何光程差为 2d n1 cosθ1。波数表示下传播相位为 4πdν̃n1cosθ1。把 Snell 定律代入后，n1cosθ1 可写成 q，因此入射角、色散和厚度通过同一相位坐标耦合。若 q 随波数缓慢变化，令相位增加 2π 即得到相邻同类极值间距公式；若变化不可忽略，则必须对连续相位或完整反射谱拟合。")
    add_heading(doc, "4.2 严格双光束振幅", 2)
    add_body(doc, "第一次返回光在进入外延层和返回空气时各经历一次透射，因此振幅不能写成简单的 r01+r12exp(2iβ)，而应包含 t01t10。对 s、p 偏振分别使用复 Fresnel 系数，再取非偏振平均。首轮独立评审正是通过这一物理路径检查发现旧式遗漏；修正后所有实验已全量重算。")
    add_formula(doc, "R^(2) = ( |r_s^(2)|^2 + |r_p^(2)|^2 ) / 2", 4)
    add_heading(doc, "4.3 简化公式的误差传播", 2)
    add_body(doc, "由 d=[2qΔν̃]^-1，可得一阶相对扰动约为 δd/d≈-δq/q-δ(Δν̃)/Δν̃。条纹周期可由较长频段和双角度降低随机波动，而 q 来自折射率模型，其系统误差不会因观测点增多而自动消失。因此后续可靠性分析把光学常数扰动单列，而不与随机搜索标准差混合。")

    add_heading(doc, "5 色散、全谱反射与数值算法", 1)
    add_heading(doc, "5.1 Lorentz-Drude 复介电函数", 2)
    add_body(doc, "SiC 在红外区同时受晶格振动与自由载流子影响。采用")
    add_formula(doc, "eps(nu) = eps_inf*(nu_L^2-nu^2-i*Gamma_L*nu)/(nu_T^2-nu^2-i*Gamma_T*nu) - nu_p^2/(nu^2+i*gamma_p*nu)", 4)
    add_body(doc, "并取复折射率 n=sqrt(eps)。该 Lorentz-Drude 框架与红外反射全谱拟合方法来自基础实验研究 [2-4,8-10]。厚度、外延层与衬底等离子体波数和阻尼在物理边界内联合搜索；声子参数固定后通过 ±2% 高频介电常数扰动检验系统敏感性。")
    add_heading(doc, "5.2 双光束、Airy 与部分相干模型", 2)
    add_formula(doc, "r_2 = r01 + t01*t10*r12*exp(2*i*beta)", 5)
    add_formula(doc, "r_inf = [r01+r12*exp(2*i*beta)]/[1+r01*r12*exp(2*i*beta)]", 6)
    add_formula(doc, "r_eta = r01 + t01*t10*r12*exp(2*i*beta)/[1+eta*r01*r12*exp(2*i*beta)],  0<=eta<=1", 7)
    add_body(doc, "对 s、p 偏振分别计算 Fresnel 系数并取反射率平均 [3-5]。式（7）在 eta=0 时退化为双光束，在 eta=1 时成为完全相干 Airy 模型，可把有限相干长度、粗糙度与角度展宽对高阶项的抑制综合为可检验参数。")
    add_heading(doc, "5.3 稳健联合反演", 2)
    add_body(doc, "算法先对去趋势谱加 Hanning 窗并零填充，提取主频与连续相位初值；随后以固定随机种子在有界参数空间搜索，对厚度剖面和光学参数做投影坐标细化。M2 把 M1 最优解作为暖启动候选。两个角度共享厚度与材料参数，每个角度仅保留三个慢变仪器干扰项。模型选择使用稳健信息准则 RIC，并以五段连续波数留出预测复核；RIC 是 BIC 型惩罚而非标准 BIC。")
    add_formula(doc, "L_rob = mean[ rho_delta( R_obs - R_model ) ]", 8)
    add_formula(doc, "RIC = n*ln(L_rob) + k*ln(n)", 9)
    add_heading(doc, "5.4 算法流程", 2)
    add_table(doc, ["步骤", "输入与操作", "输出/防护"], [
        ("1 数据审计", "核对网格、范围、缺失和异常标记", "只读原始附件；生成长表与哈希"),
        ("2 M0 初始化", "去趋势、Hanning窗、FFT与Hilbert相位", "四谱初值；零填充不视为新增信息"),
        ("3 M1 搜索", "双角度共享厚度；有界随机搜索", "严格双光束最优参数"),
        ("4 局部精修", "厚度剖面与光学参数坐标细化", "每轮投影回配置边界"),
        ("5 M2/M3", "M1暖启动；Airy与部分相干拟合", "避免复杂模型随机漏解"),
        ("6 模型判定", "RIC、五段留出、物理往返因子", "区分统计可检测与工程影响"),
        ("7 稳健性", "频段、角度、参数、删块、种子、合成谱", "限制可主张范围")
    ], [1000, 4800, 3229], font_size=8.2)
    add_body(doc, "慢变尺度、偏置和线性项通过给定物理谱后的线性稳健拟合确定，不参与条纹相位的自由扭曲。对每个候选厚度，两个角度同时贡献目标函数；因此优化结果是对同一几何厚度的联合估计，而不是两个独立答案的算术平均。")

    add_heading(doc, "6 问题二：SiC 外延层厚度", 1)
    phase_rows = []
    for sid in ("SiC_10deg", "SiC_15deg"):
        v = exp1["phase_baseline"][sid]
        phase_rows.append((sid.replace("deg", "°"), f"{v['period_fft_cm1']:.3f}", f"{v['thickness_fft_um']:.3f}", f"{v['thickness_hilbert_um']:.3f}"))
    add_table(doc, ["光谱", "FFT 周期/cm^-1", "FFT 厚度/μm", "Hilbert 厚度/μm"], phase_rows, [1900, 2200, 2464, 2465])
    add_body(doc, "常折射率基线给出 7.703–7.862 μm；纳入色散并联合拟合后，严格双光束 M1 厚度为 7.433989 μm，完全相干 M2 为 7.434989 μm。两者只相差 +0.001 μm，即约 +0.013%。M2 的归一化反射率 RMSE 为 0.001537。")
    add_figure(doc, FIGURES / "fig2-fits.png", Cm(15.7), "四组光谱观测值与主模型拟合曲线，SiC使用双光束模型，Si使用动态Drude-Airy模型")
    add_caption(doc, "图 2  主模型对四组光谱的拟合（SiC-M1，Si-Drude-Airy）")
    add_body(doc, "M0 与 M1 的差异约 0.27–0.43 μm，说明常折射率近似虽适合初始化，却不宜作为最终值。问题二在双光束假设下取 7.434 μm；问题三纳入高阶项后的校正值为 7.435 μm。")
    add_heading(doc, "6.1 结果对照与主值选择", 2)
    add_table(doc, ["模型", "SiC厚度/μm", "角色", "结论"], [
        ("M0-FFT/Hilbert", "7.703–7.862", "常折射率频域基线", "仅用于初始化"),
        ("M1 双光束", "7.433989", "Q2 题设模型", "主报告 7.434"),
        ("M2 Airy", "7.434989", "Q3 多光束校正", "校正后 7.435"),
        ("M2-M1", "+0.001000", "高阶项影响", "+0.013%，工程影响很小")
    ], [1900, 2100, 2700, 2329], font_size=8.2)
    add_body(doc, "双角度单独拟合的 M1 厚度分别为 7.461 μm 和 7.401 μm，相差 0.060 μm。联合值位于两者之间，且在三种主频段和八块删失中保持在约 7.428–7.440 μm。角度差提示模型和仪器仍有系统结构，因此正文保留三位小数，不把优化器输出的六位小数误当测量精度。")
    add_heading(doc, "6.2 动态折射率极值序列的三角验证", 2)
    add_body(doc, "为避免全谱幅值拟合成为唯一证据，本文在同一 1500–4000 cm^-1 频段提取反射极小值，将每个极值映射到 x_i=ν̃_i q(ν̃_i,θ)，再以极值级次 i 对 x_i 做 Theil–Sen 斜率回归。该方法使用峰位而非反射率幅值，对尺度、偏置和慢变基线的误差源不同。")
    add_formula(doc, "d_ext = 10^4 / [ 2 * median_{i<j} (x_j-x_i)/(j-i) ]", 10)
    add_figure(doc, FIGURES / "fig5-extrema-triangulation.png", Cm(15.7), "两个入射角和三个平滑窗口下的动态折射率极值序列厚度估计，并与全谱M1对照")
    add_caption(doc, "图 3  动态折射率极值序列与全谱 M1 的交叉估计")
    add_body(doc, "在 61、101、151 点三个平滑窗口和两个角度下，中心中位数为 7.460922 μm，范围为 7.400218–7.495578 μm；比全谱 M1 高 0.026933 μm。进一步联合改变等离子体锚点和 eps_inf±2%，极值路线范围扩展到 7.326923–7.571646 μm。两条路线在系统敏感性范围内一致，但并非完全独立，因为都使用同一类折射率证据。")

    add_heading(doc, "7 问题三：多光束条件、诊断与校正", 1)
    add_heading(doc, "7.1 多光束可观测条件", 2)
    add_body(doc, "高阶返回光能形成可辨识条纹，需要界面反射系数乘积不可忽略、层内吸收不会在一次往返后耗尽能量、光源相干长度大于往返光程差、上下界面近似平行，且仪器波数分辨率足以解析自由光谱范围 [3-5]。若任一条件失效，物理上存在的高阶反射也可能在观测谱中退相干。")
    add_heading(doc, "7.2 硅片数据", 2)
    si_rows = []
    for sid in ("Si_10deg", "Si_15deg"):
        v = exp1["phase_baseline"][sid]
        si_rows.append((sid.replace("deg", "°"), f"{v['thickness_fft_um']:.3f}", f"{v['thickness_hilbert_um']:.3f}"))
    add_table(doc, ["光谱", "FFT 厚度/μm", "Hilbert 厚度/μm"], si_rows, [2400, 3314, 3315])
    add_body(doc, "附件 3、4 的条纹振幅不是恒定的：10° 数据的分位振幅跨度由 450–1000 cm^-1 的 0.677 降至 3500–4000 cm^-1 的 0.007，15° 数据由 0.750 降至 0.009。旧的常折射率 Airy 模型预测末段振幅仍约 0.09–0.11，结构上不可能解释这种收敛，故旧值 3.401 μm 作废。")
    add_formula(doc, "epsilon_Si(v) = epsilon_inf - vp^2 / (v^2 + i*gamma*v),   n(v)=sqrt(epsilon_Si(v))", 11)
    add_body(doc, "本文分别为低掺杂外延层和高掺杂衬底设置 Drude 等离子体频率与阻尼，并在两个角度间共享五个物理参数；角度专属干扰项只允许正尺度、常数偏置和线性基线。厚度和条纹相位由全谱平方预测误差确定，稳健迭代仅用于估计小幅仪器标定项，避免把低波数的大振幅真结构误删为异常。")
    si_main = next(item for item in exp8["models"] if item["model"] == "drude_airy")
    si_double = next(item for item in exp8["models"] if item["model"] == "drude_double")
    si_constant = next(item for item in exp8["models"] if item["model"] == "constant_airy")
    p = si_main["parameters"]
    density = exp8["equivalent_carrier_density"]
    add_table(doc, ["模型", "厚度/μm", "RMSE", "比较信息准则", "作用"], [
        ("常n Airy", f"{si_constant['parameters'][0]:.3f}", f"{si_constant['rmse']:.4f}", f"{si_constant['comparison_ic']:.0f}", "不能再现收敛包络"),
        ("双Drude双光束", f"{si_double['parameters'][0]:.3f}", f"{si_double['rmse']:.4f}", f"{si_double['comparison_ic']:.0f}", "色散正确但遗漏高阶项"),
        ("双Drude-Airy", f"{p[0]:.3f}", f"{si_main['rmse']:.4f}", f"{si_main['comparison_ic']:.0f}", "问题三主模型")
    ], [1800, 1500, 1500, 2100, 2129], font_size=8.0)
    add_figure(doc, FIGURES / "fig6-si-convergence.png", Cm(15.7), "硅片双角度实测光谱、常折射率Airy基线和动态双Drude-Airy模型对收敛包络的比较")
    add_caption(doc, "图 4  硅片条纹收敛包络的结构性修正")
    add_body(doc, f"动态 Drude-Airy 模型得到 d={p[0]:.6f} μm，双角度 RMSE 为 {si_main['rmse']:.5f}，比常 n Airy 降低 89.4%；相对动态双光束的比较信息准则差为 {exp8['comparisons']['drude_airy_delta_ic_vs_drude_double']:.0f}，说明高阶相干项不是由色散单独替代。五段连续留出平均平方损失降低 59.7%，各折均改善；训练厚度为 3.380–3.422 μm。三组全局搜索厚度为 3.375–3.415 μm，因此正文取三位小数 3.409 μm。")
    add_body(doc, f"最优等离子体波数为 {p[1]:.1f} 和 {p[2]:.1f} cm^-1，按单一电导有效质量 0.26m_e 换算得到 {density['epilayer_equivalent_carrier_density_cm3']:.2e} 和 {density['substrate_equivalent_carrier_density_cm3']:.2e} cm^-3。该数量级与低掺杂外延层/高掺杂衬底机制一致，但换算依赖有效质量且没有 Hall 标定，不能作为独立材料检测结果。")
    add_heading(doc, "7.3 SiC 多光束影响", 2)
    diag = exp4["diagnostics"][0]
    add_body(doc, f"SiC 的高阶往返因子中位数为 {diag['roundtrip_factor_median']:.5f}，95% 分位为 {diag['roundtrip_factor_p95']:.5f}；同参数 M2-M1 反射率差中位数约为 {diag['same_parameter_reflectance_difference_median']:.2e}，远小于残差 RMSE。M3 得到 eta=0.89，RIC 改善 32.94；完整 M2 的 RIC 改善 42.54，五段留出损失低约 2.3%。因此 SiC 中高阶项可检测，但厚度只从 7.433989 μm 修正为 7.434989 μm，实际影响可忽略。")
    add_figure(doc, FIGURES / "fig4-model-selection.png", Cm(15.7), "SiC与Si的部分相干系数及相对双光束模型的稳健信息准则变化")
    add_caption(doc, "图 5  SiC 与 Si 的多光束模型选择证据")
    add_heading(doc, "7.4 多光束判定规则", 2)
    add_table(doc, ["证据通道", "SiC", "Si", "解释"], [
        ("复杂度准则", "ΔRIC=-42.54", "ΔIC=-36354", "均支持 Airy；两者目标口径不同"),
        ("五段留出损失", "降低约2.3%", "降低约59.7%", "未见波段预测支持复杂模型"),
        ("收敛包络", "高波数段近稳定", "振幅0.677→0.007", "Si必须使用动态复折射率"),
        ("厚度结果", "7.434→7.435 μm", "3.409 μm", "Si旧常n结果作废")
    ], [2100, 1900, 1900, 3129], font_size=8.2)
    add_body(doc, "硅片修订后的结论不再依赖旧 RIC：动态复折射率先解释包络收敛，Airy 再解释高阶相干，平方误差、相关系数和连续留出同时支持该结构。色散与多光束必须分层消融，否则把常 n 模型的幅值缺陷交给稳健损失吸收，会得到相位近似正确但机制错误的曲线。")
    add_heading(doc, "7.5 连续波段留出的逐段证据", 2)
    holdout = {(item["sample"], item["model"]): item for item in exp6["results"]}
    hold_rows = []
    for fold_no in range(5):
        sic1 = holdout[("SiC", "double_beam")]["folds"][fold_no]
        sic2 = holdout[("SiC", "multibeam")]["folds"][fold_no]
        si_fold = exp8["five_contiguous_holdouts"][fold_no]
        band = f"{sic1['holdout_cm1'][0]:.0f}–{sic1['holdout_cm1'][1]:.0f}"
        hold_rows.append((band, f"{sic1['heldout_robust_loss']:.2e}", f"{sic2['heldout_robust_loss']:.2e}",
                          f"{si_fold['constant_airy']['loss']:.2e}", f"{si_fold['drude_airy']['loss']:.2e}"))
    add_table(doc, ["留出波段/cm^-1", "SiC-M1", "SiC-M2", "Si-常n", "Si-双Drude-Airy"], hold_rows,
              [1900, 1782, 1782, 1782, 1783], font_size=7.9)
    add_body(doc, "SiC 每折固定 EXP001 光学参数，只重估厚度和角度干扰项；Si 每折从其余四段重新搜索全部 Drude-Airy 物理参数。Si 的五折平均损失降低 59.7%，但最低波数段留出损失仍为 0.0426，说明自由载流子参数主要由低波数信息识别；这项失败边界保留在结论中。")

    add_heading(doc, "8 可靠性与敏感性分析", 1)
    validation_rows = [
        ("拟合波段", "7.428–7.440 μm", "稳定"), ("单角度", "7.401–7.461 μm", "存在 0.060 μm 角度差"),
        ("eps_inf±2%", "7.359–7.509 μm", "主要系统敏感源"), ("8 块删失", "7.428–7.437 μm", "jackknife SE=0.0079 μm"),
        ("3 个随机种子", "7.434–7.444 μm", "样本 SD=0.0052 μm"), ("合成恢复", "7.400→7.398 μm", "模型正确时误差 0.0020 μm")
    ]
    add_table(doc, ["验证项目", "厚度结果", "解释"], validation_rows, [2200, 2800, 4029])
    add_figure(doc, FIGURES / "fig3-sensitivity.png", Cm(15.7), "SiC厚度对拟合波段、单角度、介电常数扰动和异常点处理的敏感性")
    add_caption(doc, "图 6  SiC 厚度对关键设定的敏感性")
    add_body(doc, "残差的 lag-1 相关约 0.995，表明逐点误差并非独立；若直接按 10370 个拟合点计算标准误，将得到虚假精度。因此本文用连续波段留出、分块删失、随机种子与光学参数扰动描述内部稳健性。校正中心值 7.435 μm 在折射率锚点扰动下对应约 7.36–7.51 μm；这是敏感性包络，而非概率置信区间。")
    add_heading(doc, "8.1 最低验证矩阵", 2)
    add_table(doc, ["验证通道", "结果", "对主张的作用"], [
        ("合成恢复", "7.400→7.398 μm", "支持公式和实现一致"),
        ("极限退化", "层/衬底折射率相同时 M2-M1 最大差为0", "支持嵌套关系"),
        ("频段消融", "M1 7.428–7.440 μm", "支持中心值不由单一频段决定"),
        ("分块删失", "7.428–7.437 μm；SE 0.0079 μm", "支持内部重复性"),
        ("随机种子", "7.434–7.444 μm；SD 0.0052 μm", "支持厚度优化稳定"),
        ("折射率扰动", "7.359–7.509 μm", "界定主要系统敏感源"),
        ("连续留出", "SiC -2.3%；Si -59.7%", "支持物理结构的外推表现"),
        ("Si包络检验", "RMSE降低89.4%；相关系数约0.995", "关闭旧常n模型缺陷"),
        ("残差相关", "lag-1约0.995至1.000", "否定独立点误差区间")
    ], [2200, 3000, 3829], font_size=8.0)
    add_heading(doc, "8.2 失败案例与修复", 2)
    add_body(doc, "实现过程中记录了三类真实失败：局部细化曾越过参数上界；早期 M1 公式漏写一次往返透射系数；独立 M2 随机搜索曾漏掉 M1 邻域的更优解。对应修复分别是边界投影、严格振幅路径重推和 M1 暖启动。旧实验结果全部作废后重算，避免只改论文公式却沿用旧数值。")
    add_body(doc, "此外，初稿曾把稳健损失上的 BIC 型惩罚简称 BIC。由于 Huber 型目标并非高斯最大似然，现统一称 RIC。第二轮复核又发现稳健截断会把硅片低波数的大振幅真结构当作异常，产生“损失很小但曲线不收敛”的伪优解；问题三现改用全频段平方预测误差，并把包络、留出和物理参数数量级列为共同验收条件。")
    add_heading(doc, "8.3 误差来源分层", 2)
    add_table(doc, ["层级", "来源", "已观察量级", "结论影响"], [
        ("数值层", "随机搜索与局部细化", "种子SD 0.0052 μm", "小于光学常数敏感性"),
        ("采样层", "波段选择与块删失", "约0.01–0.02 μm", "中心值稳定"),
        ("几何层", "标称角度与界面平行度", "单角度差0.060 μm", "存在未解释系统结构"),
        ("材料层", "eps_inf与复折射率模型", "包络宽约0.150 μm", "当前主要系统敏感源"),
        ("模型层", "双光束/多光束端点", "SiC差0.001 μm", "对SiC工程影响很小"),
        ("真值层", "缺少SEM或标准片", "不可量化", "不能主张绝对准确度")
    ], [1200, 2500, 2200, 3129], font_size=8.0)
    add_body(doc, "误差分层说明“算法重复性好”与“测量准确度高”不是同一命题。当前数值优化的不稳定性已压到 0.01 μm 量级，但材料光学常数和几何偏差仍可能造成更大的系统位移；没有外部真值时，后两者不能由大样本点数抵消。")

    add_heading(doc, "9 模型评价", 1)
    add_heading(doc, "9.1 优点", 2)
    add_body(doc, "模型从可解释的相位公式出发，以全谱色散拟合纠正常折射率偏差；双角度共享厚度，避免分别拟合后再主观平均；M1、M2、M3 构成嵌套物理序列，使用一致的稳健目标和复杂度惩罚；所有数据、配置、种子和输出均登记，可复现从原始附件到论文数值的全过程。")
    add_heading(doc, "9.2 局限", 2)
    add_body(doc, "附件没有 SEM、椭偏、Hall 或标称厚度真值，无法检验绝对准确度。Si 的等效载流子浓度依赖 0.26m_e 单一有效质量，且阻尼参数在不同起点下比厚度更不稳定，因此只解释为光学等效量。模型尚未显式包含角度展宽、表面粗糙度与仪器线形；最低波数段被整体留出时预测仍较弱。")
    add_heading(doc, "9.3 可迁移改进", 2)
    add_body(doc, "若用于真实产线，可在本框架上增加三项校准：用标准厚度样片校准折射率和角度偏差；用仪器线形卷积替代经验慢变基线；用空间扫描建立厚度分布而非单值参数。若材料体系改变，只需替换介电函数与参数证据，M0 初值、嵌套反射模型和验证矩阵仍可复用。")
    add_heading(doc, "9.4 与相似研究的可复用边界", 2)
    add_table(doc, ["来源", "可复用内容", "本文处理"], [
        ("MacMillan等[2]", "频率相关介电函数与离轴全谱拟合", "复用物理骨架，参数独立约束"),
        ("Oishi/Yoshida等[3-4]", "Drude/MDF与外部测量验证范式", "复用验证思想；本题无外部真值并明确降格"),
        ("Yang等[5]", "动态折射率、FFT初值与多光束校正", "只复用算法模板，附件独立重算"),
        ("Li等[6]", "包络相位和最小二乘精修", "作为相位路线证据，不引用受限全文细节"),
        ("Xiang等[7]", "同构数据的Fresnel反演", "因13.30 μm冲突，仅作不可辨识反例")
    ], [2200, 3600, 3229], font_size=8.0)
    add_body(doc, "相似论文的价值主要在模型结构、参数数量级和验证方法，而不是提供可直接抄用的最终厚度。对同构数据已出现明显冲突的公开结果，最稳妥的复用方式是复用可核验推导和实验设计，再由当前附件、固定配置和完整代码独立生成数值。")

    add_heading(doc, "10 结论", 1)
    add_body(doc, "本文完成了从严格双光束公式、SiC 色散反演到多光束诊断的统一建模。问题二的双光束结果为 7.434 μm；问题三检出高阶项后校正为 7.435 μm，但实际厚度变化仅约 0.013%。硅片的收敛包络要求同时采用外延层—衬底双 Drude 色散和 Airy 高阶反射，得到有效厚度 3.409 μm。研究表明，视觉残差结构是模型验收证据，优化目标不能把题目所考察的真实机制自动降权。")
    add_table(doc, ["题目", "最终回答", "证据边界"], [
        ("Q1", "严格双光束相位—厚度模型与 Fresnel 振幅式", "色散显著时用全谱模型而非常n间距式"),
        ("Q2", "SiC双光束厚度 7.434 μm", "敏感性包络 7.36–7.51 μm；非置信区间"),
        ("Q3-Si", "存在多光束；动态Drude-Airy厚度 3.409 μm", "留出3.380–3.422 μm；无外部真值"),
        ("Q3-SiC", "多光束可检测；校正后 7.435 μm", "校正仅 +0.001 μm，工程影响很小")
    ], [1500, 4000, 3529], font_size=8.3)
    add_heading(doc, "10.1 决策性结论", 2)
    add_body(doc, "若目标是按题设“双光束”口径报告 SiC 厚度，应取 7.434 μm；若目标是给出本文物理模型中最完整的校正值，应取 7.435 μm。两者差异远小于折射率模型敏感性。对硅片，应采用动态双 Drude-Airy 模型并报告 3.409 μm；旧的常 n Airy 值不再作为正式结论。")
    add_body(doc, "因此，本文的主要贡献不是把小数位做得更长，而是建立了可审计的判断顺序：先确认条纹与厚度初值，再用色散模型纠偏，随后让复杂模型通过留出数据和物理量级共同赢得使用权，最后把随机稳定性、系统敏感性和绝对真值验证分别陈述。")

    add_heading(doc, "参考文献", 1)
    references = [
        "[1] 国家市场监督管理总局, 国家标准化管理委员会. GB/T 42905-2023 碳化硅外延层厚度的测试 红外反射法, 2023.",
        "[2] MacMillan M F, Henry A, Janzén E. Thickness determination of low doped SiC epi-films on highly doped SiC substrates. Journal of Electronic Materials, 1998. DOI:10.1007/s11664-998-0404-9.",
        "[3] Oishi S, Hijikata Y, Yaguchi H, et al. Simultaneous determination of carrier concentration, mobility, and thickness of SiC homoepilayers by infrared reflectance spectroscopy. JJAP, 2006. DOI:10.1143/JJAP.45.L1226.",
        "[4] Yoshida S, Hijikata Y, Yaguchi H. Nondestructive and contactless characterization method for spatial mapping of SiC epilayers using infrared reflectance spectroscopy. IntechOpen, 2012. DOI:10.5772/50749.",
        "[5] Yang S, Wang Z, Han X, et al. Accurate infrared interferometric thickness measurement of silicon carbide epitaxial layers using dynamic refractive index correction. Nondestructive Testing and Evaluation, 2026. DOI:10.1080/10589759.2026.2653119.",
        "[6] Li Z, Li J, Yang H, et al. Phase-resolved determination of SiC epitaxial layer thickness from FTIR reflectance interference spectra. Microelectronics Reliability, 2026. DOI:10.1016/j.microrel.2026.116263.",
        "[7] Xiang B, Lin Y, Zhang L, et al. Determination of silicon carbide epitaxial layer thickness based on Fresnel interference theory. Proceedings of SPIE, 2026. DOI:10.1117/12.3117133.",
        "[8] 张曌一, 何东升, 叶沁州, 等. 基于Drude-Lorentz模型与红外反射光谱干涉条纹的碳化硅外延层厚度反演方法. 自动化与信息工程, 2026. DOI:10.12475/aie.20260203.",
        "[9] Tang X, Zhang Y, Li Z, et al. Thickness determination of 4H-SiC epitaxial films by infrared reflectance. EDSSC, 2009. DOI:10.1109/EDSSC.2009.5394259.",
        "[10] Li Z Y, Sun J W, Zhang Y M, et al. Methods for thickness determination of SiC homoepilayers by using infrared reflectance spectroscopy. Chinese Physics Letters, 2010. DOI:10.1088/0256-307X/27/6/068103."
    ]
    for text in references:
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.74); p.paragraph_format.first_line_indent = Cm(-0.74)
        p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text); set_run_font(r, "宋体", 9)

    add_code_appendix(doc)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build_docx()
