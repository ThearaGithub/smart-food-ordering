"""Generate the printable usability forms for the SUS sessions.

Three pages per participant: briefing and tasks, the ten SUS statements with a
response grid, and the facilitator's scoring sheet. Print one set per session.

Output: docs/usability/forms/Group06_SUS_forms.docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "usability" / "forms" / "Group06_SUS_forms.docx"
URL = "https://smart-food-ordering-uat.onrender.com/#/home"

STATEMENTS = [
    "I think that I would like to use this system frequently.",
    "I found the system unnecessarily complex.",
    "I thought the system was easy to use.",
    "I think that I would need the support of a technical person to be able to use this system.",
    "I found the various functions in this system were well integrated.",
    "I thought there was too much inconsistency in this system.",
    "I would imagine that most people would learn to use this system very quickly.",
    "I found the system very cumbersome to use.",
    "I felt very confident using the system.",
    "I needed to learn a lot of things before I could get going with this system.",
]

TASKS = [
    "Find a spicy dish, add it to your cart, and tell me the price.",
    "Change the calorie target to 1,500 kcal and say what the cart shows.",
    "Place the order and tell me the total in money and in calories.",
]


def heading(doc, text, size=14):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)


def para(doc, text, bold=False, size=11, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.3
    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    return p


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21.0)
    for edge in ("left_margin", "right_margin"):
        setattr(section, edge, Cm(2.5))
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)

    # ---- page 1: briefing -------------------------------------------------
    heading(doc, "USABILITY SESSION - SMART FOOD ORDERING SYSTEM")
    para(doc, "Group 06, DSE Year 3 Semester 1, Royal University of Phnom Penh", size=10)
    para(doc, "")
    para(doc, "Participant code:  P____        Date: ____ / ____ / 2027        "
              "Start time: ______", bold=True)
    para(doc, "")
    para(doc, "What this is", bold=True)
    para(doc, "You are testing an ordering website we built for a course project. We are "
              "testing the website, not you: there are no wrong answers, and nothing you "
              "do can break it. It takes about 10 minutes.")
    para(doc, "")
    para(doc, "Consent", bold=True)
    para(doc, "We record the tasks you complete, the time taken and any difficulty you "
              "mention. No name, email or account is collected. You may stop at any time "
              "and ask for your notes to be deleted.")
    para(doc, "I agree to take part:  ____________________________", bold=False)
    para(doc, "")
    para(doc, "The site", bold=True)
    para(doc, URL)
    para(doc, "")
    para(doc, "Please complete these three tasks in order. Say aloud what you are "
              "thinking; ask me nothing about the interface.", bold=True)
    for i, task in enumerate(TASKS, start=1):
        para(doc, f"{i}. {task}", space_after=8)

    # ---- page 2: SUS ------------------------------------------------------
    doc.add_page_break()
    heading(doc, "AFTER THE TASKS - TEN STATEMENTS")
    para(doc, "Tick one box per statement. 1 = strongly disagree, 5 = strongly agree.",
         size=10)
    para(doc, "")

    table = doc.add_table(rows=1, cols=7)
    table.style = "Table Grid"
    header = ["#", "Statement", "1", "2", "3", "4", "5"]
    for cell, text in zip(table.rows[0].cells, header):
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(10)
    for number, statement in enumerate(STATEMENTS, start=1):
        cells = table.add_row().cells
        cells[0].text = str(number)
        cells[1].text = statement
        for cell in cells[2:]:
            cell.text = "☐"
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    table.autofit = False
    widths = [Cm(0.9), Cm(8.8), Cm(1.15), Cm(1.15), Cm(1.15), Cm(1.15), Cm(1.15)]
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width
    for column, width in zip(table.columns, widths):
        column.width = width

    para(doc, "")
    para(doc, "Two open questions", bold=True)
    para(doc, "What did you expect to happen that did not?")
    para(doc, "__________________________________________________________________________")
    para(doc, "__________________________________________________________________________")
    para(doc, "")
    para(doc, "If you could change one thing, what would it be?")
    para(doc, "__________________________________________________________________________")
    para(doc, "__________________________________________________________________________")

    # ---- page 3: facilitator ---------------------------------------------
    doc.add_page_break()
    heading(doc, "FACILITATOR SHEET - DO NOT SHOW THE PARTICIPANT")
    para(doc, "Participant code:  P____        Facilitator: ____________________")
    para(doc, "")
    para(doc, "Task record", bold=True)

    task_table = doc.add_table(rows=1, cols=4)
    task_table.style = "Table Grid"
    for cell, text in zip(task_table.rows[0].cells,
                          ["Task", "Completed (Y/N)", "Time (s)", "What went wrong / hesitation"]):
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(10)
    for number, task in enumerate(TASKS, start=1):
        cells = task_table.add_row().cells
        cells[0].text = f"{number}. {task}"
        cells[1].text = ""
        cells[2].text = ""
        cells[3].text = ""
    task_table.autofit = False
    task_widths = [Cm(7.5), Cm(2.6), Cm(2.0), Cm(4.4)]
    for row in task_table.rows:
        for cell, width in zip(row.cells, task_widths):
            cell.width = width
    for column, width in zip(task_table.columns, task_widths):
        column.width = width

    para(doc, "")
    para(doc, "Scoring (standard SUS formula - or run scripts/sus_score.py)", bold=True)
    para(doc, "Sum(odd items − 1) = ______        Sum(5 − even items) = ______")
    para(doc, "Score = (odd sum + even sum) × 2.5 = ______ / 100")
    para(doc, "")
    para(doc, "Notes for the fix list", bold=True)
    for _ in range(6):
        para(doc, "__________________________________________________________________________")
    para(doc, "")
    para(doc, "Enter the ten answers in docs/usability/responses.csv, then run:",
         size=10)
    para(doc, "python scripts/sus_score.py docs/usability/responses.csv", size=10)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
