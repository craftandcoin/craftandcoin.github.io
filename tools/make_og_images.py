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
    turkey-kalayci-tin-plating-coppersmith-philosophy-ko.png / -en.png
    latin-america-hidden-low-capital-trades-ko.png / -en.png
    japan-kintsugi-and-aging-society-repair-trades-ko.png / -en.png
    mumbai-dabbawala-six-sigma-logistics-philosophy-ko.png / -en.png
    europe-ebike-mechanic-shortage-blue-ocean-craft-ko.png / -en.png
    north-america-dryer-vent-and-trash-bin-cleaning-subscription-ko.png / -en.png
    kenya-off-grid-solar-technicians-energy-craft-ko.png / -en.png
    vietnam-shoe-spa-and-24h-motorbike-repair-trust-economy-ko.png / -en.png
    germany-chimney-sweep-schornsteinfeger-energy-consultant-ko.png / -en.png
    australia-mobile-dog-grooming-van-routing-economics-ko.png / -en.png
    uk-master-thatcher-roof-craft-shortage-and-two-year-wait-ko.png / -en.png
    sweden-appliance-repair-rut-tax-deduction-circular-economy-ko.png / -en.png
    switzerland-mechanical-watchmaker-horology-apprenticeship-shortage-ko.png / -en.png
    mobile-knife-and-salon-shear-sharpening-economics-ko.png / -en.png
    france-stonemason-notre-dame-effect-heritage-craft-ko.png / -en.png
    italy-cremona-violin-luthier-unesco-apprenticeship-ko.png / -en.png
    morocco-fez-zellige-mosaic-artisan-clay-and-export-ko.png / -en.png
    finland-sauna-builder-craft-law-change-and-export-boom-ko.png / -en.png
    netherlands-windmill-maker-molenmaker-fifty-year-cycle-shortage-ko.png / -en.png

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
SERIF_REG = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _cmap(path: str) -> set[int] | None:
    """Character code points covered by a font (None when fontTools is absent)."""
    try:
        from fontTools.ttLib import TTFont

        return set(TTFont(path).getBestCmap().keys())
    except Exception:
        return None


class FallbackFont:
    """Primary CJK font with a Latin fallback for glyphs the CJK font lacks
    (e.g. Turkish 'ı', 'ğ', 'ş' inside Korean titles)."""

    def __init__(self, primary_path: str, fallback_path: str, size: int):
        self.primary = font(primary_path, size)
        self.fallback = font(fallback_path, size)
        self.primary_cmap = _cmap(primary_path)
        self.size = size

    def runs(self, text: str) -> list[tuple[ImageFont.FreeTypeFont, str]]:
        out: list[tuple[ImageFont.FreeTypeFont, str]] = []
        cur = ""
        cur_font: ImageFont.FreeTypeFont | None = None
        for ch in text:
            f = self.primary if (self.primary_cmap is None or ord(ch) in self.primary_cmap) else self.fallback
            if cur_font is not None and f is not cur_font:
                out.append((cur_font, cur))
                cur = ""
            cur_font = f
            cur += ch
        if cur and cur_font is not None:
            out.append((cur_font, cur))
        return out


def text_length(draw: ImageDraw.ImageDraw, text: str, fnt) -> float:
    if isinstance(fnt, FallbackFont):
        return sum(draw.textlength(run, font=f) for f, run in fnt.runs(text))
    return draw.textlength(text, font=fnt)


def draw_text(draw: ImageDraw.ImageDraw, xy, text: str, fnt, fill) -> None:
    if isinstance(fnt, FallbackFont):
        x, y = xy
        # Align mixed fonts on a shared baseline so fallback glyphs sit level
        # with the CJK characters around them.
        baseline = y + fnt.primary.getmetrics()[0]
        for f, run in fnt.runs(text):
            draw.text((x, baseline), run, font=f, fill=fill, anchor="ls")
            x += draw.textlength(run, font=f)
    else:
        draw.text(xy, text, font=fnt, fill=fill)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if " " not in paragraph:
            # character-based wrap (Korean, CJK)
            current = ""
            for ch in paragraph:
                trial = current + ch
                if text_length(draw, trial, fnt) <= max_width or not current:
                    current = trial
                else:
                    lines.append(current)
                    current = ch
            lines.append(current)
            continue
        current = ""
        for word in paragraph.split(" "):
            trial = (current + " " + word).strip()
            if text_length(draw, trial, fnt) <= max_width or not current:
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
        draw_text(draw, (x, y), line, fnt, fill)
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

    if lang == "ko":
        ey_font = FallbackFont(CJK_SANS, SANS_REG, 22)
        sub_font = FallbackFont(CJK_SANS, SANS_REG, 24)
    else:
        ey_font = font(SANS_BOLD, 22)
        sub_font = font(SANS_REG, 24)
    draw_text(draw, (72, 186), eyebrow.upper() if lang != "ko" else eyebrow, ey_font, BRASS_DEEP)

    sizes = [56, 52, 48, 44, 40, 36] if lang == "ko" else [54, 50, 46, 42, 38, 34]
    sub_lines = wrap(draw, subtitle, sub_font, 980)[:2]
    title_font = None
    lines: list[str] = []
    line_height = 0
    for size in sizes:
        title_font = (
            FallbackFont(CJK_SERIF, SERIF_REG, size) if lang == "ko" else font(SERIF_BOLD, size)
        )
        lines = wrap(draw, title, title_font, 1050)
        natural = round(size * (74 / 56 if lang == "ko" else 66 / 54))
        # For 3+ line titles use a slightly tighter leading so the subtitle stays
        # above the dark footer band.
        line_height = min(natural, round(size * (1.25 if lang == "ko" else 1.22))) if len(lines) >= 3 else natural
        sub_y = 228 + len(lines) * line_height + 22
        sub_bottom = sub_y + (len(sub_lines) - 1) * 34 + 30
        if len(lines) <= 4 and sub_bottom <= H - 138 - 6:
            break
    y = draw_lines(draw, lines, title_font, 72, 228, INK, line_height, max_lines=4)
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

    # Posts #2–#4 cards (ko + en; other languages fall back to these)
    more_posts = [
        (
            "turkey-kalayci-tin-plating-coppersmith-philosophy",
            "02",
            "세계의 일과 철학 · No. 02",
            "World of Work & Philosophy · No. 02",
            "구리에 주석을 입히는 사람들 — 튀르키예의 칼라이즈(Kalaycı)와 세 대를 이어 쓰는 냄비",
            "The People Who Dress Copper in Tin — Türkiye's Kalaycı and the Pot That Outlives Three Generations",
            "칼라이즈 — 구리 냄비에 주석을 입히는 사람들",
            "Kalaycı — tin-plating copper, and the pricing power left in a fading craft.",
        ),
        (
            "latin-america-hidden-low-capital-trades",
            "03",
            "소자본·현실 부업 · No. 03",
            "Low-Capital Side Hustles · No. 03",
            "지붕 위의 물탱크, 골목의 재봉틀 — 라틴아메리카 도시가 숨긴 소자본의 기술들",
            "Rooftop Water Tanks and Alley Sewing Machines — The Hidden Low-Capital Trades of Latin American Cities",
            "물탱크 청소 · 타피세리아 · 재활용 협동조합",
            "Water-tank cleaning, tapicería and recycling cooperatives in the city.",
        ),
        (
            "japan-kintsugi-and-aging-society-repair-trades",
            "04",
            "블루오션 직업·사업 · No. 04",
            "Blue-Ocean Trades · No. 04",
            "금으로 이어 붙인 그릇, 다시 사람을 맞는 집 — 일본의 킨츠기와 초고령 사회의 수선·정리 서비스",
            "A Bowl Bound in Gold, a House That Welcomes People Again — Japan's Kintsugi and the Repair and Sorting Trades of a Super-Aged Society",
            "킨츠기 · 수선과 정리 — 초고령 사회의 수리 기술",
            "Kintsugi, repair and sorting — the trades a super-aged society is reopening.",
        ),
        (
            "mumbai-dabbawala-six-sigma-logistics-philosophy",
            "05",
            "세계의 일과 철학 · No. 05",
            "World of Work & Philosophy · No. 05",
            "정오에 닿는 도시락 — 뭄바이 다바왈라, 6시그마를 손으로 만드는 사람들",
            "Lunch That Arrives at Noon — Mumbai's Dabbawalas and the Six Sigma Built by Hand",
            "다바왈라 · 뭄바이 도시락 물류 — 하루 20만 개, 백만 건당 오류 3.4건",
            "Dabbawala · Mumbai tiffin logistics — 200,000 lunches a day, 3.4 errors per million.",
        ),
        (
            "europe-ebike-mechanic-shortage-blue-ocean-craft",
            "06",
            "블루오션 직업·사업 · No. 06",
            "Blue-Ocean Trades · No. 06",
            "고장 난 전기자전거를 고치는 손이 없다 — 유럽의 정비사 부족과 75유로짜리 손기술",
            "No Hands Left to Mend a Broken E-Bike — Europe's Mechanic Shortage and a €75-an-Hour Craft",
            "전기자전거 정비사 · 유럽의 사라진 손기술",
            "E-Bike Mechanic · Europe's missing craft, and the pay gap behind it.",
        ),
        (
            "north-america-dryer-vent-and-trash-bin-cleaning-subscription",
            "07",
            "소자본·현실 부업 · No. 07",
            "Low-Capital Side Hustles · No. 07",
            "보이지 않는 먼지를 대신 치우는 일 — 북미의 건조기 통풍구 청소와 쓰레기통 고압세척 구독",
            "Cleaning the Dust You Cannot See — Dryer Vent Care and Trash Bin Subscriptions in North America",
            "건조기 통풍구 청소 · 쓰레기통 고압세척 구독 — 매달 돌아오는 신뢰",
            "Dryer vent cleaning and bin-washing subscriptions — recurring trust, with honest numbers.",
        ),
        (
            "kenya-off-grid-solar-technicians-energy-craft",
            "08",
            "세계의 일과 철학 · No. 08",
            "World of Work & Philosophy · No. 08",
            "어두운 저녁을 켜는 손 — 케냐 오프그리드 태양광 기술자와 에너지의 손기술",
            "Hands That Keep the Evening Lit — Kenya's Off-Grid Solar Technicians and the Craft of Energy",
            "케냐 오프그리드 태양광 기술자 · 어두운 저녁을 켜는 일",
            "Kenya's off-grid solar technicians — the hands that turn light into evening study, cold drinks and income.",
        ),
        (
            "vietnam-shoe-spa-and-24h-motorbike-repair-trust-economy",
            "09",
            "소자본·현실 부업 · No. 09",
            "Low-Capital Side Hustles · No. 09",
            "비 오는 골목을 고치는 손 — 베트남 스니커즈 스파와 24시간 오토바이 수리점의 신뢰 경제",
            "Hands That Mend a Rainy Alley — Vietnam's Sneaker Spas and a 24-Hour Motorbike Repair Shop",
            "베트남 수리 경제 — 신뢰가 단골을 만든다",
            "Vietnam's repair economy — trust is what turns a customer into a regular.",
        ),
        (
            "germany-chimney-sweep-schornsteinfeger-energy-consultant",
            "10",
            "블루오션 직업·사업 · No. 10",
            "Blue-Ocean Trades · No. 10",
            "검은 실크햇의 에너지 컨설턴트 — 독일 굴뚝 청소부(Schornsteinfeger)가 기후 전환 시대에 살아남는 법",
            "The Energy Consultant in the Black Top Hat — How Germany's Chimney Sweeps Survive the Heating Transition",
            "독일 굴뚝 청소부 · 검은 모자의 에너지 컨설턴트",
            "Germany's chimney sweeps — from soot and luck to heat pumps and funding advice.",
        ),
        (
            "australia-mobile-dog-grooming-van-routing-economics",
            "11",
            "소자본·현실 부업 · No. 11",
            "Low-Capital Side Hustles · No. 11",
            "차고 앞에 차린 미용실 — 호주 모바일 반려견 그루밍의 동선 경제학",
            "A Grooming Salon at the Kerb — Why Australia's Mobile Dog Groomers Earn by Routing",
            "호주 모바일 반려견 그루밍 · 밴 한 대의 동선 경제학",
            "Mobile dog grooming in Australia — one van, and the route that decides the day.",
        ),
        (
            "uk-master-thatcher-roof-craft-shortage-and-two-year-wait",
            "12",
            "블루오션 직업·사업 · No. 12",
            "Blue-Ocean Trades · No. 12",
            "2년을 기다리는 지붕 — 영국 초가지붕 장인(Thatcher)이 사라지는 자리",
            "A Roof That Waits Two Years — The Vanishing Place of England's Master Thatchers",
            "영국 초가지붕 장인 · 2년 대기열의 기술",
            "England's thatchers — 60,000 roofs, 800 hands, and a school that closed in 2012.",
        ),
        (
            "sweden-appliance-repair-rut-tax-deduction-circular-economy",
            "13",
            "세계의 일과 철학 · No. 13",
            "World of Work & Philosophy · No. 13",
            "세액공제 50%가 닿지 않는 곳 — 스웨덴 가전 수리(RUT)의 수리 경제와 그 틈",
            "Where the 50% Tax Deduction Stops — Sweden's RUT Appliance-Repair Economy",
            "스웨덴 가전 수리 · RUT 50%와 순환 경제",
            "Sweden's RUT deduction — 50% of labour, and only about 200 kronor back on a 3,000-kronor repair.",
        ),
        (
            "switzerland-mechanical-watchmaker-horology-apprenticeship-shortage",
            "14",
            "세계의 일과 철학 · No. 14",
            "World of Work & Philosophy · No. 14",
            "0.01밀리미터의 손 — 스위스 시계공의 4년 도제와 시간을 다루는 기술",
            "Hands Accurate to 0.01 mm — The Four-Year Apprenticeship of a Swiss Watchmaker",
            "스위스 시계 장인 · 4년 도제와 0.01밀리미터",
            "Swiss watchmaking — CHF 6,145 median, apprentices paid 10–30% of it, and half who stay.",
        ),
        (
            "mobile-knife-and-salon-shear-sharpening-economics",
            "15",
            "소자본·현실 부업 · No. 15",
            "Low-Capital Side Hustles · No. 15",
            "차 한 대에 차린 숫돌 — 미국 모바일 칼·가위 갈이의 $0.50 원가와 동선의 경제학",
            "A Sharpening Stone in the Back of a Van — The $0.50 Cost and Route Economics of Mobile Knife and Shear Sharpening in America",
            "미국 모바일 칼 갈이 · $0.50의 재료비와 동선의 경제학",
            "Mobile knife sharpening in the US · A $0.50 cost and the economics of a route",
        ),
        (
            "france-stonemason-notre-dame-effect-heritage-craft",
            "16",
            "블루오션 직업·사업 · No. 16",
            "Blue-Ocean Trades · No. 16",
            "불타버린 성당이 되살린 손 — 프랑스 석공(Tailleur de pierre)의 '노트르담 효과'와 7,272명의 현실",
            "The Hands a Burnt Cathedral Brought Back — France's Stonemasons, the 'Notre-Dame Effect', and the Reality of 7,272 Workers",
            "프랑스 석공 장인 · 노트르담 효과와 7,272명의 손",
            "French stonemasons · The Notre-Dame effect and 7,272 pairs of hands",
        ),
        (
            "italy-cremona-violin-luthier-unesco-apprenticeship",
            "17",
            "세계의 일과 철학 · No. 17",
            "World of Work & Philosophy · No. 17",
            "1년에 세 대에서 여섯 대 — 크레모나 바이올린 장인(Liutaio)의 70개 나무 조각과 느림의 경제학",
            "Three to Six a Year — The Seventy Pieces of Wood and the Economics of Slowness of Cremona's Violin Makers (Liutaio)",
            "크레모나 바이올린 장인 · 1년에 3~6대, 70개의 나무 조각",
            "Cremona violin makers · Three to six a year and seventy pieces of wood",
        ),
        (
            "morocco-fez-zellige-mosaic-artisan-clay-and-export",
            "18",
            "세계의 일과 철학 · No. 18",
            "World of Work & Philosophy · No. 18",
            "회색 점토가 마르면 — 모로코 페즈 젤리즈 장인(Maâlem)의 14단계 손과 수출의 그늘",
            "When the Grey Clay Runs Dry — the Fourteen Hands of Fez's Zellige Makers (Maâlem) and the Shadow of Export",
            "모로코 페즈 젤리즈 · 회색 점토와 14단계의 손",
            "Fez zellige · Grey clay and fourteen hands",
        ),
        (
            "finland-sauna-builder-craft-law-change-and-export-boom",
            "19",
            "블루오션 직업·사업 · No. 19",
            "Blue-Ocean Trades · No. 19",
            "30제곱미터면 허가 없이 짓는다 — 핀란드 사우나 목수의 2025년 건축법과 12개국 수출",
            "Thirty Square Metres, No Permit Needed — Finland's Sauna Builders, the 2025 Construction Act and Twelve Export Markets",
            "핀란드 사우나 목수 · 30제곱미터의 법과 12개국 수출",
            "Finland's sauna builders · Thirty square metres and twelve export markets",
        ),
        (
            "netherlands-windmill-maker-molenmaker-fifty-year-cycle-shortage",
            "20",
            "세계의 일과 철학 · No. 20",
            "World of Work & Philosophy · No. 20",
            "2년을 기다린 날개살 — 네덜란드 풍차 복원공의 50년 주기와 1,200기 풍차의 시간",
            "Sail Beams That Waited Two Years — The Fifty-Year Cycle and Twelve Hundred Mills of the Netherlands' Molenmakers",
            "네덜란드 풍차 복원공 · 50년 주기와 새로운 날개살",
            "The Netherlands' windmill makers · A fifty-year cycle and new sail beams",
        ),
        (
            "portugal-cork-harvester-descorticador-nine-year-cycle",
            "21",
            "세계의 일과 철학 · No. 21",
            "World of Work & Philosophy · No. 21",
            "아홉 해마다 껍질을 벗기는 손 — 포르투갈 코르크 수확공(Descortiçador)의 150년 나무와 하루 100유로",
            "Hands That Strip the Bark Every Nine Years — Portugal's Cork Harvesters (Descortiçadores), the 150-Year Tree and €100 a Day",
            "포르투갈 코르크 수확공 · 아홉 해의 주기와 150년의 나무",
            "Portugal's cork harvesters · A nine-year cycle and a tree that lives 150 years",
        ),
        (
            "new-zealand-sheep-shearer-seasonal-visa-and-margin-squeeze",
            "22",
            "블루오션 직업·사업 · No. 22",
            "Blue-Ocean Trades · No. 22",
            "양털을 깎는 계절 노동자 — 뉴질랜드 양털 깎이(Shearer)의 새 계절 비자와 얇아지는 마진",
            "The Seasonal Hands That Shear the Flock — New Zealand's Sheep Shearers, the New Seasonal Visas and a Margin Squeeze",
            "뉴질랜드 양털 깎이 · 새 계절 비자와 훈련의 수익",
            "New Zealand's sheep shearers · New seasonal visas and the return on training",
        ),
        (
            "us-solar-panel-cleaning-subscription-pricing-and-margins",
            "23",
            "소자본·현실 부업 · No. 23",
            "Low-Capital Side Hustles · No. 23",
            "지붕 위의 먼지를 예약으로 씻는 일 — 미국 태양광 패널 청소의 패널당 가격과 60~70% 마진",
            "Washing Roof Dust by Subscription — Per-Panel Pricing and the 60–70% Margin of US Solar Panel Cleaning",
            "미국 태양광 패널 청소 · 패널당 가격과 구독의 경제학",
            "US solar panel cleaning · Per-panel pricing and the subscription economics",
        ),
        (
            "ecuador-montecristi-toquilla-panama-hat-weaver-fair-pay",
            "24",
            "세계의 일과 철학 · No. 24",
            "World of Work & Philosophy · No. 24",
            "$120의 손과 $5,000의 모자 — 에콰도르 몬테크리스티 토킬라 밀짚모자 장인의 유네스코 기술과 공정한 값",
            "The $120 Hands and the $5,000 Hat — Ecuador's Montecristi Toquilla Hat Weavers, Their UNESCO Craft and a Fair Price",
            "에콰도르 몬테크리스티 파나마모자 · $120의 손과 $5,000의 값",
            "Ecuador's Montecristi Panama hat weavers · $120 hands and a $5,000 hat",
        ),
        (
            "czech-bohemia-crystal-glassblower-moser-apprenticeship-crisis",
            "25",
            "세계의 일과 철학 · No. 25",
            "World of Work & Philosophy · No. 25",
            "식지 않는 용광로 앞의 10년 — 체코 모저(Moser) 유리 장인의 은퇴 물결과 5자리 교실",
            "Ten Years Before the Furnace — Czech Moser Glassworkers, Forty Retirements and Five School Seats",
            "체코 카를로비바리 모저 · 40명 은퇴와 10년의 도제",
            "Moser glassworks in Karlovy Vary · Forty retirements and ten years to a master",
        ),
        (
            "spain-olive-oil-master-miller-almazara-harvest-and-price-gap",
            "26",
            "세계의 일과 철학 · No. 26",
            "World of Work & Philosophy · No. 26",
            "빗속에 흔들린 등급 — 스페인 올리브유 마스터 밀러(Almazara)의 120만 톤과 가격 격차",
            "Grades Washed Down by Rain — Spain's Master Millers (Almazara), 1.2 Million Tons and a Widening Price Gap",
            "스페인 알마사라의 주인 · 수확 지연과 AOVE–람판테 가격 격차",
            "Spain's almazara millers · Harvest delays and the extra-virgin–lampante gap",
        ),
        (
            "norway-traditional-timber-restorer-stave-church-heritage-fund",
            "27",
            "블루오션 직업·사업 · No. 27",
            "Blue-Ocean Trades · No. 27",
            "28채의 스타브교회를 지키는 도끼 — 노르웨이 전통 목조 복원 장인과 연 5억 크로네 기금",
            "The Axe That Keeps Twenty-Eight Stave Churches — Norway's Traditional Timber Restorers and a NOK 500 Million Fund",
            "노르웨이 스타브교회 목조 복원 · 교회 보존 기금과 전통 공예의 빈자리",
            "Norway's stave church timber restorers · The Church Preservation Fund and a craft gap",
        ),
    ]
    for post_slug, badge, eyebrow_ko, eyebrow_en, title_ko, title_en, sub_ko, sub_en in more_posts:
        make_card(f"{post_slug}-ko.png", eyebrow_ko, title_ko, sub_ko, "ko", badge=badge)
        make_card(f"{post_slug}-en.png", eyebrow_en, title_en, sub_en, "en", badge=badge)


if __name__ == "__main__":
    main()
