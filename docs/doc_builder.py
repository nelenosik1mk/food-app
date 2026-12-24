"""Пишет один и тот же документ в Word и в HTML (для PDF и проверки страниц)."""

import html
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ALIGN = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
         "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
# Части текста: **жирный**, [ЗАПОЛНИТЬ…] выделяем жёлтым
PARTS = re.compile(r"(\*\*.+?\*\*|\[ЗАПОЛНИТЬ[^\]]*\])")
CSS = """@page{size:A4;margin:2cm 1.5cm 2cm 3cm;@bottom-center{content:counter(page);font:12pt 'Times New Roman'}}
@page:first{@bottom-center{content:none}}
body{font:12pt/1.5 'Times New Roman';margin:0} p{margin:0;text-align:justify;text-indent:1.25cm}
p.left,p.center,p.right,p.li,p.toc{text-indent:0} p.left{text-align:left} p.center{text-align:center} p.right{text-align:right}
p.li{padding-left:1.25cm;text-indent:-.6cm} h1,h2{font-size:12pt;margin:0 0 6pt;break-after:avoid} h1{text-align:center} h2{margin-top:10pt}
table{border-collapse:collapse;width:100%;margin:0 0 8pt;line-height:1.15} td,th{border:.5pt solid #000;padding:2pt 4pt;text-align:left;vertical-align:top}
tr{break-inside:avoid} pre{font:9pt/1.15 'Courier New';margin:4pt 0 8pt;white-space:pre-wrap} mark{background:#ff0}
.fig{text-align:center;break-inside:avoid;margin:6pt 0} .cap{break-after:avoid;margin-top:6pt}
p.toc{display:flex} p.toc i{flex:1;border-bottom:1pt dotted #000;margin:0 3pt 5pt} math{font-size:13pt}"""


class Builder:
    def __init__(self, sources, pages):
        self.sources, self.pages = sources, pages
        self.order, self.headings, self.html = [], [], []
        self.figures = self.tables = 0
        self.doc = Document()
        self.set_page()

    def set_page(self):
        section = self.doc.sections[0]
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin, section.right_margin = Cm(3), Cm(1.5)
        section.top_margin = section.bottom_margin = Cm(2)
        section.different_first_page_header_footer = True  # титул без номера
        footer = section.footer.paragraphs[0]
        footer.alignment = ALIGN["center"]
        self.field(footer, "PAGE", "2")
        for name in ["Normal", "Heading 1", "Heading 2"]:
            style = self.doc.styles[name]
            style.font.name, style.font.size = "Times New Roman", Pt(12)
            style.font.color.rgb = RGBColor(0, 0, 0)
            fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
            for key in list(fonts.attrib):  # шрифты темы мешают Times New Roman
                if "Theme" in key:
                    del fonts.attrib[key]
            for key in ["w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"]:
                fonts.set(qn(key), "Times New Roman")
            style.paragraph_format.line_spacing = 1.5
            style.paragraph_format.space_before = Pt(10 if name == "Heading 2" else 0)
            style.paragraph_format.space_after = Pt(0 if name == "Normal" else 6)
        self.doc.styles["Heading 1"].paragraph_format.alignment = ALIGN["center"]
        for name in ["Heading 1", "Heading 2"]:
            self.doc.styles[name].font.bold = True

    @staticmethod
    def field(paragraph, code, shown):
        for kind, text in [("begin", None), (None, code), ("separate", None), ("shown", shown), ("end", None)]:
            run = paragraph.add_run()
            if kind == "shown":
                run.text = text
            elif kind is None:
                element = OxmlElement("w:instrText")
                element.set(qn("xml:space"), "preserve")
                element.text = text
                run._r.append(element)
            else:
                element = OxmlElement("w:fldChar")
                element.set(qn("w:fldCharType"), kind)
                run._r.append(element)

    def cite(self, text):
        """{who} → [номер]. Номера идут по порядку появления в тексте."""
        def number(match):
            key = match[1]
            if key not in self.sources:
                raise KeyError(f"Нет источника {key}")
            if key not in self.order:
                self.order.append(key)
            return f"[{self.order.index(key) + 1}]"
        text = re.sub(r"\{(\w+)\}", number, text)
        # Неразрывный пробел: «77,9 %» и «k = 9» не разорвутся между строками
        return re.sub(r"(?<=\d) (?=%|г\b|из \d)", "\u00a0", text).replace("k = ", "k\u00a0=\u00a0")

    def fill(self, paragraph, text, size=None):
        """Добавляет текст в абзац Word и возвращает его HTML."""
        result = ""
        for part in PARTS.split(text):
            if not part:
                continue
            bold, mark = part.startswith("**"), part.startswith("[ЗАПОЛНИТЬ")
            clean = part.strip("*") if bold else part
            run = paragraph.add_run(clean)
            run.bold = bold or None
            if size:
                run.font.size = Pt(size)
            if mark:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            safe = html.escape(clean)
            result += f"<b>{safe}</b>" if bold else f"<mark>{safe}</mark>" if mark else safe
        return result

    def text(self, text, align="justify", keep=False):
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = ALIGN[align]
        paragraph.paragraph_format.keep_with_next = keep
        if align == "justify":
            paragraph.paragraph_format.first_line_indent = Cm(1.25)
        body = self.fill(paragraph, self.cite(text))
        self.html.append(f'<p class="{align}{" cap" if keep else ""}">{body or "&nbsp;"}</p>')

    def items(self, rows, numbered=False, align="justify"):
        for number, row in enumerate(rows, start=1):
            paragraph = self.doc.add_paragraph()
            paragraph.alignment = ALIGN[align]
            paragraph.paragraph_format.left_indent = Cm(1.25)
            paragraph.paragraph_format.first_line_indent = Cm(-0.6)
            sign = f"{number}. " if numbered else "– "
            self.html.append(f'<p class="li" style="text-align:{align}">{self.fill(paragraph, sign + self.cite(row))}</p>')

    def heading(self, text, level=1, new_page=False):
        paragraph = self.doc.add_heading(text, level)
        paragraph.paragraph_format.page_break_before = new_page
        self.headings.append((text, level))
        style = ' style="break-before:page"' if new_page else ""
        self.html.append(f"<h{level}{style}>{html.escape(text)}</h{level}>")

    def page_break(self):
        self.doc.add_page_break()
        self.html.append('<div style="break-after:page"></div>')

    def table(self, caption, rows, widths, size=10):
        if caption:
            self.tables += 1
            self.text(f"Таблица {self.tables} – {caption}", "left", keep=True)
        table = self.doc.add_table(len(rows), len(rows[0]))
        table.style, table.alignment, table.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
        result = "<table>"
        for number, row in enumerate(rows):
            properties = table.rows[number]._tr.get_or_add_trPr()
            properties.append(OxmlElement("w:cantSplit"))
            if number == 0:
                properties.append(OxmlElement("w:tblHeader"))
            tag = "th" if number == 0 else "td"
            result += "<thead><tr>" if number == 0 else "<tr>"
            for column, value in enumerate(row):
                cell = table.cell(number, column)
                cell.width = Cm(widths[column])
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.line_spacing = 1.15
                value = self.cite(str(value))
                body = self.fill(paragraph, f"**{value}**" if number == 0 else value, size)
                result += f'<{tag} style="width:{widths[column]}cm;font-size:{size}pt">{body}</{tag}>'
            result += "</tr></thead>" if number == 0 else "</tr>"
        self.html.append(result + "</table>")
        self.doc.add_paragraph().paragraph_format.line_spacing = 0.6

    def figure(self, paths, caption, width, number=None):
        if number is None:
            self.figures += 1
            number = self.figures
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = ALIGN["center"]
        paragraph.paragraph_format.keep_with_next = True
        images = ""
        for path in paths:
            paragraph.add_run().add_picture(str(path), width=Cm(width))
            paragraph.add_run(" ")
            images += f'<img src="file://{path}" style="width:{width}cm"> '
        title = self.doc.add_paragraph()
        title.alignment = ALIGN["center"]
        body = self.fill(title, f"Рисунок {number} – {caption}")
        self.html.append(f'<div class="fig">{images}<p class="center">{body}</p></div>')

    def code(self, text):
        for line in text.rstrip().split("\n"):
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(line)
            run.font.name, run.font.size = "Courier New", Pt(9)
        self.html.append(f"<pre>{html.escape(text.rstrip())}</pre>")

    def distance_formula(self):
        """Формула расстояния настоящей формулой Word."""
        def run(text):
            return f"<m:r><m:t>{text}</m:t></m:r>"
        def sub(base, index):
            return f"<m:sSub><m:e>{run(base)}</m:e><m:sub>{run(index)}</m:sub></m:sSub>"
        xml = (f'<m:oMathPara {nsdecls("m", "w")}><m:oMath>{run("d(a, b) = ")}<m:rad><m:radPr><m:degHide m:val="1"/>'
               f'</m:radPr><m:deg/><m:e><m:nary><m:naryPr><m:chr m:val="∑"/></m:naryPr><m:sub>{run("i=1")}</m:sub>'
               f'<m:sup>{run("n")}</m:sup><m:e><m:sSup><m:e>{run("(")}{sub("a", "i")}{run(" − ")}{sub("b", "i")}{run(")")}</m:e>'
               f'<m:sup>{run("2")}</m:sup></m:sSup></m:e></m:nary></m:e></m:rad></m:oMath></m:oMathPara>')
        self.doc.add_paragraph()._p.append(parse_xml(xml))
        self.html.append('<p class="center"><math><mi>d</mi><mo>(</mo><mi>a</mi><mo>,</mo><mi>b</mi><mo>)</mo><mo>=</mo>'
                         '<msqrt><munderover><mo>∑</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>n</mi></munderover>'
                         '<msup><mrow><mo>(</mo><msub><mi>a</mi><mi>i</mi></msub><mo>−</mo><msub><mi>b</mi><mi>i</mi></msub>'
                         '<mo>)</mo></mrow><mn>2</mn></msup></msqrt></math></p>')

    def contents(self, headings):
        """Оглавление: поле Word с уже подставленными номерами страниц."""
        for number, (text, level) in enumerate(headings):
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(0.75 * (level - 1))
            paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            page = self.pages.get(text, "")
            if number == 0:
                for kind in ["begin", "code", "separate"]:
                    run = paragraph.add_run()
                    element = OxmlElement("w:instrText" if kind == "code" else "w:fldChar")
                    if kind == "code":
                        element.text = 'TOC \\o "1-2" \\h \\z \\u'
                    else:
                        element.set(qn("w:fldCharType"), kind)
                    run._r.append(element)
            paragraph.add_run(f"{text}\t{page}")
            if number == len(headings) - 1:
                element = OxmlElement("w:fldChar")
                element.set(qn("w:fldCharType"), "end")
                paragraph.add_run()._r.append(element)
            self.html.append(f'<p class="toc" style="padding-left:{0.75 * (level - 1)}cm">{html.escape(text)}<i></i>{page}</p>')

    def page_html(self):
        return f'<!doctype html><html lang="ru"><meta charset="utf-8"><style>{CSS}</style><body>{"".join(self.html)}'
