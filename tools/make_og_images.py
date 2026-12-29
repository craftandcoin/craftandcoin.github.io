#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate 1200x630 Open Graph / social preview images for Craft & Coin.

Optional local asset tool: needs Pillow plus the Noto CJK / Liberation fonts.
build.py itself has zero third-party dependencies. The generated PNGs live in
static/assets/img/og/ and are committed with the site, so the build never has
to run this script.

Outputs:
    default-ko.png, default-en.png
    korea-hidden-blue-ocean-special-cleaning-and-ac-ko.png
    korea-hidden-blue-ocean-special-cleaning-and-ac-en.png

Other languages fall back to these via build.py's og_image_for().

Usage:
    python3 tools/make_og_images.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "static" / "assets" / "img" / "og"
OUT_DIR.mkdir(parents=True, exist_ok=True)
LOGO_PATH = ROOT / "static" / "assets" / "img" / "brand" / "logo-monogram-512.png"

_cfg = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
DOMAIN = _cfg.get("custom_domain") or "craft.semihlee.com"

W, H = 1200, 630
IVORY = (250, 246, 239)
ESPRESSO = (35, 31, 29)
INK = (35, 31, 29)
MUTED = (124, 111, 98)
BRASS = (196, 154, 82)
BRASS_DEEP = (107, 81, 36)
SAND = (244, 236, 221)

CJK_SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
CJK_SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
SERIF_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if " " not in paragraph:
            # character-based wrap (Korean, CJK)
            current = ""
            for ch in paragraph:
                trial = current + ch
                if draw.textlength(trial, font=fnt) <= max_width or not current:
                    current = trial
                else:
                    lines.append(current)
                    current = ch
            lines.append(current)
            continue
        current = ""
        for word in paragraph.split(" "):
            trial = (current + " " + word).strip()
            if draw.textlength(trial, font=fnt) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def draw_lines(draw, lines, fnt, x, y, fill, line_height, max_lines=None):
    if max_lines:
        lines = lines[:max_lines]
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_height
    return y


def base_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), IVORY)
    draw = ImageDraw.Draw(img)
    # soft brass glow at the right
    draw.ellipse((760, -220, 1500, 520), fill=(246, 238, 222))
    draw.rectangle((0, H - 138, W, H), fill=ESPRESSO)
    # thin brass rule under the top bar
    draw.rectangle((72, 150, 112, 154), fill=BRASS)
    return img, draw


def draw_brand(draw: ImageDraw.ImageDraw, img: Image.Image):
    if LOGO_PATH.is_file():
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((78, 78), Image.LANCZOS)
        img.paste(logo, (72, 52), logo)
    draw.text((166, 58), "Craft & Coin", font=font(SERIF_BOLD, 40), fill=ESPRESSO)
    draw.text((168, 108), "REAL WORK  ·  HONEST MONEY", font=font(SANS_BOLD, 15), fill=BRASS_DEEP)


def draw_footer(draw: ImageDraw.ImageDraw, left: str, right: str):
    draw.text((72, H - 94), left, font=font(SANS_BOLD, 22), fill=BRASS)
    tw = draw.textlength(right, font=font(SANS_REG, 20))
    draw.text((W - 72 - tw, H - 92), right, font=font(SANS_REG, 20), fill=(216, 203, 182))


def make_card(filename: str, eyebrow: str, title: str, subtitle: str, lang: str, badge: str = ""):
    img, draw = base_canvas()
    draw_brand(draw, img)

    ey_font = font(CJK_SANS if lang == "ko" else SANS_BOLD, 22)
    draw.text((72, 186), eyebrow.upper() if lang != "ko" else eyebrow, font=ey_font, fill=BRASS_DEEP)

    title_font = font(CJK_SERIF if lang == "ko" else SERIF_BOLD, 56 if lang == "ko" else 54)
    lines = wrap(draw, title, title_font, 1050)
    y = draw_lines(draw, lines, title_font, 72, 228, INK, 74 if lang == "ko" else 66, max_lines=4)

    sub_font = font(CJK_SANS if lang == "ko" else SANS_REG, 24)
    sub_lines = wrap(draw, subtitle, sub_font, 980)
    draw_lines(draw, sub_lines, sub_font, 72, y + 22, MUTED, 34, max_lines=2)

    if badge:
        f = font(SERIF_BOLD, 78)
        tw = draw.textlength(badge, font=f)
        draw.text((W - 90 - tw, H - 232), badge, font=f, fill=(232, 219, 196))

    draw_footer(draw, DOMAIN, "craft & coin" if lang == "ko" else "Craft & Coin")
    img.save(OUT_DIR / filename, "PNG", optimize=True)
    print("wrote", OUT_DIR / filename)


def main() -> None:
    slug = "korea-hidden-blue-ocean-special-cleaning-and-ac"

    # Default cards
    make_card(
        "default-ko.png",
        "Craft & Coin · 크래프트 앤 코인",
        "남이 안 해서 되는 일, 정직하게 버는 돈",
        "남들이 꺼리는 일과 소자본 사업의 현실을 과장 없이 이야기합니다.",
        "ko",
    )
    make_card(
        "default-en.png",
        "Craft & Coin",
        "The work others avoid — and the honest money in it",
        "Real side incomes, blue-ocean trades and a philosophy of work: costs, earnings and rules checked without hype.",
        "en",
    )

    # Post #1 cards
    make_card(
        f"{slug}-ko.png",
        "블루오션 직업·사업 · No. 01",
        "닫힌 문을 여는 사람들 — 특수청소·고독사 현장 정리와 에어컨 분해 청소",
        "남이 안 해서 되는 블루오션과 존엄의 철학",
        "ko",
        badge="01",
    )
    make_card(
        f"{slug}-en.png",
        "Blue-Ocean Trades · No. 01",
        "The People Who Open Closed Doors — Special Cleaning and AC Deep Cleaning in Korea",
        "A blue ocean made of what others avoid, and the philosophy of dignity.",
        "en",
        badge="01",
    )


if __name__ == "__main__":
    main()
