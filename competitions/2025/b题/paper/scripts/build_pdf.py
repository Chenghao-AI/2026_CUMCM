from __future__ import annotations

from html import escape
from io import BytesIO
from pathlib import Path
import re

from docx import Document
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, Image, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle, XPreformatted


PROJECT = Path(__file__).resolve().parents[2]
DOCX_PATH = PROJECT / "paper" / "2025年B题-碳化硅外延层厚度的确定.docx"
PDF_PATH = PROJECT / "paper" / "2025年B题-碳化硅外延层厚度的确定.pdf"
IMAGE_DIR = PROJECT / "paper" / "qa" / "pdf-images"


def register_fonts():
    pdfmetrics.registerFont(TTFont("YaHei", r"C:\Windows\Fonts\msyh.ttc"))
    pdfmetrics.registerFont(TTFont("YaHeiBold", r"C:\Windows\Fonts\msyhbd.ttc"))


def iter_blocks(document):
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield DocxParagraph(child, document)
        elif isinstance(child, CT_Tbl):
            yield DocxTable(child, document)


def page_furniture(canvas, doc):
    canvas.saveState()
    canvas.setFont("YaHei", 8)
    canvas.setFillColor(colors.HexColor("#667788"))
    if doc.page > 1:
        canvas.drawCentredString(A4[0] / 2, A4[1] - 1.35 * cm, "2025 年 B 题  |  碳化硅外延层厚度的确定")
        canvas.setStrokeColor(colors.HexColor("#D9E1E7")); canvas.setLineWidth(0.5)
        canvas.line(2.54 * cm, A4[1] - 1.55 * cm, A4[0] - 2.54 * cm, A4[1] - 1.55 * cm)
    canvas.drawCentredString(A4[0] / 2, 1.25 * cm, f"第 {doc.page} 页")
    canvas.restoreState()


def styles():
    return {
        "body": ParagraphStyle("body", fontName="YaHei", fontSize=9.6, leading=15.2,
                               textColor=colors.black, alignment=TA_LEFT,
                               firstLineIndent=19, spaceAfter=6),
        "plain": ParagraphStyle("plain", fontName="YaHei", fontSize=9.6, leading=15.2,
                                textColor=colors.black, alignment=TA_LEFT, spaceAfter=6),
        "title": ParagraphStyle("title", fontName="YaHeiBold", fontSize=22, leading=30,
                                textColor=colors.HexColor("#18324A"), alignment=TA_CENTER,
                                spaceBefore=16, spaceAfter=10),
        "subtitle": ParagraphStyle("subtitle", fontName="YaHei", fontSize=11, leading=18,
                                   textColor=colors.HexColor("#52606D"), alignment=TA_CENTER,
                                   spaceAfter=18),
        "h1": ParagraphStyle("h1", fontName="YaHeiBold", fontSize=15, leading=22,
                             textColor=colors.HexColor("#18324A"), spaceBefore=14, spaceAfter=7,
                             keepWithNext=True),
        "h2": ParagraphStyle("h2", fontName="YaHeiBold", fontSize=12, leading=18,
                             textColor=colors.HexColor("#1F4D78"), spaceBefore=10, spaceAfter=5,
                             keepWithNext=True),
        "h3": ParagraphStyle("h3", fontName="YaHeiBold", fontSize=10.5, leading=16,
                             textColor=colors.HexColor("#1F4D78"), spaceBefore=7, spaceAfter=4,
                             keepWithNext=True),
        "formula": ParagraphStyle("formula", fontName="YaHei", fontSize=10.2, leading=17,
                                  alignment=TA_CENTER, spaceBefore=3, spaceAfter=5),
        "caption": ParagraphStyle("caption", fontName="YaHei", fontSize=8.5, leading=13,
                                  textColor=colors.HexColor("#4A5560"), alignment=TA_CENTER,
                                  spaceBefore=2, spaceAfter=7),
        "reference": ParagraphStyle("reference", fontName="YaHei", fontSize=8.3, leading=13,
                                    leftIndent=18, firstLineIndent=-18, spaceAfter=3),
        "code": ParagraphStyle("code", fontName="YaHei", fontSize=5.2, leading=6.4,
                               textColor=colors.HexColor("#17212B"), leftIndent=0,
                               rightIndent=0, spaceBefore=0, spaceAfter=2),
    }


def wrap_code_text(text, width=108):
    output = []
    for line in text.splitlines():
        if not line:
            output.append("")
            continue
        while len(line) > width:
            output.append(line[:width])
            line = "      " + line[width:]
        output.append(line)
    return "\n".join(output)


def extract_images(paragraph, document, counter):
    output = []
    for blip in paragraph._p.xpath(".//a:blip"):
        rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if not rid:
            continue
        part = document.part.related_parts[rid]
        path = IMAGE_DIR / f"embedded-{counter:02d}.{part.content_type.split('/')[-1]}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(part.blob)
        img = Image(str(path))
        max_w, max_h = 15.7 * cm, 10.0 * cm
        scale = min(max_w / img.imageWidth, max_h / img.imageHeight)
        img.drawWidth = img.imageWidth * scale; img.drawHeight = img.imageHeight * scale
        img.hAlign = "CENTER"
        output.append(img)
        counter += 1
    return output, counter


def table_flowable(table, style_map):
    data = []
    for row in table.rows:
        formatted = []
        for cell in row.cells:
            value = cell.text
            if re.fullmatch(r"[0-9a-fA-F]{64}", value):
                value = " ".join(value[i:i + 8] for i in range(0, 64, 8))
            formatted.append(Paragraph(escape(value).replace("\n", "<br/>"),
                               ParagraphStyle("cell", parent=style_map["plain"], fontSize=8.1,
                                              leading=12, spaceAfter=0, alignment=TA_LEFT)))
        data.append(formatted)
    cols = len(data[0])
    if cols == 3:
        widths = [3.0 * cm, 6.0 * cm, 6.7 * cm]
    elif cols == 4:
        widths = [3.1 * cm, 4.1 * cm, 4.25 * cm, 4.25 * cm]
    else:
        widths = [15.7 * cm / cols] * cols
    flow = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EEF5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#18324A")),
        ("FONTNAME", (0, 0), (-1, 0), "YaHeiBold"),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#AEB9C3")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return flow


def build():
    register_fonts()
    source = Document(DOCX_PATH)
    sm = styles()
    story = []
    image_counter = 1
    text_index = 0
    in_references = False
    for block in iter_blocks(source):
        if isinstance(block, DocxTable):
            story.append(table_flowable(block, sm)); story.append(Spacer(1, 5))
            continue
        images, image_counter = extract_images(block, source, image_counter)
        if images:
            story.extend(images)
            continue
        text = block.text.strip()
        if not text:
            continue
        style_name = block.style.name if block.style else "Normal"
        if text_index == 0:
            style = sm["title"]
        elif text_index == 1:
            style = sm["subtitle"]
        elif style_name == "Heading 1":
            style = sm["h1"]
            if text != "摘要": story.append(PageBreak())
            if text == "参考文献": in_references = True
            elif text.startswith("附录"): in_references = False
        elif style_name == "Heading 2": style = sm["h2"]
        elif style_name == "Heading 3": style = sm["h3"]
        elif text.startswith("图 "): style = sm["caption"]
        elif text.startswith("[") and in_references: style = sm["reference"]
        elif block.alignment == 1: style = sm["formula"]
        elif style_name == "Code":
            story.append(XPreformatted(escape(wrap_code_text(text)), sm["code"]))
            text_index += 1
            continue
        elif text.startswith("关键词："): style = sm["plain"]
        else: style = sm["body"]
        story.append(Paragraph(escape(text), style))
        text_index += 1

    doc = BaseDocTemplate(str(PDF_PATH), pagesize=A4, leftMargin=2.54*cm, rightMargin=2.54*cm,
                          topMargin=2.0*cm, bottomMargin=1.8*cm,
                          title="碳化硅外延层厚度的确定", author="")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id="paper", frames=[frame], onPage=page_furniture))
    doc.build(story)
    print(PDF_PATH)


if __name__ == "__main__":
    build()
