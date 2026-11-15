"""Shared branded QR code generator for both the web server and setup wizard."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import qrcode

NAVY = (26, 42, 66)
GOLD = (184, 148, 69)


def _draw_globe_badge_icon(draw, cx: float, cy: float, r: float, color: tuple) -> None:
    """Simple globe glyph (meridian + equator) for the Public HTTPS badge."""
    lw = max(1, int(r * 0.2))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=lw)
    draw.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=color, width=lw)
    draw.line([cx - r, cy, cx + r, cy], fill=color, width=lw)


def _draw_signal_badge_icon(draw, cx: float, cy: float, r: float, color: tuple) -> None:
    """Simple ascending signal-bars glyph for the Local Wi-Fi badge."""
    bar_w = max(2, r * 0.34)
    gap = bar_w * 0.45
    heights = [r * 0.7, r * 1.15, r * 1.6]
    total_w = bar_w * 3 + gap * 2
    x0 = cx - total_w / 2
    base_y = cy + r * 0.55
    for i, h in enumerate(heights):
        x1 = x0 + i * (bar_w + gap)
        x2 = x1 + bar_w
        y1 = base_y - h
        radius = min(bar_w * 0.4, h * 0.4)
        draw.rounded_rectangle([x1, y1, x2, base_y], radius=radius, fill=color)


def build_branded_qr(
    url: str,
    network: str = "public",
    *,
    app_root: Optional[Path] = None,
    logo_rel_path: str = "",
) -> bytes:
    """Generate a high-detail branded PNG QR code with rounded modules, gold eyes, and church logo."""
    from PIL import Image, ImageDraw
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.colormasks import SolidFillColorMask
    from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_Q,
        box_size=14,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=RoundedModuleDrawer(radius_ratio=0.6),
        color_mask=SolidFillColorMask(back_color=(255, 255, 255), front_color=NAVY),
    ).convert("RGBA")

    draw = ImageDraw.Draw(img)
    bs, border, n = qr.box_size, qr.border, qr.modules_count
    corner_radius = int(bs * 1.2)

    for col, row in [(0, 0), (n - 7, 0), (0, n - 7)]:
        x1 = (col + border) * bs
        y1 = (row + border) * bs
        x2 = x1 + 7 * bs
        y2 = y1 + 7 * bs

        draw.rectangle([x1, y1, x2, y2], fill=(255, 255, 255, 255))
        draw.rounded_rectangle([x1, y1, x2, y2], radius=corner_radius, fill=GOLD)
        draw.rounded_rectangle(
            [x1 + bs, y1 + bs, x1 + 6 * bs, y1 + 6 * bs],
            radius=corner_radius * 0.7,
            fill=(255, 255, 255, 255),
        )
        draw.rounded_rectangle(
            [x1 + 2 * bs, y1 + 2 * bs, x1 + 5 * bs, y1 + 5 * bs],
            radius=corner_radius * 0.4,
            fill=GOLD,
        )

    custom_logo = (app_root / logo_rel_path) if (app_root and logo_rel_path) else None
    if custom_logo and custom_logo.exists():
        logo_path = custom_logo
    else:
        logo_path = Path(__file__).parent / "pca-logo-white-small.webp"

    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGBA")
        w, _ = img.size

        logo_w = int(w * 0.20)
        logo_h = int(logo_w * 6 / 5)
        logo = logo.resize((logo_w, logo_h), Image.Resampling.LANCZOS)

        cx, cy = w // 2, w // 2
        logo_radius = int(logo_w * 0.25)

        buf_half_w = logo_w // 2 + int(logo_w * 0.15)
        buf_half_h = logo_h // 2 + int(logo_h * 0.15)
        draw.rounded_rectangle(
            [cx - buf_half_w, cy - buf_half_h, cx + buf_half_w, cy + buf_half_h],
            radius=logo_radius,
            fill=(255, 255, 255, 255),
        )

        inner_half_w = logo_w // 2 + int(logo_w * 0.06)
        inner_half_h = logo_h // 2 + int(logo_h * 0.06)
        draw.rounded_rectangle(
            [cx - inner_half_w, cy - inner_half_h, cx + inner_half_w, cy + inner_half_h],
            radius=logo_radius * 0.8,
            fill=(*NAVY, 255),
        )

        img.paste(logo, (cx - logo_w // 2, cy - logo_h // 2), logo)

        badge_r = max(11, int(logo_w * 0.20))
        ring_w = max(2, int(badge_r * 0.18))
        badge_r_total = badge_r + ring_w
        badge_cx = cx + buf_half_w - badge_r_total
        badge_cy = cy + buf_half_h - badge_r_total
        draw.ellipse(
            [badge_cx - badge_r_total, badge_cy - badge_r_total,
             badge_cx + badge_r_total, badge_cy + badge_r_total],
            fill=(255, 255, 255, 255),
        )
        draw.ellipse(
            [badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r],
            fill=(*NAVY, 255),
        )
        icon_r = badge_r * 0.6
        white = (255, 255, 255)
        if network == "lan":
            _draw_signal_badge_icon(draw, badge_cx, badge_cy, icon_r, white)
        else:
            _draw_globe_badge_icon(draw, badge_cx, badge_cy, icon_r, white)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
