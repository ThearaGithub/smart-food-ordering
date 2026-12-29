"""Draw the architecture diagram embedded in report Chapter 3.

The figure is generated rather than drawn by hand so it can be regenerated when
the design changes.

Outputs: docs/report/figures/architecture.png, docs/report/figures/tech-stack.png
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "report" / "figures" / "architecture.png"
STACK_OUT = ROOT / "docs" / "report" / "figures" / "tech-stack.png"
LOGOS = ROOT / "docs" / "logos"
STACK = [
    ("python", "Python"),
    ("fastapi", "FastAPI"),
    ("jinja", "Jinja2"),
    ("javascript", "JavaScript"),
    ("postgresql", "PostgreSQL"),
    ("supabase", "Supabase"),
    ("sqlite", "SQLite"),
    ("pytest", "pytest"),
    ("githubactions", "GitHub Actions"),
    ("render", "Render"),
    ("git", "Git"),
]

W, H = 1800, 1150
BG = (255, 253, 248)
INK = (44, 40, 36)
ACCENT = (176, 92, 48)
MUTED = (108, 100, 92)
BOX = (247, 238, 226)
LINE = (150, 120, 96)


def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def box(draw, xy, title, lines, fill=BOX, outline=LINE, width=3, title_size=28, body_size=23):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle(xy, radius=16, fill=fill, outline=outline, width=width)
    y = y0 + 18
    t = font(title_size, bold=True)
    draw.text(((x0 + x1) / 2, y), title, font=t, fill=ACCENT, anchor="ma")
    y += title_size + 14
    b = font(body_size)
    for line in lines:
        draw.text(((x0 + x1) / 2, y), line, font=b, fill=MUTED, anchor="ma")
        y += body_size + 9


def arrow(draw, start, end, label=None, dashed=False):
    draw.line([start, end], fill=LINE, width=3)
    # arrow head
    (x0, y0), (x1, y1) = start, end
    if abs(x1 - x0) > abs(y1 - y0):
        head = [(x1, y1), (x1 - 14 if x1 > x0 else x1 + 14, y1 - 8),
                (x1 - 14 if x1 > x0 else x1 + 14, y1 + 8)]
    else:
        head = [(x1, y1), (x1 - 8, y1 - 14 if y1 > y0 else y1 + 14),
                (x1 + 8, y1 - 14 if y1 > y0 else y1 + 14)]
    draw.polygon(head, fill=LINE)
    if label:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        draw.text((mx + 10, my - 16), label, font=font(22), fill=MUTED)


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.text((W / 2, 36), "Smart Food Ordering System - component and request flow",
           font=font(38, bold=True), fill=INK, anchor="ma")

    # tier 1
    box(d, (600, 130, 1200, 275), "Browser",
        ["storefront (HTML, CSS, vanilla JS)", "plus server-rendered dashboards"])

    # tier 2
    box(d, (70, 320, 470, 470), "Signed session cookie",
        ["item ids and quantities only", "no prices, no calories"])
    box(d, (560, 320, 1240, 475), "FastAPI application - app/main.py",
        ["27 routes · storefront / · JSON APIs", "admin, owner and delivery dashboards"])
    box(d, (1330, 320, 1730, 470), "Jinja templates",
        ["6 pages + base + CSRF partial", "admin.css + storefront css"])

    # tier 3
    box(d, (70, 560, 470, 700), "/health",
        ["status, env, database, backend", "503 when degraded"], fill=(240, 246, 240))
    box(d, (560, 560, 900, 700), "app/db.py",
        ["schema, seed, queries,", "category cache"])
    box(d, (900, 560, 1240, 700), "app/recommend.py",
        ["3 signals, weights 3/2/1,", "max() → one reason"])
    box(d, (1330, 560, 1730, 700), "CI - pytest",
        ["84 tests, 89% coverage,", "gate at 80% before merge"], fill=(240, 246, 240))

    # tier 4
    box(d, (70, 800, 470, 950), "Scheduled probe",
        ["GitHub Actions every 30 min", "2 retries → ALERT_WEBHOOK"], fill=(240, 246, 240))
    box(d, (560, 800, 1240, 950), "Supabase PostgreSQL",
        ["9 tables · users, items, orders, restaurants",
         "integer cents and calories"])
    box(d, (1330, 800, 1730, 950), "Render UAT",
        ["auto-deploy from main,", "smoke 10/10 from outside"], fill=(240, 246, 240))

    arrow(d, (900, 275), (900, 320))
    d.text((915, 297), "GET / · POST /api/*", font=font(19), fill=MUTED, anchor="lm")
    arrow(d, (470, 395), (560, 395))
    d.text((515, 366), "session", font=font(19), fill=MUTED, anchor="ma")
    arrow(d, (1240, 395), (1330, 395))
    d.text((1285, 366), "render", font=font(19), fill=MUTED, anchor="ma")
    arrow(d, (700, 475), (700, 560))
    d.text((715, 517), "query", font=font(21), fill=MUTED, anchor="lm")
    arrow(d, (1100, 475), (1100, 560))
    d.text((1115, 517), "score", font=font(21), fill=MUTED, anchor="lm")
    arrow(d, (700, 700), (700, 800))
    arrow(d, (1100, 700), (1100, 800))
    d.text((1115, 750), "scores", font=font(21), fill=MUTED, anchor="lm")
    arrow(d, (270, 800), (270, 700))
    d.text((285, 750), "GET /health", font=font(21), fill=MUTED, anchor="lm")
    arrow(d, (1530, 700), (1530, 800))
    d.text((1545, 750), "deploy", font=font(21), fill=MUTED, anchor="lm")

    d.text((W / 2, H - 60),
           "Failure paths are tabulated in §3.3: unknown item, hidden item, tampered cart, "
           "forged cookie, database down, sleeping instance.",
           font=font(22), fill=MUTED, anchor="ma")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")

    stack_img = Image.new("RGB", (1800, 620), BG)
    sd = ImageDraw.Draw(stack_img)
    label_font = font(34, bold=True)
    tile = 190
    rows = [STACK[:6], STACK[6:]]
    for row, row_items in enumerate(rows):
        spacing = 300
        start = 900 - (len(row_items) - 1) * spacing / 2
        top = 28 + row * 300
        for col, (slug, label) in enumerate(row_items):
            cx = int(start + col * spacing)
            logo = Image.open(LOGOS / f"{slug}.png").convert("RGBA").resize(
                (tile, tile), Image.LANCZOS
            )
            stack_img.paste(logo, (cx - tile // 2, top), logo)
            sd.text((cx, top + tile + 14), label, font=label_font, fill=INK, anchor="ma")
    stack_img.save(STACK_OUT)
    print(f"wrote {STACK_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
