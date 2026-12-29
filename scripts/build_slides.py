"""Build the Group 06 presentation deck.

Run:  python scripts/build_slides.py        (needs `pip install python-pptx`)
Out:  docs/slides/Group06_Smart_Food_Ordering.pptx

Numbers are read from the repository where that is cheap (requirements, tests) and
otherwise match `docs/report-ch4.md` and `docs/performance.md`; if a measurement is
re-run, update it in those files first, then here.
"""

from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT / "docs" / "slides" / "Group06_Smart_Food_Ordering.pptx"
LOGO = ROOT / "docs" / "logo.png"
STACK = ROOT / "docs" / "report" / "figures" / "tech-stack.png"

MEMBERS = "Khon Sotheara · Chea Sela · Khann Udomviak · Theng Sivcheng"

# Timed speaker notes: 11:40 of talk leaves 3:20 for Q&A inside the
# 15-minute slot the course requires.
NOTES = {
    1: (20, "Theara opens: group, two graded features, one ordering flow, live URL. "
            "Hand over to Theara for the problem."),
    2: (45, "Theara: three questions a paper menu cannot answer, then the two "
            "features the course fixes. Do not read the bullets."),
    3: (40, "Theara: eight objectives; 84 tests at 89 percent, the SUS objective "
            "is the one that needs people and returns at the end."),
    4: (40, "Theara: 14 stores, 80 dishes and 20 category shortcuts in the "
            "database-backed storefront; light theme default; New tab right of Free "
            "Delivery; admin, owner and delivery dashboards; admin dish CRUD and charts; styled "
            "payment screenshot upload."),
    5: (35, "Sivcheng: storefront store page, store details, dish rows with USD, KHR "
            "and kcal, single column below 560 px."),
    6: (50, "Sivcheng: checkout red stars and styled upload box; admin matches the "
            "storefront and is light by default; three charts; add, edit, hide and "
            "delete dishes; a New dish reaches the storefront New tab."),
    7: (65, "Udomviak: first graded feature, kcal per dish, order total, two-way "
            "target comparison, clamp 500-6000, totals recomputed at checkout."),
    8: (65, "Udomviak: second graded feature, three signals 3/2/1, max not sum, one "
            "reason per suggestion shown in the cart as Recommended for you, "
            "explicit fallback chain."),
    9: (45, "Sela: one process, 27 routes: storefront, catalogue JSON, orders, login, upload "
            "and admin CRUD, no build step, X-Response-Time-ms middleware and "
            "category cache."),
    10: (25, "Sela: Python, FastAPI and Jinja on the server; JavaScript in the browser; "
             "Supabase PostgreSQL for data, with SQLite only for local development "
             "and tests; pytest, GitHub Actions and Render for verification and "
             "delivery; Git for version control."),
    11: (40, "Sela: nine tables, integer money and calories, order-line snapshots, "
             "additive schema for the 14-store 80-dish storefront catalogue next to "
             "the 8-restaurant 16-dish shop seed."),
    12: (45, "Udomviak: 84 tests, 89 percent coverage, 1212 statements, 130 missed, "
             "gate at 80 percent, catalogue, order API, admin CRUD and role tests, "
             "smoke script ten checks."),
    13: (45, "Sela: server-side p50 0.7 ms and p95 1.8 ms, concurrency 20 p95 30.2 ms, "
             "two real defects fixed, measurement lesson."),
    14: (45, "Sivcheng: Render deployment, /health reports backend postgresql, the "
             "scheduled probe, and the smoke test placing a real order from outside. "
             "Supabase PostgreSQL keeps data across restarts."),
    15: (35, "Theara: SUS instrument and protocol ready, eight sessions not run, so "
             "no score is claimed."),
    16: (40, "Theara: limits and ordered next steps; storefront localStorage holds "
             "cart and favorites while placed orders go to the database via the order API."),
    17: (20, "Theara: thank the room, point at the URL and repository, invite "
             "questions. Stop talking."),
}

INK = RGBColor(0x26, 0x19, 0x0F)
CREAM = RGBColor(0xFD, 0xF4, 0xE8)
WARM = RGBColor(0xFF, 0xE9, 0xD3)
ACCENT = RGBColor(0xD2, 0x60, 0x3A)
WALNUT = RGBColor(0x2A, 0x1A, 0x10)
MUTED = RGBColor(0x7D, 0x65, 0x51)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"

W, H = Inches(13.333), Inches(7.5)


def requirements_count() -> tuple[int, int]:
    text = (ROOT / "docs" / "requirements.md").read_text(encoding="utf-8")
    frs = len(set(re.findall(r"\| (FR-\d+) \|", text)))
    nfrs = len(set(re.findall(r"\| (NFR-\d+) \|", text)))
    return frs, nfrs


def slide(prs: Presentation, background=CREAM):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    fill = s.shapes.add_shape(1, 0, 0, W, H)
    fill.fill.solid()
    fill.fill.fore_color.rgb = background
    fill.line.fill.background()
    fill.shadow.inherit = False
    return s


def text(s, x, y, w, h, content, *, size=18, color=INK, bold=False,
         align=PP_ALIGN.LEFT, space_after=6, line=1.15):
    box = s.shapes.add_textbox(x, y, w, h)
    frame = box.text_frame
    frame.word_wrap = True
    lines = content if isinstance(content, list) else [content]
    for i, item in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line
        # A 2-tuple is (size, bullet text); a 1-tuple is a small heading.
        if isinstance(item, tuple) and len(item) == 2:
            item_size, body, prefix, heading = item[0], item[1], "•  ", False
        elif isinstance(item, tuple):
            item_size, body, prefix, heading = size, item[0], "", True
        else:
            item_size, body, prefix, heading = size, item, "", False
        run = p.add_run()
        run.text = prefix + body
        run.font.size = Pt(item_size)
        run.font.color.rgb = ACCENT if heading else color
        run.font.bold = bold or heading
        run.font.name = FONT
    return box


def bar(s, y=Inches(0.55)):
    """Accent rule under a slide title."""
    shape = s.shapes.add_shape(1, Inches(0.9), y, Inches(1.2), Pt(5))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ACCENT
    shape.line.fill.background()
    shape.shadow.inherit = False


def header(s, title, kicker=None):
    if kicker:
        text(s, Inches(0.9), Inches(0.32), Inches(11.5), Inches(0.3), kicker,
             size=12, color=ACCENT, bold=True)
        text(s, Inches(0.9), Inches(0.6), Inches(11.5), Inches(0.7), title, size=30, bold=True)
        bar(s, Inches(1.3))
    else:
        text(s, Inches(0.9), Inches(0.5), Inches(11.5), Inches(0.8), title, size=30, bold=True)
        bar(s)


def footer(s, n, total):
    text(s, Inches(0.9), Inches(6.95), Inches(8), Inches(0.3),
         "Group 06 · Smart Food Ordering System · Project Practicum I", size=10, color=MUTED)
    text(s, Inches(11.6), Inches(6.95), Inches(0.9), Inches(0.3), f"{n}/{total}",
         size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def picture(s, path: Path, x, y, max_w, max_h=None):
    """Place an image inside a box, scaled to fit both width and height.

    A tall page screenshot scaled by width alone runs off the bottom of the slide,
    which is easy to miss until the deck is opened.
    """
    from PIL import Image

    max_h = max_h or Inches(5.0)
    with Image.open(path) as im:
        w_px, h_px = im.size
    scale = min(max_w / w_px, max_h / h_px)
    return s.shapes.add_picture(
        str(path), x, y, width=Emu(int(w_px * scale)), height=Emu(int(h_px * scale))
    )


def table(s, rows, x, y, w, col_widths=None, size=14, header_row=True):
    shape = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(0.4) * len(rows))
    tbl = shape.table
    if col_widths:
        for i, width in enumerate(col_widths):
            tbl.columns[i].width = width
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WARM if (r == 0 and header_row) else WHITE
            para = cell.text_frame.paragraphs[0]
            para.font.size = Pt(size)
            para.font.bold = r == 0 and header_row
            para.font.color.rgb = INK
            para.font.name = FONT
            cell.margin_left = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
    return tbl


def main() -> int:
    frs, nfrs = requirements_count()
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    total = 17

    # 1 - title
    s = slide(prs, WALNUT)
    # Top row: round logos with a big 2-line label beside each one.
    _blocks = [
        (ROOT / "docs" / "slides" / "rupp_round.png", ["Royal University", "of Phnom Penh"]),
        (ROOT / "docs" / "slides" / "dse_round.png", ["Data Science", "and Engineering"]),
        (ROOT / "docs" / "slides" / "fe_round.png", ["Faculty of", "Engineering"]),
    ]
    for i, (path, lines) in enumerate(_blocks):
        x = Inches(0.8 + i * 4.2)
        picture(s, path, x, Inches(0.35), Inches(1.3), Inches(1.3))
        text(s, x + Inches(1.45), Inches(0.45), Inches(2.5), Inches(1.2),
             lines, size=18, color=WHITE, bold=True, line=1.05)
    text(s, Inches(0.9), Inches(2.0), Inches(11.5), Inches(0.4),
         "PROJECT PRACTICUM I · GROUP 06", size=14, color=ACCENT, bold=True)
    text(s, Inches(0.9), Inches(2.5), Inches(10.3), Inches(1.4),
         "Smart Food Ordering System", size=46, color=WHITE, bold=True)
    picture(s, LOGO, Inches(10.35), Inches(4.45), Inches(2.35), Inches(2.35))
    text(s, Inches(0.9), Inches(3.7), Inches(9.3), Inches(1.0),
         ["Personalised recommendation and a calorie counter, in one ordering flow",
          "DSE Year 3, Semester 1 · Royal University of Phnom Penh"], size=18, color=WARM)
    text(s, Inches(0.9), Inches(5.1), Inches(9.2), Inches(0.4),
         MEMBERS, size=14, color=WARM)
    text(s, Inches(0.9), Inches(5.6), Inches(9.2), Inches(0.4),
         "Live: smart-food-ordering-uat.onrender.com", size=15, color=ACCENT, bold=True)

    # 2 - the problem
    s = slide(prs)
    header(s, "The problem a paper menu cannot solve", "WHY THIS EXISTS")
    text(s, Inches(0.9), Inches(1.8), Inches(5.9), Inches(4.2), [
        "A customer on a phone needs three answers before ordering:",
        (18, "what is on offer that fits what I want - filter by category, tag, calories"),
        (18, "what will this cost me, in money and in calories, before I commit"),
        (18, "what should I pick, when I do not know the menu"),
        (18, "A printed menu answers none of them, and the shop keeps no record of demand."),
    ])
    text(s, Inches(7.0), Inches(1.8), Inches(5.4), Inches(4.2), [
        ("WHAT THE COURSE FIXES",),
        (20, "Personalised recommendation"),
        (20, "Food calorie counter"),
        (16, "Everything else exists to make those two meaningful: a menu to recommend from, a cart whose calories can be counted, a checkout that produces the order."),
    ], color=INK)

    # 3 - objectives
    s = slide(prs)
    header(s, "Eight objectives, one row each", "OBJECTIVES")
    table(s, [
        ["#", "Objective", "Evidence"],
        ["O1", f"{frs} FR + {nfrs} NFR, MoSCoW prioritised", "requirements.md, rtm.md"],
        ["O2", "Personalised recommendation that explains itself", "3 signals, reason per item"],
        ["O3", "Calorie counter per item, cart and order", "500–6000 kcal target"],
        ["O4", "Totals that cannot be forged", "recomputed at checkout"],
        ["O5", "Automated verification with a gate", "84 tests, 89%, CI gate 80%"],
        ["O6", "Measured performance, not asserted", "home p50 0.7 ms / p95 1.8 ms"],
        ["O7", "Deployed and accepted from outside", "UAT + smoke script"],
        ["O8", "SUS usability score", "instrument ready - sessions pending"],
    ], Inches(0.9), Inches(1.7), Inches(11.5),
        [Inches(0.7), Inches(6.0), Inches(4.8)], size=13)

    # 4 - what it does
    s = slide(prs)
    header(s, "What the system does", "THE PRODUCT")
    text(s, Inches(0.9), Inches(1.8), Inches(6.0), Inches(4.9), [
        (14, "Public storefront at /: 14 stores, 80 dishes, 20 category shortcuts, search and calories"),
        (14, "Database-backed catalogue; light theme default, dark mode saved"),
        (14, "New tab right of Free Delivery shows seeded and admin-added New dishes"),
        (14, "Backend keeps 16 Cambodian dishes for admin, owner and delivery dashboards"),
        (14, "Login by username/email + password, with admin/owner/delivery roles"),
        (14, "Checkout: red * marks required fields, uploads the screenshot, saves the order"),
        (14, "Cart: Recommended for you with reasons, calorie goal, order history"),
        (14, "Admin: adds, edits, hides and deletes dishes, plus order and revenue charts"),
        (14, "Owner sets preparing or delivering; delivery marks orders arrived"),
    ], space_after=4, line=1.1)
    picture(s, SHOTS / "product-detail.png", Inches(7.15), Inches(1.9), Inches(5.25), Inches(4.4))

    # 5 - storefront store page
    s = slide(prs)
    header(s, "The storefront store page", "SCREEN")
    picture(s, SHOTS / "storefront-store.png", Inches(0.9), Inches(1.8), Inches(7.7), Inches(4.6))
    text(s, Inches(9.0), Inches(1.9), Inches(3.6), Inches(4.2), [
        (16, "Public site served at / with the Smart Food branding"),
        (16, "Stores carry rating, distance, delivery time, coupons and categories"),
        (16, "Dish rows show price in USD and KHR, kcal and reviews"),
        (16, "Old ordering pages are removed; the storefront is the only public site"),
    ])

    # 5b - checkout and admin
    s = slide(prs)
    header(s, "Storefront checkout and admin dashboard", "SCREENS")
    picture(s, SHOTS / "checkout-payment.png", Inches(0.9), Inches(1.8), Inches(5.6), Inches(4.3))
    picture(s, SHOTS / "admin-dashboard.png", Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.3))
    text(s, Inches(0.9), Inches(6.2), Inches(5.6), Inches(0.5),
         "Checkout: red * on required fields, styled payment screenshot upload box", size=12, color=MUTED)
    text(s, Inches(6.8), Inches(6.2), Inches(5.6), Inches(0.5),
         "Admin: light default, charts, dish CRUD, status controls, Home to the storefront", size=12, color=MUTED)

    # 6 - calorie counter
    s = slide(prs)
    header(s, "Graded feature 1 - the calorie counter", "FEATURES")
    text(s, Inches(0.9), Inches(1.8), Inches(6.0), Inches(4.6), [
        (18, "Calories are a by-product of ordering, not a form to fill in"),
        (16, "every dish stores kcal; shown on the dish page and cart line"),
        (16, "the cart sums quantity × kcal for the whole order"),
        (16, "the target is clamped to 500–6000 kcal and stated both ways:"),
        (15, "“450 kcal in this order · 1050 kcal left of your 1500 kcal target”"),
        (16, "the order API prices every line from the database at checkout"),
        (16, "the checkout requires a payment screenshot (JPG/PNG/WEBP, max 5 MB)"),
    ])
    picture(s, SHOTS / "cart-calories.png", Inches(7.2), Inches(1.9), Inches(5.2), Inches(4.4))

    # 7 - recommendation
    s = slide(prs)
    header(s, "Graded feature 2 - personalised recommendation", "FEATURES")
    table(s, [
        ["Signal", "Where it comes from", "Weight", "Reason shown"],
        ["Co-occurrence", "orders containing one of your cart items", "3", "ordered with your cart"],
        ["History tags", "tag overlap with your past orders", "2", "from your history"],
        ["Popularity", "total quantity ordered", "1", "popular right now"],
    ], Inches(0.9), Inches(1.7), Inches(11.5),
        [Inches(2.3), Inches(5.0), Inches(1.2), Inches(3.0)], size=13)
    text(s, Inches(0.9), Inches(3.55), Inches(6.7), Inches(3.2), [
        (14, "score(j) = max(3·co-occurrence, 2·history, 1·popularity) - the best signal wins, so each suggestion can name one reason"),
        (14, "Fallbacks are explicit: empty cart → popularity; no co-occurrence → history tags"),
        (14, "No learned model: 12 seed orders show the rule; 16 shop dishes are too few to train and evaluate one"),
        (14, "Shown in the cart as Recommended for you; each dish carries its reason, not a tooltip"),
    ], space_after=5, line=1.12)
    picture(s, SHOTS / "cart-recommended.png", Inches(7.8), Inches(3.55), Inches(4.6), Inches(2.5))
    text(s, Inches(7.8), Inches(5.95), Inches(4.6), Inches(0.5),
         "Live cart: Recommended for you, with a reason beside each dish",
         size=11, color=MUTED)

    # 8 - architecture
    s = slide(prs)
    header(s, "One process, no build step", "ARCHITECTURE")
    text(s, Inches(0.9), Inches(1.7), Inches(6.2), Inches(4.6), [
        (16, "FastAPI + Jinja2, Supabase PostgreSQL (SQLite for dev and tests), signed-cookie session"),
        (16, "27 routes: storefront /, JSON APIs, admin CRUD, owner, delivery, /health"),
        (16, "JSON APIs: catalogue, recommendations, order save, login role, screenshot upload"),
        (16, "Middleware stamps X-Response-Time-ms - the number the benchmark reads"),
        (16, "Category list cached in-process, invalidated on write"),
        (16, "Storefront catalogue JSON seeded into restaurants and items on first start"),
    ])
    text(s, Inches(7.4), Inches(1.7), Inches(5.0), Inches(4.6), [
        ("MODULES",),
        (15, "main.py - routes, middleware, lifespan"),
        (15, "db.py - schema, seed, SQL, migrations"),
        (15, "recommend.py - three signals"),
        (15, "config.py - dev / uat / prod"),
        ("WHY NOT REACT",),
        (15, "Doubles what the assessor must reproduce, for no requirement it satisfies"),
    ])

    # 10 - stack
    s = slide(prs)
    header(s, "The stack, end to end", "TECHNOLOGY")
    picture(s, STACK, Inches(0.9), Inches(1.7), Inches(11.5), Inches(4.2))
    text(s, Inches(0.9), Inches(6.0), Inches(11.5), Inches(0.5),
         "One language on the server, no build step in the browser. Supabase PostgreSQL in UAT; SQLite for local development and tests.",
         size=16, color=MUTED, align=PP_ALIGN.CENTER)

    # 11 - data
    s = slide(prs)
    header(s, "Data model", "DESIGN")
    table(s, [
        ["Table", "Holds", "Key"],
        ["users", "one account: username, PBKDF2 hash, role", "id"],
        ["customers", "ordering identity, matched to an account", "id"],
        ["items", "name, category, price cents, kcal, tags, photo, source, is_new", "id"],
        ["orders", "placed order with money and kcal totals", "id"],
        ["order_items", "lines, with price and kcal snapshot", "(order_id, item_id)"],
    ], Inches(0.9), Inches(1.7), Inches(11.5),
        [Inches(2.0), Inches(7.6), Inches(1.9)], size=13)
    text(s, Inches(0.9), Inches(4.3), Inches(11.4), Inches(2.4), [
        (15, "Nine tables in all; also restaurants, favorites, reviews and auth_events"),
        (15, "Seed: 8 shop restaurants, 16 dishes; 14 storefront stores, 80 dishes, 3 New"),
        (15, "Integers for money and calories - no float disagreement, ever"),
        (15, "Order lines snapshot price and kcal so a later price change cannot rewrite history"),
        (15, "Additive columns keep storefront and shop rows on the same tables"),
        (15, "Schema changes are additive (ALTER + backfill) so an existing database still boots"),
    ], space_after=4, line=1.1)

    # 12 - testing
    s = slide(prs)
    header(s, "How we know it works", "VERIFICATION")
    text(s, Inches(0.9), Inches(1.7), Inches(5.6), Inches(4.6), [
        ("84 tests, 89% line coverage",),
        (15, "1212 statements, 130 missed"),
        (15, "route tests prove each FR end to end"),
        (15, "algorithm tests prove each signal and its fallback"),
        (15, "new tests cover the catalogue, admin dish CRUD and charts"),
        ("CI gates",),
        (15, "tests → coverage below 80% fails → app must start and answer /"),
        (15, "84 tests run in CI on every push"),
    ])
    text(s, Inches(7.0), Inches(1.7), Inches(5.4), Inches(4.6), [
        ("Acceptance, from outside the process",),
        (16, "scripts/smoke_uat.py walks health → storefront → catalogue → login → order API"),
        (16, "10 checks against the deployed UAT"),
        (16, "because “Live” in a dashboard only means the process started"),
        (14, "The screenshot proves the page renders; the smoke test proves an order completes."),
    ])

    # 13 - performance
    s = slide(prs)
    header(s, "Measured, not asserted", "NFR-01")
    table(s, [
        ["Endpoint (server time, ms)", "p50 c=1", "p95 c=1", "p95 c=20"],
        ["/, storefront home", "0.7", "1.8", "30.2"],
        ["/api/storefront/catalogue", "1.6", "2.8", "166.1"],
        ["/health", "0.6", "1.8", "16.9"],
    ], Inches(0.9), Inches(1.7), Inches(9.4),
        [Inches(4.6), Inches(1.6), Inches(1.6), Inches(1.6)], size=13)
    text(s, Inches(0.9), Inches(4.2), Inches(11.4), Inches(2.2), [
        (16, "Target: storefront home under 200 ms - met at every concurrency tested"),
        (16, "Numbers come from the app's own X-Response-Time-ms header, not the client clock"),
        (15, "The first benchmark reported 182 ms p95 and measured the harness; two real defects hid behind it - a leaked connection and a per-render category query"),
        (15, "Deployed network round trip Phnom Penh → Singapore was ~140 ms - network, not app"),
    ])

    # 14 - deploy and monitor
    s = slide(prs)
    header(s, "Deployed, then accepted", "OPERATIONS")
    text(s, Inches(0.9), Inches(1.7), Inches(6.0), Inches(4.6), [
        (17, "Render free plan, Singapore, auto-deploy from main"),
        (16, "GET /health → {status, env, database, backend, items}; 503 when the database fails"),
        (16, "GitHub probe every 30 min with retries - a sleeping free instance is not an outage"),
        (16, "scripts/smoke_uat.py places a real order from outside"),
        (15, "UAT requires DATABASE_URL; Supabase PostgreSQL keeps data across restarts"),
    ])
    text(s, Inches(7.2), Inches(1.7), Inches(5.2), Inches(4.6), [
        ("LIVE",),
        (15, "smart-food-ordering-uat.onrender.com"),
        (15, "env: uat · backend: postgresql · items: 16"),
        ("ACCEPTANCE",),
        (15, "10/10 checks passed"),
        (15, "Health, backend, storefront, catalogue, login, order API, dashboard gate"),
    ])

    # 15 - usability
    s = slide(prs)
    header(s, "Usability: instrument ready, sessions pending", "SUS")
    text(s, Inches(0.9), Inches(1.7), Inches(6.1), Inches(4.6), [
        (17, "System Usability Scale: 10 statements, 5-point, scored 0–100"),
        (16, "85+ is “excellent” on the published adjective scale - that is where the rubric's 85 comes from"),
        (16, "8 outside participants, 10–12 minutes, tasks read aloud and not explained"),
        (16, "Responses CSV + sus_score.py apply the standard formula"),
    ])
    text(s, Inches(7.4), Inches(1.7), Inches(5.0), Inches(4.6), [
        ("THE THREE TASKS",),
        (15, "Find a spicy dish and add it"),
        (15, "You want ~1,500 kcal today - does this order fit?"),
        (15, "Place the order and say the total"),
        ("STATUS",),
        (15, "No participants run yet, so no score is claimed anywhere in this project"),
    ])

    # 16 - limitations and next
    s = slide(prs)
    header(s, "What is not done, and what comes next", "HONESTLY")
    text(s, Inches(0.9), Inches(1.7), Inches(5.8), Inches(4.6), [
        ("LIMITS",),
        (15, "SUS not measured - the one objective without data"),
        (15, "Accounts use username/email + password with no verification"),
        (15, "12 seed orders: co-occurrence is demonstrable, not measurable"),
        (15, "UAT re-seeds on restart unless DATABASE_URL points at Supabase PostgreSQL"),
        (15, "No admin audit trail or second factor"),
        (15, "No metrics, tracing or fired alert yet"),
        (15, "Storefront checkout saves orders to the database via /api/storefront/orders; cart and favorites stay in localStorage"),
    ])
    text(s, Inches(7.1), Inches(1.7), Inches(5.3), Inches(4.6), [
        ("NEXT, IN ORDER",),
        (15, "Run the 8 SUS sessions (90 minutes total)"),
        (15, "Verification step and second-factor auth"),
        (15, "Make managed PostgreSQL mandatory for UAT/Prod"),
        (15, "Offline evaluation before any learned ranker"),
        (15, "Admin audit trail and second factor"),
        (15, "WCAG AA pass, Khmer localisation, real alerting"),
    ])

    # 17 - close
    s = slide(prs, WALNUT)
    text(s, Inches(0.9), Inches(2.3), Inches(11.5), Inches(1.0),
         "Thank you - questions?", size=38, color=WHITE, bold=True)
    text(s, Inches(0.9), Inches(3.5), Inches(11.5), Inches(1.6), [
        "Try it: smart-food-ordering-uat.onrender.com/#/home",
        "Menu → any dish → cart → calories → place order",
        "Repository: ThearaGithub/smart-food-ordering - README, docs/, 84 tests",
    ], size=18, color=WARM)
    picture(s, LOGO, Inches(11.55), Inches(2.25), Inches(1.1), Inches(1.1))
    text(s, Inches(0.9), Inches(6.4), Inches(11.5), Inches(0.4),
         "Group 06 · DSE Year 3, Semester 1 · Project Practicum I", size=12, color=ACCENT)

    for i, slide_obj in enumerate(prs.slides, start=1):
        if 1 < i < total:
            footer(slide_obj, i, total)
        if i in NOTES:
            seconds, cue = NOTES[i]
            slide_obj.notes_slide.notes_text_frame.text = f"[{seconds}s] {cue}"

    planned = sum(s for s, _ in NOTES.values())
    print(f"speaker notes: {planned}s of talk, {15 * 60 - planned}s left for Q&A")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
