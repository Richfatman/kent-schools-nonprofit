"""
qr_generator.py
Generate printable QR code poster PDFs for DonorsChoose teacher projects.

Each poster includes:
  - School name, teacher name, grade level
  - 1-sentence literacy need description
  - QR code linking directly to the teacher's DonorsChoose project
  - "Scan to fund books for [X] students" call to action

Usage:
    python src/qr_generator.py                      # use synthetic demo data
    python src/qr_generator.py --csv path/to/file   # use real teacher CSV
"""

import argparse
import io
import sys
from pathlib import Path

try:
    import qrcode
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Install missing packages: pip install qrcode pillow")

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.utils import ImageReader
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("Warning: reportlab not installed. PNG posters will be generated instead.")
    print("Install with: pip install reportlab")

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
POSTERS_DIR = PROJECT_ROOT / "posters"
POSTERS_DIR.mkdir(exist_ok=True)

# ── Colour scheme ──────────────────────────────────────────────────────────────
BRAND_BLUE = (31, 73, 125)      # dark navy
BRAND_ORANGE = (224, 123, 57)   # warm orange
BRAND_LIGHT = (245, 245, 245)   # near-white background
TEXT_DARK = (30, 30, 30)


def make_qr(url: str, box_size: int = 10, border: int = 2) -> Image.Image:
    """Generate a QR code PIL Image for the given URL."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def _pil_text_multiline(draw, text, xy, font, fill, max_width):
    """Word-wrap *text* to fit within *max_width* pixels."""
    words = text.split()
    lines = []
    current = []
    for word in words:
        test = " ".join(current + [word])
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current.append(word)
        else:
            if current:
                lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))

    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        bbox = draw.textbbox((0, 0), line, font=font)
        y += (bbox[3] - bbox[1]) + 6
    return y


def generate_png_poster(teacher: dict, output_path: Path) -> Path:
    """
    Generate a PNG poster (fallback when reportlab is not available).
    Returns the path to the created file.
    """
    W, H = 800, 1100
    img = Image.new("RGB", (W, H), color=BRAND_LIGHT)
    draw = ImageDraw.Draw(img)

    # Header bar
    draw.rectangle([(0, 0), (W, 120)], fill=BRAND_BLUE)
    draw.rectangle([(0, 120), (W, 130)], fill=BRAND_ORANGE)

    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        font_xs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except OSError:
        font_large = font_med = font_sm = font_xs = ImageFont.load_default()

    # Header text
    draw.text((W // 2, 30), "FUND A CLASSROOM", font=font_large, fill="white", anchor="mm")
    draw.text((W // 2, 80), "Kent School District • Kent, WA", font=font_sm, fill=(200, 220, 255), anchor="mm")

    # School + teacher
    y = 155
    draw.text((W // 2, y), teacher.get("school_name", ""), font=font_med, fill=BRAND_BLUE, anchor="mm")
    y += 40
    teacher_name = f"{teacher.get('teacher_first', '')} {teacher.get('teacher_last', '')}".strip()
    draw.text((W // 2, y), f"Teacher: {teacher_name}", font=font_sm, fill=TEXT_DARK, anchor="mm")

    # Project title
    y += 50
    draw.rectangle([(40, y - 8), (W - 40, y + 60)], fill=(230, 240,255), outline=BRAND_BLUE, width=2)
    y += 5
    y = _pil_text_multiline(draw, teacher.get("project_title", ""), (60, y), font_sm, TEXT_DARK, W - 120)

    # Literacy stat
    y += 20
    stat_box_y = y
    draw.rectangle([(40, stat_box_y), (W - 40, stat_box_y + 100)], fill=(255, 240, 220), outline=BRAND_ORANGE, width=2)
    y = stat_box_y + 12
    y = _pil_text_multiline(
        draw,
        "A child who can't read by 3rd grade is 4x less likely to graduate.\n"
        "In Kent Meridian's feeder schools, 86% of students are minorities\n"
        "and 69% live in poverty — compounding that risk dramatically.",
        (55, y), font_xs, (100, 60, 20), W - 110
    )

    # QR code
    qr_size = 260
    y_qr = max(y + 30, 600)
    qr_img = make_qr(teacher.get("project_url", "https://www.donorschoose.org"))
    qr_img = qr_img.resize((qr_size, qr_size), Image.LANCZOS)
    qr_x = (W - qr_size) // 2
    img.paste(qr_img, (qr_x, y_qr))

    # CTA below QR
    y_cta = y_qr + qr_size + 20
    n_students = teacher.get("students_affected", "")
    cta = f"Scan to fund books for {n_students} students" if n_students else "Scan to donate directly to this classroom"
    draw.text((W // 2, y_cta), cta, font=font_med, fill=BRAND_ORANGE, anchor="mm")

    # Funding progress
    cost = teacher.get("project_cost", 0)
    donated = teacher.get("total_donations", 0)
    if cost and cost > 0:
        y_prog = y_cta + 40
        draw.text((W // 2, y_prog), f"${donated:,.0f} raised of ${cost:,.0f} goal", font=font_sm, fill=TEXT_DARK, anchor="mm")
        bar_x, bar_y, bar_w, bar_h = 100, y_prog + 28, W - 200, 18
        draw.rectangle([(bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h)], fill=(220, 220, 220), outline=(180, 180, 180))
        pct = min(1.0, donated / cost)
        draw.rectangle([(bar_x, bar_y), (bar_x + int(bar_w * pct), bar_y + bar_h)], fill=(46, 204, 113))

    # Footer
    draw.rectangle([(0, H - 60), (W, H)], fill=BRAND_BLUE)
    draw.text((W // 2, H - 30), "donorschoose.org  •  Every dollar goes to the classroom", font=font_xs, fill="white", anchor="mm")

    img.save(output_path, "PNG", dpi=(150, 150))
    return output_path


def generate_pdf_poster(teacher: dict, output_path: Path) -> Path:
    """
    Generate a letter-size PDF poster using reportlab.
    Returns the path to the created file.
    """
    c = rl_canvas.Canvas(str(output_path), pagesize=letter)
    W, H = letter  # 612 x 792 points

    # Header background
    c.setFillColorRGB(*[x / 255 for x in BRAND_BLUE])
    c.rect(0, H - 100, W, 100, fill=1, stroke=0)

    # Orange accent stripe
    c.setFillColorRGB(*[x / 255 for x in BRAND_ORANGE])
    c.rect(0, H - 108, W, 8, fill=1, stroke=0)

    # Header text
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(W / 2, H - 45, "FUND A CLASSROOM")
    c.setFont("Helvetica", 14)
    c.drawCentredString(W / 2, H - 72, "Kent School District  •  Kent, WA")

    # School + teacher
    c.setFillColorRGB(*[x / 255 for x in BRAND_BLUE])
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(W / 2, H - 135, teacher.get("school_name", ""))

    c.setFillColorRGB(*[x / 255 for x in TEXT_DARK])
    c.setFont("Helvetica", 14)
    teacher_name = f"{teacher.get('teacher_first', '')} {teacher.get('teacher_last', '')}".strip()
    c.drawCentredString(W / 2, H - 160, f"Teacher: {teacher_name}")

    # Project title box
    c.setStrokeColorRGB(*[x / 255 for x in BRAND_BLUE])
    c.setFillColorRGB(0.90, 0.94, 1.0)
    c.roundRect(40, H - 240, W - 80, 65, 6, fill=1, stroke=1)
    c.setFillColorRGB(*[x / 255 for x in TEXT_DARK])
    c.setFont("Helvetica-Bold", 13)
    title = teacher.get("project_title", "")
    # Simple wrap
    if len(title) > 55:
        mid = title[:55].rfind(" ")
        line1, line2 = title[:mid], title[mid + 1:]
        c.drawCentredString(W / 2, H - 200, line1)
        c.drawCentredString(W / 2, H - 218, line2)
    else:
        c.drawCentredString(W / 2, H - 210, title)

    # Literacy stat box
    c.setStrokeColorRGB(*[x / 255 for x in BRAND_ORANGE])
    c.setFillColorRGB(1.0, 0.95, 0.88)
    c.roundRect(40, H - 340, W - 80, 90, 6, fill=1, stroke=1)
    c.setFillColorRGB(0.39, 0.24, 0.08)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(W / 2, H - 268, "A child who can't read by 3rd grade is 4x less likely to graduate.")
    c.setFont("Helvetica", 10)
    c.drawCentredString(W / 2, H - 285, "86% of Kent Meridian students are minorities. 69% live in poverty.")
    c.drawCentredString(W / 2, H - 300, "The research is unambiguous — early literacy funding saves lives.")

    # QR code
    qr_img = make_qr(teacher.get("project_url", "https://www.donorschoose.org"))
    qr_buf = io.BytesIO()
    qr_img.save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_size = 2.2 * inch
    qr_x = (W - qr_size) / 2
    qr_y = H - 580
    c.drawImage(ImageReader(qr_buf), qr_x, qr_y, width=qr_size, height=qr_size)

    # CTA
    c.setFillColorRGB(*[x / 255 for x in BRAND_ORANGE])
    c.setFont("Helvetica-Bold", 16)
    n_students = teacher.get("students_affected", "")
    cta = f"Scan to fund books for {n_students} students" if n_students else "Scan to donate directly to this classroom"
    c.drawCentredString(W / 2, qr_y - 28, cta)

    # Funding progress bar
    cost = teacher.get("project_cost", 0)
    donated = teacher.get("total_donations", 0)
    if cost and cost > 0:
        c.setFillColorRGB(*[x / 255 for x in TEXT_DARK])
        c.setFont("Helvetica", 11)
        c.drawCentredString(W / 2, qr_y - 55, f"${donated:,.0f} raised of ${cost:,.0f} goal")
        bar_x, bar_y, bar_w, bar_h = 80, qr_y - 82, W - 160, 12
        c.setFillColorRGB(0.85, 0.85, 0.85)
        c.rect(bar_x, bar_y, bar_w, bar_h, fill=1, stroke=0)
        pct = min(1.0, donated / cost)
        c.setFillColorRGB(0.18, 0.80, 0.44)
        c.rect(bar_x, bar_y, bar_w * pct, bar_h, fill=1, stroke=0)

    # Footer
    c.setFillColorRGB(*[x / 255 for x in BRAND_BLUE])
    c.rect(0, 0, W, 45, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica", 10)
    c.drawCentredString(W / 2, 16, "donorschoose.org  •  Every dollar goes directly to the classroom")

    c.save()
    return output_path


def generate_poster(teacher: dict) -> Path:
    """
    Generate a poster (PDF if reportlab available, PNG otherwise).
    Returns the output path.
    """
    last = teacher.get("teacher_last", "teacher").replace(" ", "_").lower()
    school_short = (
        teacher.get("school_name", "school")
        .replace(" Elementary School", "")
        .replace(" Middle School", "")
        .replace(" ", "_")
        .lower()
    )
    if REPORTLAB_AVAILABLE:
        out_path = POSTERS_DIR / f"poster_{school_short}_{last}.pdf"
        return generate_pdf_poster(teacher, out_path)
    else:
        out_path = POSTERS_DIR / f"poster_{school_short}_{last}.png"
        return generate_png_poster(teacher, out_path)


def load_teacher_csv(csv_path: Path) -> list[dict]:
    df = pd.read_csv(csv_path)
    return df.to_dict(orient="records")


def demo_teachers() -> list[dict]:
    return [
        {
            "school_name": "East Hill Elementary School",
            "teacher_first": "Maria",
            "teacher_last": "Gonzalez",
            "project_title": "Books for Every Reader: A Diverse Classroom Library",
            "project_url": "https://www.donorschoose.org/project/books-for-every-reader/",
            "project_cost": 485.00,
            "total_donations": 120.00,
            "students_affected": 28,
        },
        {
            "school_name": "Meadow Ridge Elementary School",
            "teacher_first": "James",
            "teacher_last": "Washington",
            "project_title": "Leveled Readers for Struggling 3rd Graders",
            "project_url": "https://www.donorschoose.org/project/leveled-readers/",
            "project_cost": 620.00,
            "total_donations": 200.00,
            "students_affected": 24,
        },
        {
            "school_name": "Neely O'Brien Elementary School",
            "teacher_first": "Priya",
            "teacher_last": "Sharma",
            "project_title": "Decodable Books for Phonics Instruction",
            "project_url": "https://www.donorschoose.org/project/decodable-books/",
            "project_cost": 390.00,
            "total_donations": 390.00,
            "students_affected": 22,
        },
        {
            "school_name": "Mill Creek Middle School",
            "teacher_first": "David",
            "teacher_last": "Kim",
            "project_title": "Independent Reading: Building Fluency in 6th Grade",
            "project_url": "https://www.donorschoose.org/project/independent-reading/",
            "project_cost": 750.00,
            "total_donations": 310.00,
            "students_affected": 65,
        },
    ]


def main():
    parser = argparse.ArgumentParser(description="Generate QR code poster PDFs for DonorsChoose teacher projects.")
    parser.add_argument("--csv", type=Path, default=None, help="Path to teacher CSV (optional; uses demo data if not provided)")
    args = parser.parse_args()

    if args.csv:
        teachers = load_teacher_csv(args.csv)
        print(f"Loaded {len(teachers)} teachers from {args.csv}")
    else:
        teachers = demo_teachers()
        print(f"Using {len(teachers)} demo teachers (no CSV provided)")

    for teacher in teachers:
        out = generate_poster(teacher)
        fmt = "PDF" if REPORTLAB_AVAILABLE else "PNG"
        print(f"  [{fmt}] {out.name}  → {teacher.get('school_name', '')} — {teacher.get('teacher_last', '')}")

    print(f"\nPosters saved to: {POSTERS_DIR}/")


if __name__ == "__main__":
    main()
