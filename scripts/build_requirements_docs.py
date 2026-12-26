"""Build the Functional and Non-Functional Requirements DOCX files.

The requirement sources live as Markdown in ``docs/``; this script renders them
into Word documents with the template's section order, tables and headings.

Usage:  python scripts/build_requirements_docs.py
Output: docs/requirements-fr.docx, docs/requirements-nfr.docx
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "docs/requirements-fr.md": ROOT / "docs" / "requirements-fr.docx",
    "docs/requirements-nfr.md": ROOT / "docs" / "requirements-nfr.docx",
}


def set_font(run, name="Times New Roman", size=12, bold=None, italic=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_inline(paragraph, text, size=12, base_bold=False):
    text = text.replace("`", "")
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_font(run, size=size, bold=True)
        else:
            run = paragraph.add_run(part)
            set_font(run, size=size, bold=base_bold or None)


def is_table_line(line: str) -> bool:
    return line.strip().startswith("|") and line.strip().endswith("|")


def split_row(line: str) -> list[str]:
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def is_separator(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells)


def render_markdown(doc, text: str):
    lines = text.splitlines()
    i = 0
    para: list[str] = []

    def flush():
        if para:
            p = doc.add_paragraph()
            add_inline(p, " ".join(para))
            para.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            for idx, code_line in enumerate(code):
                if idx:
                    p.add_run().add_break()
                set_font(p.add_run(code_line), name="Consolas", size=10.5)
            continue

        if not stripped or stripped == "---":
            flush()
            i += 1
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            flush()
            level = len(heading.group(1))
            p = doc.add_paragraph(style=f"Heading {level}")
            add_inline(p, heading.group(2).strip(), size=14 if level == 1 else 12)
            i += 1
            continue

        if is_table_line(line):
            flush()
            rows = []
            while i < len(lines) and is_table_line(lines[i]):
                cells = split_row(lines[i])
                if not is_separator(cells):
                    rows.append(cells)
                i += 1
            if rows:
                cols = max(len(r) for r in rows)
                table = doc.add_table(rows=len(rows), cols=cols)
                table.style = "Table Grid"
                for r_idx, row in enumerate(rows):
                    for c_idx in range(cols):
                        cell = table.cell(r_idx, c_idx)
                        cell.text = ""
                        p = cell.paragraphs[0]
                        value = row[c_idx] if c_idx < len(row) else ""
                        add_inline(p, value, size=11, base_bold=(r_idx == 0))
            continue

        if stripped.startswith("> "):
            flush()
            p = doc.add_paragraph()
            add_inline(p, stripped[2:], size=12)
            for run in p.runs:
                run.italic = True
            i += 1
            continue

        bullet = re.match(r"^[-*]\s+(.*)$", stripped)
        if bullet:
            flush()
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, bullet.group(1))
            i += 1
            continue

        numbered = re.match(r"^\d+\.\s+(.*)$", stripped)
        if numbered:
            flush()
            p = doc.add_paragraph(style="List Number")
            add_inline(p, numbered.group(1))
            i += 1
            continue

        para.append(stripped)
        i += 1

    flush()


def build(source: Path, out: Path):
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    for level in (1, 2, 3, 4):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(14 if level == 1 else 12)
        style.font.bold = True
        style.font.italic = False

    for section in doc.sections:
        section.top_margin = Pt(72)
        section.bottom_margin = Pt(72)
        section.left_margin = Pt(85)
        section.right_margin = Pt(85)

    render_markdown(doc, source.read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


def main():
    for source_rel, out in SOURCES.items():
        build(ROOT / source_rel, out)


if __name__ == "__main__":
    main()
