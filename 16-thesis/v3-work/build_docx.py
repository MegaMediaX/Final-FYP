#!/usr/bin/env python3
"""Build a laid-out Word thesis from THESIS.md.

Usage:
    python build_docx.py INPUT.md OUTPUT.docx [--pdf OUTPUT.pdf] [--header TEXT]

Needs python-docx and markdown-it-py (15-mold-v3/.venv) and LibreOffice.
LibreOffice (headless, through /usr/bin/python3 + uno) is used only to find
page numbers, which are written into the contents and figure/table lists.
"""
import argparse
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SYSTEM_PYTHON = "/usr/bin/python3"
UNO_FLAG = "--uno-pages"


# ---------------------------------------------------------------- UNO helper
def uno_pages(docx_path: str, json_path: str) -> None:
    """Runs under the system Python: map each bookmark to its physical page."""
    import uno
    from com.sun.star.beans import PropertyValue

    def prop(name, value):
        p = PropertyValue()
        p.Name, p.Value = name, value
        return p

    with tempfile.TemporaryDirectory() as profile:
        pipe = f"thesis{int(time.time() * 1000)}"
        proc = subprocess.Popen(
            ["soffice", "--headless", "--norestore",
             f"-env:UserInstallation={Path(profile).as_uri()}",
             f"--accept=pipe,name={pipe};urp;"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext(
                "com.sun.star.bridge.UnoUrlResolver", local)
            for attempt in range(120):
                try:
                    ctx = resolver.resolve(
                        f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                    break
                except Exception:
                    if attempt == 119:
                        raise
                    time.sleep(0.25)
            desktop = ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", ctx)
            doc = desktop.loadComponentFromURL(
                Path(docx_path).resolve().as_uri(), "_blank", 0,
                (prop("Hidden", True),))
            cursor = doc.getCurrentController().getViewCursor()
            cursor.jumpToLastPage()  # forces full layout
            marks = doc.getBookmarks()
            pages = {}
            for name in marks.getElementNames():
                cursor.gotoRange(marks.getByName(name).getAnchor().getStart(), False)
                pages[name] = cursor.getPage()
            doc.close(True)
            Path(json_path).write_text(json.dumps(pages))
            try:
                desktop.terminate()
            except Exception:
                pass
        finally:
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()


if len(sys.argv) == 4 and sys.argv[1] == UNO_FLAG:
    uno_pages(sys.argv[2], sys.argv[3])
    sys.exit(0)

from docx import Document  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.style import WD_STYLE_TYPE  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402
from markdown_it import MarkdownIt  # noqa: E402
from markdown_it.token import Token  # noqa: E402
from PIL import Image  # noqa: E402

BODY_FONT = "Times New Roman"
MONO_FONT = "Courier New"
TEXT_WIDTH_CM = 15.5  # A4 minus 3.0 cm left and 2.5 cm right
MAX_IMAGE_HEIGHT_CM = 18.0
ROTATED_HEIGHT_CM = 21.0
# Figures whose caption matches this are turned sideways onto the full page.
SIDEWAYS_RE = re.compile(r"schematic", re.I)
GENERATED = {"table of contents": "toc", "list of figures": "lof", "list of tables": "lot"}
CAPTION_RE = re.compile(r"^(Figure|Table)\s+(\d+[a-z]?)\.")
ZWSP = "\u200b"


# ---------------------------------------------------------------- XML helpers
def el(tag, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(qn("w:" + key), str(value))
    return node


def fixed_layout(table):
    """Fixed column widths; tblLayout must sit in schema order for Word."""
    table._tbl.tblPr.insert_element_before(
        el("w:tblLayout", type="fixed"), "w:tblCellMar", "w:tblLook",
        "w:tblCaption", "w:tblDescription", "w:tblPrChange")


def add_field_run(paragraph, kind=None, instr=None, text=None):
    run = paragraph.add_run()
    if kind:
        run._r.append(el("w:fldChar", fldCharType=kind))
    elif instr:
        node = el("w:instrText")
        node.set(qn("xml:space"), "preserve")
        node.text = instr
        run._r.append(node)
    elif text is not None:
        run.text = text
    return run


def add_bookmark(paragraph, name, number):
    paragraph._p.insert(1 if paragraph._p.pPr is not None else 0,
                        el("w:bookmarkStart", id=number, name=name))
    paragraph._p.append(el("w:bookmarkEnd", id=number))


def breakable(text):
    """Let long paths and identifiers wrap instead of stretching columns."""
    def split(match):
        return re.sub(r"([/_])(?=.)", r"\1" + ZWSP, match.group(0))
    return re.sub(r"\S{18,}", split, text)


# ---------------------------------------------------------------- styles
def set_font(style, name, size=None, bold=None, italic=None):
    style.font.name = name
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    for attr in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        fonts.attrib.pop(qn("w:" + attr), None)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn("w:" + attr), name)
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)


def get_style(doc, name, base="Normal"):
    try:
        return doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles[base]
        return style


def spacing(style, before=0, after=6, line=1.5):
    fmt = style.paragraph_format
    fmt.space_before, fmt.space_after, fmt.line_spacing = Pt(before), Pt(after), line


def setup_styles(doc):
    set_font(doc.styles["Normal"], BODY_FONT, 12)
    spacing(doc.styles["Normal"])
    doc.styles["Normal"].paragraph_format.widow_control = True
    for name, size, before, after, italic in (
            ("Heading 1", 16, 0, 18, False), ("Heading 2", 14, 12, 6, False),
            ("Heading 3", 12, 10, 4, True)):
        style = doc.styles[name]
        set_font(style, BODY_FONT, size, True, italic)
        spacing(style, before, after, 1.15)
        style.paragraph_format.keep_with_next = True
    doc.styles["Heading 1"].paragraph_format.page_break_before = True
    front = get_style(doc, "Front Heading")  # not listed in the contents
    set_font(front, BODY_FONT, 16, True)
    spacing(front, 0, 18, 1.15)
    front.paragraph_format.page_break_before = True
    for name in ("Table Caption", "Figure Caption"):
        style = get_style(doc, name)
        set_font(style, BODY_FONT, 10.5)
        spacing(style, 6, 6, 1.0)
    doc.styles["Table Caption"].paragraph_format.keep_with_next = True
    doc.styles["Figure Caption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cell = get_style(doc, "Table Text")
    set_font(cell, BODY_FONT, 10)
    spacing(cell, 1, 1, 1.0)
    code = get_style(doc, "Code Block")
    set_font(code, MONO_FONT, 9)
    spacing(code, 0, 0, 1.0)
    ppr = code.element.get_or_add_pPr()
    border = el("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        border.append(el("w:" + side, val="single", sz=4, space=4, color="999999"))
    ppr.insert(0, border)
    ppr.insert(1, el("w:shd", val="clear", fill="F2F2F2"))
    for level, indent in ((1, 0.0), (2, 0.6), (3, 1.2)):
        style = get_style(doc, f"toc {level}")
        set_font(style, BODY_FONT, 12 if level == 1 else 11, level == 1)
        spacing(style, 4 if level == 1 else 0, 0, 1.15)
        style.paragraph_format.left_indent = Cm(indent)
        style.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), 2, 1)
    figures = get_style(doc, "table of figures")
    set_font(figures, BODY_FONT, 11)
    spacing(figures, 0, 4, 1.15)
    fmt = figures.paragraph_format
    fmt.left_indent, fmt.first_line_indent, fmt.right_indent = Cm(2.0), Cm(-2.0), Cm(1.0)
    fmt.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), 2, 1)
    for name in ("List Bullet", "List Bullet 2", "List Bullet 3",
                 "List Number", "List Number 2", "List Number 3"):
        spacing(doc.styles[name], 0, 3, 1.5)


# ---------------------------------------------------------------- inline text
def add_inline(paragraph, token, in_table=False, bold=False):
    state = {"b": bold, "i": False}
    link = None
    for child in token.children or []:
        kind = child.type
        if kind in ("strong_open", "strong_close"):
            state["b"] = kind == "strong_open" or bold
        elif kind in ("em_open", "em_close"):
            state["i"] = kind == "em_open"
        elif kind == "link_open":
            link = child.attrGet("href")
        elif kind == "link_close":
            link = None
        elif kind in ("softbreak", "hardbreak"):
            if kind == "hardbreak":
                paragraph.add_run().add_break()
            else:
                paragraph.add_run(" ")
        elif kind in ("text", "code_inline", "html_inline"):
            text = child.content
            if not text:
                continue
            if in_table or kind == "code_inline":
                text = breakable(text)
            run = paragraph.add_run(text)
            run.bold, run.italic = state["b"] or None, state["i"] or None
            if kind == "code_inline":
                run.font.name = MONO_FONT
                run.font.size = Pt(8.5 if in_table else 10.5)
            if link:
                run.font.underline = True


def plain(token):
    return "".join(c.content if c.type in ("text", "code_inline") else
                   " " if c.type == "softbreak" else ""
                   for c in token.children or [])


# ---------------------------------------------------------------- builder
class Builder:
    def __init__(self, source: Path, header: str):
        self.source = source
        text = source.read_text(encoding="utf-8")
        self.meta = {}
        match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if match:
            for line in match.group(1).splitlines():
                key, _, value = line.partition(":")
                self.meta[key.strip()] = value.strip().strip('"')
            text = text[match.end():]
        self.tokens = MarkdownIt("commonmark").enable("table").parse(text)
        self.header = header
        self.doc = Document()
        setup_styles(self.doc)
        self.entries = {"toc": [], "lof": [], "lot": []}  # (level, text, mark)
        self.anchors = {}  # list name -> placeholder paragraph
        self.mark_no = 0
        self.body_started = False
        self.in_abbreviations = False
        self.first_body_mark = None
        self.warnings = []

    def mark(self, paragraph, listing, level, text):
        self.mark_no += 1
        name = f"_Toc{self.mark_no:06d}"
        add_bookmark(paragraph, name, self.mark_no)
        self.entries[listing].append((level, text, name))
        return name

    # -- page setup
    def page_setup(self, section):
        section.page_height, section.page_width = Cm(29.7), Cm(21.0)
        section.left_margin, section.right_margin = Cm(3.0), Cm(2.5)
        section.top_margin = section.bottom_margin = Cm(2.5)
        section.header_distance = section.footer_distance = Cm(1.25)

    def decorate(self, section, number_format):
        section._sectPr.insert_element_before(
            el("w:pgNumType", fmt=number_format, start=1), "w:cols", "w:formProt",
            "w:vAlign", "w:noEndnote", "w:titlePg", "w:textDirection", "w:bidi",
            "w:rtlGutter", "w:docGrid", "w:printerSettings", "w:sectPrChange")
        section.header.is_linked_to_previous = False
        section.footer.is_linked_to_previous = False
        head = section.header.paragraphs[0]
        head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = head.add_run(self.header)
        run.italic, run.font.size = True, Pt(9)
        foot = section.footer.paragraphs[0]
        foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field_run(foot, "begin")
        add_field_run(foot, instr=" PAGE ")
        add_field_run(foot, "separate")
        add_field_run(foot, text="1")
        add_field_run(foot, "end")

    def new_section(self, number_format):
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.different_first_page_header_footer = False
        for node in section._sectPr.findall(qn("w:pgNumType")):
            section._sectPr.remove(node)
        self.decorate(section, number_format)

    # -- title page
    def title_page(self, blocks):
        def centred(text="", size=12, bold=False, before=0, after=10, italic=False):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(before)
            p.paragraph_format.space_after = Pt(after)
            p.paragraph_format.line_spacing = 1.15
            if text:
                run = p.add_run(text)
                run.font.size, run.bold, run.italic = Pt(size), bold, italic
            return p

        title = self.meta.get("title", "").replace("*", "")
        subtitle = self.meta.get("subtitle", "Final Year Project Report")
        first = True
        for token in blocks:
            if token.type != "inline":
                continue
            text = plain(token)
            if first:
                p = centred(before=36, after=24)
                add_inline(p, token)
                for run in p.runs:
                    run.font.size, run.bold = Pt(20), True
                centred(subtitle, 14, after=48)
                first = False
            elif text == "Final Year Project report":
                continue
            elif text.startswith("Status of this document"):
                p = centred(before=30)
                add_inline(p, token)
                for run in p.runs:
                    run.font.size = Pt(10)
            else:
                add_inline(centred(after=12), token)
        if first:
            centred(title, 20, True, 36, 24)
            centred(subtitle, 14, after=48)

    # -- blocks
    def figure(self, token):
        image = token.children[0]
        path = (self.source.parent / image.attrGet("src")).resolve()
        caption = plain(image)
        sideways = bool(SIDEWAYS_RE.search(caption))
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(8)
        if path.is_file():
            source, max_height = str(path), MAX_IMAGE_HEIGHT_CM
            with Image.open(path) as bitmap:
                if sideways and bitmap.width > bitmap.height:
                    source, max_height = io.BytesIO(), ROTATED_HEIGHT_CM
                    bitmap.transpose(Image.Transpose.ROTATE_90).save(source, "PNG")
                    source.seek(0)
            picture = p.add_run().add_picture(source)
            scale = min(Cm(TEXT_WIDTH_CM) / picture.width,
                        Cm(max_height) / picture.height, 1.6)
            picture.width = int(picture.width * scale)
            picture.height = int(picture.height * scale)
        else:
            self.warnings.append(f"missing image: {path}")
            p.add_run(f"[missing image: {image.attrGet('src')}]")
        cap = self.doc.add_paragraph(style="Figure Caption")
        match = CAPTION_RE.match(caption)
        if match:
            cap.add_run(match.group(0)).bold = True
            rest = list(image.children or [])
            if rest and rest[0].content.startswith(match.group(0)):
                head = Token("text", "", 0)
                head.content = rest[0].content[len(match.group(0)):]
                rest[0] = head
            body = Token("inline", "", 0)
            body.children = rest
            add_inline(cap, body)
            self.mark(cap, "lof", 1, caption.split(". ", 2)[0] + ". " +
                      short_caption(caption[match.end():]))
        else:
            add_inline(cap, image)

    def table(self, rows):
        columns = len(rows[0])
        table = self.doc.add_table(rows=len(rows), cols=columns)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = column_widths([[plain(c) for c in row] for row in rows])
        size = Pt(9) if columns >= 5 else Pt(10)
        for grid, width in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            grid.set(qn("w:w"), str(int(width * 567)))
        fixed_layout(table)
        for i, row in enumerate(rows):
            tr = table.rows[i]._tr
            trpr = tr.get_or_add_trPr()
            if sum(len(plain(c)) for c in row) < 600:
                trpr.append(el("w:cantSplit"))
            if i == 0:
                trpr.append(el("w:tblHeader"))
            for j, token in enumerate(row):
                cell = table.rows[i].cells[j]
                cell.width = Cm(widths[j])
                p = cell.paragraphs[0]
                p.style = "Table Text"
                if i == 0:
                    p.paragraph_format.keep_with_next = True
                add_inline(p, token, in_table=True, bold=i == 0)
                for run in p.runs:
                    if run.font.size is None:
                        run.font.size = size
                if i == 0:
                    cell._tc.get_or_add_tcPr().append(
                        el("w:shd", val="clear", fill="D9E2F3"))
        gap = self.doc.add_paragraph(style="Table Text")
        gap.paragraph_format.space_after = Pt(6)

    def new_list_number(self, style_name):
        """A fresh numbering instance so each ordered list restarts at 1."""
        numbering = self.doc.part.numbering_part.element
        num_id = self.doc.styles[style_name].element.pPr.numPr.numId.val
        abstract = numbering.num_having_numId(num_id).abstractNumId.val
        num = numbering.add_num(abstract)
        num.add_lvlOverride(ilvl=0).add_startOverride(1)
        return num.numId

    def heading(self, level, token):
        text = plain(token)
        key = GENERATED.get(text.strip().lower())
        if level == 1 and key:
            p = self.doc.add_paragraph(text, style="Front Heading")
            self.anchors[key] = self.doc.add_paragraph()
            return True  # skip the hand-written list that follows
        starts_body = level == 1 and not self.body_started and re.match(r"1\s", text)
        if starts_body:
            self.new_section("decimal")
            self.body_started = True
        if level == 1:
            self.in_abbreviations = text.strip().lower() == "abbreviations"
        p = self.doc.add_paragraph(style=f"Heading {min(level, 3)}")
        add_inline(p, token)
        if starts_body or (level == 1 and self.first_in_section):
            p.paragraph_format.page_break_before = False
        self.first_in_section = False
        name = self.mark(p, "toc", min(level, 3), text)
        if starts_body:
            self.first_body_mark = name
        return False

    def build(self):
        tokens, i, skipping = self.tokens, 0, False
        lists, quote = [], 0
        # title page = the "# Title page" block, or the YAML metadata
        title_blocks = []
        if (tokens and tokens[0].type == "heading_open"
                and plain(tokens[1]).strip().lower() == "title page"):
            i = 3
            while i < len(tokens) and not (tokens[i].type == "heading_open"
                                           and tokens[i].tag == "h1"):
                title_blocks.append(tokens[i])
                i += 1
        first = self.doc.sections[0]
        self.page_setup(first)
        self.title_page(title_blocks)
        self.new_section("lowerRoman")
        self.first_in_section = True
        while i < len(tokens):
            token = tokens[i]
            kind = token.type
            if kind == "heading_open":
                skipping = self.heading(int(token.tag[1]), tokens[i + 1])
                if skipping:
                    self.first_in_section = False
                i += 3
                continue
            if skipping or kind == "hr":
                i += 1
                continue
            if kind == "table_open":
                rows = []
                while tokens[i].type != "table_close":
                    if tokens[i].type == "tr_open":
                        rows.append([])
                    elif tokens[i].type == "inline":
                        rows[-1].append(tokens[i])
                    i += 1
                self.table(rows)
            elif kind in ("bullet_list_open", "ordered_list_open"):
                ordered = kind.startswith("ordered")
                level = min(len(lists) + 1, 3)
                style = ("List Number" if ordered else "List Bullet") + (
                    f" {level}" if level > 1 else "")
                num = self.new_list_number(style) if ordered else None
                if ordered and token.attrGet("start"):
                    numbering = self.doc.part.numbering_part.element
                    override = numbering.num_having_numId(num).findall(qn("w:lvlOverride"))[0]
                    override.find(qn("w:startOverride")).set(
                        qn("w:val"), str(token.attrGet("start")))
                lists.append({"style": style, "num": num, "fresh": False})
            elif kind in ("bullet_list_close", "ordered_list_close"):
                lists.pop()
            elif kind == "list_item_open":
                lists[-1]["fresh"] = True
            elif kind == "blockquote_open":
                quote += 1
            elif kind == "blockquote_close":
                quote -= 1
            elif kind in ("fence", "code_block"):
                lines = token.content.rstrip("\n").split("\n")
                for n, line in enumerate(lines):
                    p = self.doc.add_paragraph(line or " ", style="Code Block")
                    p.paragraph_format.keep_with_next = n < len(lines) - 1 and len(lines) < 40
                self.doc.add_paragraph(style="Table Text")
            elif kind == "inline":
                self.paragraph(token, lists, quote)
            i += 1
        self.fill_lists({})

    def paragraph(self, token, lists, quote):
        children = [c for c in token.children or []
                    if not (c.type == "text" and not c.content.strip())]
        if len(children) == 1 and children[0].type == "image":
            token.children = children
            self.figure(token)
            return
        text = plain(token)
        strong_first = children and children[0].type == "strong_open"
        if strong_first and re.match(r"^Table\s+\d+[a-z]?\.", text):
            p = self.doc.add_paragraph(style="Table Caption")
            add_inline(p, token)
            number = CAPTION_RE.match(text).group(0)
            self.mark(p, "lot", 1, number + " " + short_caption(text[len(number):]))
            return
        if self.in_abbreviations and self.abbreviations(text):
            return
        p = self.doc.add_paragraph()
        if lists:
            current = lists[-1]
            if current["fresh"]:
                p.style = current["style"]
                if current["num"] is not None:
                    numpr = p._p.get_or_add_pPr().get_or_add_numPr()
                    numpr.get_or_add_ilvl().val = 0
                    numpr.get_or_add_numId().val = current["num"]
                current["fresh"] = False
            else:
                p.paragraph_format.left_indent = Cm(0.63 * len(lists))
        elif re.match(r"^\[\d+\]", text):
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-1.0)
            p.paragraph_format.line_spacing = 1.15
        elif text.startswith("$$"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.warnings.append("LaTeX display math kept as source text: " + text[:60])
        elif (len(text) > 200 and self.body_started
              and not any(c.type == "code_inline" for c in children)):
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if quote:
            p.paragraph_format.left_indent = Cm(1.0)
        add_inline(p, token)

    def abbreviations(self, text):
        """Turn "ABC \u2014 meaning; DEF \u2014 meaning." into a two-column list."""
        pairs = [part.split(" \u2014 ", 1)
                 for part in text.rstrip(". ").split("; ")]
        if len(pairs) < 3 or any(len(pair) != 2 for pair in pairs):
            return False
        table = self.doc.add_table(rows=len(pairs), cols=2)
        for grid, width in zip(table._tbl.tblGrid.findall(qn("w:gridCol")),
                               (2.8, TEXT_WIDTH_CM - 2.8)):
            grid.set(qn("w:w"), str(int(width * 567)))
        fixed_layout(table)
        for row, (short, meaning) in zip(table.rows, pairs):
            for cell, value, width in zip(row.cells, (short, meaning),
                                          (2.8, TEXT_WIDTH_CM - 2.8)):
                cell.width = Cm(width)
                p = cell.paragraphs[0]
                p.style = "Table Text"
                p.paragraph_format.space_after = Pt(4)
                run = p.add_run(value)
                run.font.size = Pt(11)
                run.bold = True if value == short else None
        return True

    # -- contents and lists
    def fill_lists(self, labels):
        """(Re)write TOC fields; labels maps bookmark -> printed page number."""
        codes = {"toc": ' TOC \\o "1-3" \\h \\z \\u ',
                 "lof": ' TOC \\h \\z \\t "Figure Caption,1" ',
                 "lot": ' TOC \\h \\z \\t "Table Caption,1" '}
        if not hasattr(self, "generated"):
            self.generated = {}
        for key, anchor in self.anchors.items():
            for node in self.generated.get(key, []):
                node.getparent().remove(node)
            made = []
            items = self.entries[key]
            for n, (level, text, mark) in enumerate(items):
                p = self.doc.add_paragraph(
                    style=f"toc {level}" if key == "toc" else "table of figures")
                if n == 0:
                    add_field_run(p, "begin")
                    add_field_run(p, instr=codes[key])
                    add_field_run(p, "separate")
                link = el("w:hyperlink", anchor=mark, history=1)
                runs = [add_field_run(p, text=text), add_field_run(p, text="\t"),
                        add_field_run(p, "begin"),
                        add_field_run(p, instr=f" PAGEREF {mark} \\h "),
                        add_field_run(p, "separate"),
                        add_field_run(p, text=str(labels.get(mark, "0"))),
                        add_field_run(p, "end")]
                for run in runs:
                    link.append(run._r)
                p._p.append(link)
                if n == len(items) - 1:
                    add_field_run(p, "end")
                anchor._p.addprevious(p._p)
                made.append(p._p)
            self.generated[key] = made

    def number_pages(self, path: Path):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "pages.json"
            subprocess.run([SYSTEM_PYTHON, str(Path(__file__).resolve()), UNO_FLAG,
                            str(path), str(out)], check=True, timeout=240)
            pages = json.loads(out.read_text())
        # LibreOffice may count an implicit blank page before a restart, so
        # number each part from the page of its own first heading.
        body = pages.get(self.first_body_mark, 10 ** 6)
        front = min((p for p in pages.values() if p < body), default=1)
        return {name: str(page - body + 1) if page >= body else roman(page - front + 1)
                for name, page in pages.items()}


def short_caption(text):
    """First sentence of a caption, for the lists of figures and tables."""
    text = re.split(r"(?<=[a-z0-9\)%])\.\s+(?=[A-Z\"])", text.strip())[0]
    text = re.sub(r"\s*\([^()]*\.(md|py|json|png)[^()]*\)", "", text)
    return text.rstrip(". ") + "."


def column_widths(rows):
    """Widths in cm, by content length, with a floor for the longest word."""
    columns = list(zip(*rows))
    want, floor = [], []
    for col in columns:
        lengths = [len(x) for x in col]
        want.append(max(4, min(sum(lengths) / len(lengths), 160)) ** 0.62)
        word = max((len(w) for x in col for w in re.split(r"[\s/_]+", x)), default=4)
        floor.append(min(0.19 * word + 0.4, 3.0))
    spare = TEXT_WIDTH_CM - sum(floor)
    if spare <= 0:
        return [TEXT_WIDTH_CM * f / sum(floor) for f in floor]
    return [f + spare * w / sum(want) for f, w in zip(floor, want)]


def roman(number):
    result = ""
    for value, symbol in ((50, "l"), (40, "xl"), (10, "x"), (9, "ix"),
                          (5, "v"), (4, "iv"), (1, "i")):
        while number >= value:
            result += symbol
            number -= value
    return result or "i"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pdf", type=Path, help="also render a PDF here")
    parser.add_argument("--header", default="Automated Agaricus bisporus Growing Box "
                                            "\u2014 Final Year Project Report")
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"input not found: {args.input}")
    args.output.parent.mkdir(parents=True, exist_ok=True)

    builder = Builder(args.input.resolve(), args.header)
    builder.build()
    builder.doc.save(args.output)
    labels = {}
    for _ in range(3):  # repeat until the page numbers stop moving
        found = builder.number_pages(args.output)
        if found == labels:
            break
        labels = found
        builder.fill_lists(labels)
        builder.doc.save(args.output)

    if args.pdf:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["soffice", "--headless", "--norestore",
                            f"-env:UserInstallation={Path(tmp, 'p').as_uri()}",
                            "--convert-to", "pdf", "--outdir", tmp, str(args.output)],
                           check=True, stdout=subprocess.DEVNULL, timeout=240)
            args.pdf.write_bytes(Path(tmp, args.output.stem + ".pdf").read_bytes())
    for warning in builder.warnings:
        print("WARNING:", warning, file=sys.stderr)
    counts = {k: len(v) for k, v in builder.entries.items()}
    print(f"wrote {args.output}: {counts['toc']} headings, "
          f"{counts['lof']} figures, {counts['lot']} tables")


if __name__ == "__main__":
    main()
