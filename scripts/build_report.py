"""Build the final report DOCX in the layout required by Final Report Format_DSE.doc.

The chapters live as Markdown in ``docs/``; this script assembles them into one
document with the RUPP front matter (cover, statements, abstracts, table of
contents, lists of tables and figures), Times New Roman 12 pt body text, Roman
page numbers in the front matter and Arabic numbering from Chapter 1.

Usage:  python scripts/build_report.py
Output: docs/report/Group06_Final_Report.docx
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "report" / "Group06_Final_Report.docx"
LOGO = ROOT / "docs" / "logo.png"
SIGNATURE_KHON = ROOT / "docs" / "signatures" / "khon-sotheara.png"
SIGN_DATE = "29 December 2026"

TITLE = "Smart Food Ordering System: Personalised Recommendation and a Calorie Counter"
KHMER_UNIVERSITY = "សាកលវិទ្យាល័យភូមិន្ទភ្នំពេញ"
KHMER_TITLE_PLACEHOLDER = "ប្រធានបទរបាយការណ៍ស្រាវជ្រាវ"
GROUP = "Group 06 - Data Science and Engineering, Year 3, Semester 1"
MEMBERS = ["Khon Sotheara", "Chea Sela", "Khann Udomviak", "Theng Sivcheng"]
MEMBERS_LINE = ", ".join(MEMBERS[:-1]) + " and " + MEMBERS[-1]
SUPERVISOR = "Chap Chanpiseth"
DATE = "January 2027"

ABSTRACT_EN = """\
Food ordering on a small campus menu demands two things a paper menu cannot give:
a suggestion worth taking, and the energy cost of the order before it is placed.
This project designs, builds, tests, measures and deploys a web application that
provides both inside a single ordering flow. The system is a FastAPI backend over
PostgreSQL (Supabase), with SQLite for local development and tests, and a plain
JavaScript storefront that keeps the cart in the browser and posts order lines to
the server. Prices and calories are stored as integers and totals are recomputed
from the database at checkout so that a client cannot forge them. The recommendation blends three
signals - co-occurrence in past orders, tag overlap with the customer's own
history, and popularity - combined by a maximum over weighted scores so that every
suggestion carries one readable reason, shown beside the dish in the cart, with
explicit fallbacks so the area is never empty. The calorie counter reports per-dish kilocalories, the order total and
the comparison against a customer-set daily target. Evaluation is by evidence
rather than assertion: 45 functional and 10 non-functional requirements
implemented and traced, 84 automated tests at 89% line coverage with a coverage
gate in continuous integration, a measured p95 response time of 2.8 ms or less on the public endpoints at rest
against a 200 ms target, and a deployed instance accepted from outside by a script
that places a real order. The System Usability Scale score remains the single
unmet objective: the instrument, protocol and scorer are complete, and the eight
sessions had not been run at the time of writing, so no score is claimed.
"""

ABSTRACT_KH_FILE = ROOT / "docs" / "report-abstract-kh.md"
ABSTRACT_KH = (
    ABSTRACT_KH_FILE.read_text(encoding="utf-8")
    if ABSTRACT_KH_FILE.exists()
    else "[Khmer abstract missing: docs/report-abstract-kh.md not found.]"
)


# --------------------------------------------------------------------------- #
# low-level helpers
# --------------------------------------------------------------------------- #
def set_font(run, name="Times New Roman", size=12, bold=None, italic=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)


def page_number_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)
    set_font(run, size=11)


def toc_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Right-click and choose Update Field to build the contents."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, placeholder, end):
        run._r.append(node)
    set_font(run)


def set_page_numbering(section, fmt: str, start: int):
    sect_pr = section._sectPr
    pg = sect_pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sect_pr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


def add_page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def centred(doc, text, size=12, bold=False, space_before=0, space_after=6, font="Times New Roman"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    set_font(p.add_run(text), name=font, size=size, bold=bold)
    return p


def centred_logo(doc, width_cm=2.4, space_after=10):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.add_run().add_picture(str(LOGO), width=Cm(width_cm))
    return p


def body_paragraph(doc, text, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    emit_inline(p, text)
    return p


def emit_inline(paragraph, text, bold=False, italic=False, size=12):
    """Render **bold**, *italic*, `code` and [text](link) inside a paragraph."""
    text = re.sub(r"\[([^\]]+)\]\((?:https?://[^)]+|[^)]*\.md(?:#[^)]*)?|#[^)]*)\)", r"\1", text)
    tokens = re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_font(run, size=size, bold=True, italic=italic)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_font(run, name="Consolas", size=size - 1.5, bold=bold)
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            set_font(run, size=size, bold=bold, italic=True)
        else:
            run = paragraph.add_run(token)
            set_font(run, size=size, bold=bold or None, italic=italic or None)


# --------------------------------------------------------------------------- #
# markdown rendering
# --------------------------------------------------------------------------- #
def add_table(doc, rows, caption=None):
    if caption:
        cap = doc.add_paragraph()
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.line_spacing = 1.0
        set_font(cap.add_run(caption), size=10.5, bold=True)
    header, body = rows[0], rows[1:]
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, text in zip(table.rows[0].cells, header):
        cell.text = ""
        cell.paragraphs[0].paragraph_format.line_spacing = 1.0
        cell.paragraphs[0].paragraph_format.space_after = Pt(0)
        emit_inline(cell.paragraphs[0], text, bold=True, size=10.5)
    for row in body:
        cells = table.add_row().cells
        for cell, text in zip(cells, row + [""] * (len(header) - len(row))):
            cell.text = ""
            cell.paragraphs[0].paragraph_format.line_spacing = 1.0
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
            emit_inline(cell.paragraphs[0], text, size=10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    return table


STRUCTURAL = re.compile(r"^(#{1,4}\s|\||```|[-*]\s|\d+\.\s|>|!\[)")


def gather_item(lines, i, first):
    """Join a list item with its indented continuation lines."""
    parts = [first.strip()]
    i += 1
    while i < len(lines):
        nxt = lines[i]
        if not nxt.strip() or STRUCTURAL.match(nxt.strip()):
            break
        # only indented lines continue the item; an unindented line is a new paragraph
        if not nxt.startswith(("  ", "\t")):
            break
        parts.append(nxt.strip())
        i += 1
    return " ".join(parts), i


def render_markdown(doc, text: str, first_chapter: bool = False, chapter: int | None = None):
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    table_no = 0
    section = ""
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.left_indent = Cm(0.5)
            set_font(p.add_run("\n".join(code)), name="Consolas", size=9)
            continue

        figure = re.match(r"^!\[(.+?)\]\((.+?)\)$", stripped)
        if figure:
            caption, path = figure.group(1), figure.group(2)
            image = (ROOT / "docs" / path) if not path.startswith("docs/") else (ROOT / path)
            if image.exists():
                pic = doc.add_paragraph()
                pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
                pic.paragraph_format.space_before = Pt(6)
                pic.paragraph_format.space_after = Pt(3)
                pic.add_run().add_picture(str(image), width=Cm(14.5))
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap.paragraph_format.space_after = Pt(10)
                cap.paragraph_format.line_spacing = 1.0
                set_font(cap.add_run(caption), size=10.5, italic=True)
            i += 1
            continue

        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            table_no += 1
            caption = None
            if chapter is not None:
                caption = f"Table {chapter}.{table_no}" + (f" - {section}" if section else "")
            add_table(doc, rows, caption)
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            if level == 1:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0 if first_chapter else 0)
                p.paragraph_format.space_after = Pt(12)
                set_font(p.add_run(title), size=14, bold=True)
                p.style = doc.styles["Heading 1"]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    set_font(run, size=14, bold=True)
            else:
                if level == 2:
                    section = title
                p = doc.add_paragraph(style=f"Heading {level}")
                p.paragraph_format.space_before = Pt(12 if level == 2 else 6)
                p.paragraph_format.space_after = Pt(6)
                set_font(p.add_run(title), size=12, bold=True)
            i += 1
            continue

        bullet = re.match(r"^[-*]\s+(.*)$", stripped)
        if bullet:
            text, i = gather_item(lines, i, bullet.group(1))
            body_paragraph(doc, text, style="List Bullet")
            continue

        numbered = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if numbered:
            text, i = gather_item(lines, i, numbered.group(2))
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.first_line_indent = Cm(-0.9)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            set_font(p.add_run(f"{numbered.group(1)}."), size=12)
            set_font(p.add_run("\t"))
            emit_inline(p, text)
            continue

        if stripped.startswith(">"):
            p = body_paragraph(doc, stripped.lstrip("> ").strip())
            for run in p.runs:
                run.italic = True
            i += 1
            continue

        # paragraph: join until a blank line or a structural line
        chunk = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,4}\s|\||```|[-*]\s|\d+\.\s|>)", lines[i].strip()
        ):
            chunk.append(lines[i].strip())
            i += 1
        body_paragraph(doc, " ".join(chunk))


# --------------------------------------------------------------------------- #
# front matter
# --------------------------------------------------------------------------- #
def cover_pages(doc):
    """The two title pages; the template leaves them unnumbered."""
    centred_logo(doc)
    centred(doc, KHMER_UNIVERSITY, size=16, font="Khmer OS Muol Light", space_after=2)
    centred(doc, "ROYAL UNIVERSITY OF PHNOM PENH", size=12, space_after=24)
    centred(doc, KHMER_TITLE_PLACEHOLDER, size=14, font="Khmer OS Muol Light", space_after=2)
    centred(doc, TITLE, size=14, space_after=24)
    centred(doc, "A Final Report", size=14, space_after=0)
    centred(doc, "In Partial Fulfilment of the Requirement for the Degree of", size=13, space_after=0)
    centred(doc, "Bachelor of Engineering in Data Science and Engineering", size=13, space_after=30)
    centred(doc, "Group 06", size=14, bold=True, space_after=0)
    centred(doc, MEMBERS_LINE, size=13, space_after=30)
    centred(doc, DATE, size=20, bold=True, space_after=0)

    add_page_break(doc)
    centred_logo(doc, width_cm=2.0, space_after=6)
    centred(doc, KHMER_UNIVERSITY, size=16, font="Khmer OS Muol Light", space_after=2)
    centred(doc, "ROYAL UNIVERSITY OF PHNOM PENH", size=12, space_after=24)
    centred(doc, TITLE, size=14, space_after=24)
    centred(doc, "A Final Report", size=14, space_after=0)
    centred(doc, "In Partial Fulfilment of the Requirement for the Degree of", size=13, space_after=0)
    centred(doc, "Bachelor of Engineering in Data Science and Engineering", size=13, space_after=18)
    centred(doc, "Group 06", size=14, bold=True, space_after=0)
    centred(doc, MEMBERS_LINE, size=12, space_after=12)
    p = doc.add_paragraph()
    set_font(p.add_run("Examination committee: Dr. Srun Sovila (Chairperson)"), size=12)
    p = doc.add_paragraph()
    set_font(p.add_run("Dr. ……………………"), size=12)
    p = doc.add_paragraph()
    set_font(p.add_run("Dr. ……………………"), size=12)
    centred(doc, DATE, size=20, bold=True, space_before=24)


SEPARATOR = re.compile(r"\|[\s:\-|]+\|")
FIGURE = re.compile(r"^!\[(.+?)\]\((.+?)\)$")


def prescan(chapter_files):
    """Figure captions and table index, collected before the front matter is written."""
    figures, tables = [], []
    for chapter, path in enumerate(chapter_files, start=1):
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        section = ""
        table_no = 0
        for line in text.split("\n"):
            stripped = line.strip()
            heading = re.match(r"^##\s+(.*)$", stripped)
            if heading:
                section = heading.group(1).strip()
                continue
            figure = FIGURE.match(stripped)
            if figure:
                figures.append(figure.group(1))
                continue
            if SEPARATOR.fullmatch(stripped):
                table_no += 1
                entry = f"Table {chapter}.{table_no}"
                if section:
                    entry += f" - {section}"
                tables.append(entry)
    return figures, tables


def preliminary_pages(doc, figures, tables):
    """Front matter numbered i–viii, in the order the template's contents list gives."""
    centred(doc, "ABSTRACT IN KHMER", size=12, bold=True, space_after=12)
    for para in ABSTRACT_KH.strip().split("\n\n"):
        p = body_paragraph(doc, para)
        # justified Khmer stretches the word gaps badly; left-align this page
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.6
        for run in p.runs:
            set_font(run, name="Khmer OS Battambang", size=12)

    add_page_break(doc)
    centred(doc, "ABSTRACT", size=12, bold=True, space_after=12)
    body_paragraph(doc, ABSTRACT_EN.strip().replace("\n", " "))
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    set_font(p.add_run("Keywords: "), size=12, bold=True)
    set_font(p.add_run("recommender system; calorie counter; FastAPI; PostgreSQL; Supabase; "
                       "continuous integration; System Usability Scale"), size=12)

    add_page_break(doc)
    centred(doc, "SUPERVISOR’S RESEARCH SUPERVISION STATEMENT", size=12, bold=True)
    centred(doc, "TO WHOM IT MAY CONCERN", size=12, space_after=12)
    for label in ("Name of program: Bachelor of Engineering in Data Science and Engineering",
                  "Name of candidate: " + MEMBERS_LINE,
                  "Title of research report: " + TITLE):
        p = doc.add_paragraph()
        set_font(p.add_run(label), size=12)
    body_paragraph(
        doc,
        "This is to certify that the research carried out for the above titled Bachelor’s "
        "research report was completed by the above-named candidate under my direct "
        "supervision. This thesis material has not been used for any other degree. I played "
        "the following part in the preparation of this research report:",
    )
    for label in (f"Supervisor's name: {SUPERVISOR}", "Supervisor’s signature: ………………………",
                  "Date: ………………………………"):
        p = doc.add_paragraph()
        set_font(p.add_run(label), size=12)

    add_page_break(doc)
    centred(doc, "CANDIDATE’S STATEMENT", size=12, bold=True)
    centred(doc, "TO WHOM IT MAY CONCERN", size=12, space_after=12)
    body_paragraph(
        doc,
        "This is to certify that the research report that we, " + MEMBERS_LINE +
        ", hereby present entitled "
        f"“{TITLE}” for the degree of Bachelor of Engineering at the Royal University of Phnom "
        "Penh is entirely our own work and, furthermore, that it has not been used to fulfill "
        "the requirements of any other qualification in whole or in part, at this or any other "
        "University or equivalent institution.",
    )
    body_paragraph(
        doc,
        "No reference to, or quotation from, this document may be made without the written "
        "approval of the authors.",
    )
    for name in MEMBERS:
        p = doc.add_paragraph()
        set_font(p.add_run(f"Signed by {name}: "), size=12)
        if name == "Khon Sotheara" and SIGNATURE_KHON.exists():
            p.add_run().add_picture(str(SIGNATURE_KHON), width=Cm(3.0))
        else:
            set_font(p.add_run("…………………………"), size=12)
        date = SIGN_DATE if name == "Khon Sotheara" else "………………………"
        set_font(p.add_run("     Date: " + date), size=12)

    add_page_break(doc)
    centred(doc, "ACKNOWLEDGEMENTS", size=12, bold=True, space_after=12)
    body_paragraph(
        doc,
        "We thank our supervisor for direction on scope and on the evidence the report should "
        "carry, and the course lecturer for the assessment materials that shaped the "
        "requirements templates and the evaluation method used here. We also thank the "
        "maintainers of the open-source libraries this project depends on, and the "
        "photographers whose images of Khmer dishes appear in the interface.",
    )

    add_page_break(doc)
    centred(doc, "TABLE OF CONTENTS", size=12, bold=True, space_after=12)
    p = doc.add_paragraph()
    toc_field(p)

    add_page_break(doc)
    centred(doc, "LIST OF TABLES", size=12, bold=True, space_after=12)
    for entry in tables:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.0
        set_font(p.add_run(entry), size=11)

    add_page_break(doc)
    centred(doc, "LIST OF FIGURES", size=12, bold=True, space_after=12)
    for entry in figures:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.0
        set_font(p.add_run(entry), size=11)


# --------------------------------------------------------------------------- #
def main():
    doc = Document()

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    for level, size in ((1, 14), (2, 12), (3, 12)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor(0, 0, 0)
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), "Times New Roman")


    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    for attr in ("left_margin", "right_margin"):
        setattr(section, attr, Cm(3.0))
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)

    cover_pages(doc)

    front = doc.add_section(WD_SECTION.NEW_PAGE)
    front_footer = front.footer.paragraphs[0]
    front_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    page_number_field(front_footer)
    set_page_numbering(front, "lowerRoman", 1)

    chapter_files = [ROOT / "docs" / f"report-ch{n}.md" for n in range(1, 7)]
    figures, tables = prescan(chapter_files)
    preliminary_pages(doc, figures, tables)

    body = doc.add_section(WD_SECTION.NEW_PAGE)
    body.footer.is_linked_to_previous = False
    body_footer = body.footer.paragraphs[0]
    body_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    page_number_field(body_footer)
    set_page_numbering(body, "decimal", 1)

    for index, path in enumerate(chapter_files):
        render_markdown(
            doc,
            path.read_text(encoding="utf-8"),
            first_chapter=index == 0,
            chapter=index + 1,
        )
        add_page_break(doc)

    render_markdown(doc, (ROOT / "docs" / "report-references.md").read_text(encoding="utf-8"))
    add_page_break(doc)
    render_markdown(doc, (ROOT / "docs" / "report-appendices.md").read_text(encoding="utf-8"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
