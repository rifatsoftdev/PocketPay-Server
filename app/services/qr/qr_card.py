import io
from decimal import Decimal
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import qrcode
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

S = 2  # supersampling: 2x draw kore choto korle edge smooth hoy
W, H = 900, 1200

BLUE, DEEP, INK = "#2457F5", "#0B1F66", "#0E1630"
MUTED, TINT, MINT = "#66708A", "#EAF0FF", "#3DE0B0"

# qr_card.py is in app/services/qr; static assets live at the project root.
LOGO_PATH = Path(__file__).resolve().parents[3] / "static" / "image" / "pocketpay200x200.png"

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"


def _font(size: int, bold: bool = False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(FONT_DIR + name, size * S)
    except OSError:
        return ImageFont.load_default(size * S)


def _box(*v):
    return tuple(int(n * S) for n in v)


def _text(draw, x, y, text, size, fill, bold=False, max_width=640):
    """Centered text; boro hole font choto hoy, tarpor '…' diye kata hoy."""
    font = _font(size, bold)
    while draw.textlength(text, font=font) > max_width * S and size > 20:
        size -= 2
        font = _font(size, bold)
    if draw.textlength(text, font=font) > max_width * S:
        while text and draw.textlength(text + "…", font=font) > max_width * S:
            text = text[:-1]
        text += "…"
    draw.text((x * S, y * S), text, font=font, fill=fill, anchor="mm")


def _draw_qr(draw, data: str, left: int, top: int, area: int):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(data)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    cell = (area * S) // n
    ox = left * S + (area * S - cell * n) // 2
    oy = top * S + (area * S - cell * n) // 2

    def is_eye(r, c):
        return (r < 7 and (c < 7 or c >= n - 7)) or (r >= n - 7 and c < 7)

    pad = 0
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark and not is_eye(r, c):
                x, y = ox + c * cell, oy + r * cell
                draw.rounded_rectangle(
                    (x + pad, y + pad, x + cell - pad, y + cell - pad),
                    radius=cell * 0.25, fill=INK,
                )

    # Tinta corner "eye"
    for r, c in ((0, 0), (0, n - 7), (n - 7, 0)):
        x, y = ox + c * cell, oy + r * cell
        for inset, color, radius in ((0, DEEP, 1.1), (1, "white", 0.6), (2, DEEP, 0.4)):
            draw.rounded_rectangle(
                (x + inset * cell, y + inset * cell,
                 x + (7 - inset) * cell - 1, y + (7 - inset) * cell - 1),
                radius=radius * cell, fill=color,
            )


def _draw_logo(canvas, draw):
    """static/logo.png center e boshay; load na hole 'P' dekhay."""
    try:
        with Image.open(LOGO_PATH) as img:
            logo = img.convert("RGBA")
    except OSError as exc:
        print(f"Logo load failed: {exc}")
        draw.rounded_rectangle(_box(408, 653, 492, 737), radius=24 * S, fill=BLUE)
        _text(draw, 450, 695, "P", 50, "white", bold=True)
        return

    # Ratio thik rekhe 84x84 box er vitore fit kora
    size = 84 * S
    scale = size / max(logo.size)
    logo = logo.resize(
        (max(1, round(logo.width * scale)), max(1, round(logo.height * scale))),
        Image.Resampling.LANCZOS,
    )
    pos = (450 * S - logo.width // 2, 695 * S - logo.height // 2)
    canvas.paste(logo, pos, logo)  # transparent background support


def _draw_avatar(canvas, draw, full_name: str, profile_image_url: str | None):
    """Profile URL thakle image dekhao; load na hole initials fallback."""
    outer = _box(382, 128, 518, 264)
    inner = _box(391, 137, 509, 255)
    draw.ellipse(outer, fill="white")

    if profile_image_url:
        try:
            parsed = urlparse(profile_image_url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError("Invalid profile image URL")
            response = requests.get(profile_image_url, timeout=4, stream=True)
            response.raise_for_status()
            content = response.raw.read(5 * 1024 * 1024 + 1)
            if len(content) > 5 * 1024 * 1024:
                raise ValueError("Profile image is too large")
            with Image.open(io.BytesIO(content)) as source:
                avatar = source.convert("RGB")
            avatar = ImageOps.fit(avatar, (inner[2] - inner[0], inner[3] - inner[1]), Image.Resampling.LANCZOS)
            mask = Image.new("L", avatar.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, avatar.width - 1, avatar.height - 1), fill=255)
            canvas.paste(avatar, (inner[0], inner[1]), mask)
            return
        except (requests.RequestException, OSError, ValueError) as exc:
            print(f"Profile image load failed: {exc}")

    draw.ellipse(inner, fill=DEEP)
    initials = "".join(part[0] for part in (full_name or "").split()[:2]).upper() or "P"
    _text(draw, 450, 196, initials, 44, "white", bold=True)


def render_qr_card(
    full_name: str,
    email: str,
    data: str,
    profile_image_url: str | None = None,
    amount: Optional[Decimal] = None
) -> bytes:
    canvas = Image.new("RGB", (W * S, H * S), BLUE)
    draw = ImageDraw.Draw(canvas)

    # Background: kona theke boro ring
    for r, color in ((430, "#3466F7"), (320, BLUE), (210, "#3466F7"), (110, BLUE)):
        draw.ellipse(_box(W - r, -r, W + r, r), fill=color)
        draw.ellipse(_box(-r, H - r, r, H + r), fill=color)

    # Brand
    _text(draw, 450, 75, "PocketPay", 46, "white", bold=True)

    # Ticket card
    draw.rounded_rectangle(_box(65, 196, 835, 1110), radius=48 * S, fill="white")

    # Avatar (card-er upore vasche)
    _draw_avatar(canvas, draw, full_name, profile_image_url)

    _text(draw, 450, 308, full_name or "PocketPay user", 40, INK, bold=True)
    _text(draw, 450, 354, email, 24, MUTED)

    # QR frame
    draw.rounded_rectangle(_box(150, 395, 750, 995), radius=36 * S,
                           fill="white", outline=TINT, width=4 * S)
    _draw_qr(draw, data, 185, 430, 530)

    # Center logo
    draw.rounded_rectangle(_box(400, 645, 500, 745), radius=30 * S, fill="white")
    _draw_logo(canvas, draw)

    # Ticket notch + dashed line
    for x in (65, 835):
        draw.ellipse(_box(x - 24, 1001, x + 24, 1049), fill=BLUE)
    for x in range(110, 790, 24):
        draw.line(_box(x, 1025, x + 12, 1025), fill="#C9D3EA", width=3 * S)

    if amount is not None:
        _text(draw, 450, 1069, f"BDT {amount:,.2f}", 40, BLUE, bold=True)
    else:
        _text(draw, 450, 1069, "Scan to pay with PocketPay", 28, INK, bold=True)

    _text(draw, 450, 1155,
          "Scan with the PocketPay app" if amount is not None else "Enter the amount after scanning",
          24, "white")

    buffer = io.BytesIO()
    canvas.resize((W, H), Image.Resampling.LANCZOS).save(buffer, "PNG", optimize=True)

    return buffer.getvalue()
