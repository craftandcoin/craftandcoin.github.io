#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify the built Craft & Coin site in dist/ (stdlib only).

Checks (multi-language: every configured language in site.config.json):
  - required pages, feeds, llms.txt, ads.txt, robots.txt, sitemap.xml exist
  - every HTML page has <title>, meta description, canonical, og:*, twitter:*
  - exactly one <h1> per page; every <img> has alt + loading="lazy"
  - search-engine verification meta tags (google / naver / yandex) on every page
  - AdSense script + ads.txt line when adsense.client is configured
  - <html lang> matches the page language; Arabic (RTL) pages have dir="rtl"
  - hreflang alternates cover all languages + x-default and are reciprocal
  - header language switcher lists every language and is reciprocal
  - root home has the inline language-redirect script (and only the root home)
  - JSON-LD blocks parse; BlogPosting includes the expected SEO fields
  - every internal link / asset resolves to a file in dist/
  - sitemap URLs exist with ISO lastmod + xhtml:link alternates
  - RSS files (one per language) are well-formed XML; item links resolve
  - robots.txt allows search + AI crawlers and lists the sitemap
  - llms.txt lists all language homes and articles with resolving links
  - all 27 posts × 15 languages = 405 articles exist, each with its own art plate
  - all 27 art .webp plates exist in dist/assets/img/art and are valid WebP
  - only the 3 configured categories (side-hustle, blue-ocean, world-work) are
    built per language and every one lists its articles (none empty)
  - sitemap.xml lists every home, article, category and about page (and never /admin/)
  - each of the 15 RSS feeds carries all 27 articles for its language
  - every public page has the footer admin link to /admin/ (rel="nofollow")
  - /admin/ exists with <meta name="robots" content="noindex, nofollow">, no
    external/ad scripts, no hreflang, and is excluded from sitemap.xml, RSS, llms.txt

Exit code 0 if everything passes, 1 otherwise.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CFG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SITE = CFG["site_url"].rstrip("/")
PARSED = urlparse(SITE)
ORIGIN = f"{PARSED.scheme}://{PARSED.netloc}"
PREFIX = PARSED.path.rstrip("/")
LANGS: list[str] = list(CFG.get("languages", ["ko", "en"]))
DEFAULT_LANG = CFG.get("default_lang", "ko")
RTL_LANGS = {"ar", "he", "fa", "ur"}


def home_path(lang: str) -> str:
    return "/" if lang == DEFAULT_LANG else f"/{lang}/"


def rss_path(lang: str) -> str:
    return "/rss.xml" if lang == DEFAULT_LANG else f"/{lang}/rss.xml"


POST_SLUGS: list[str] = [
    "korea-hidden-blue-ocean-special-cleaning-and-ac",
    "turkey-kalayci-tin-plating-coppersmith-philosophy",
    "latin-america-hidden-low-capital-trades",
    "japan-kintsugi-and-aging-society-repair-trades",
    "mumbai-dabbawala-six-sigma-logistics-philosophy",
    "europe-ebike-mechanic-shortage-blue-ocean-craft",
    "north-america-dryer-vent-and-trash-bin-cleaning-subscription",
    "kenya-off-grid-solar-technicians-energy-craft",
    "vietnam-shoe-spa-and-24h-motorbike-repair-trust-economy",
    "germany-chimney-sweep-schornsteinfeger-energy-consultant",
    "australia-mobile-dog-grooming-van-routing-economics",
    "uk-master-thatcher-roof-craft-shortage-and-two-year-wait",
    "sweden-appliance-repair-rut-tax-deduction-circular-economy",
    "switzerland-mechanical-watchmaker-horology-apprenticeship-shortage",
    "mobile-knife-and-salon-shear-sharpening-economics",
    "france-stonemason-notre-dame-effect-heritage-craft",
    "italy-cremona-violin-luthier-unesco-apprenticeship",
    "morocco-fez-zellige-mosaic-artisan-clay-and-export",
    "finland-sauna-builder-craft-law-change-and-export-boom",
    "netherlands-windmill-maker-molenmaker-fifty-year-cycle-shortage",
    "portugal-cork-harvester-descorticador-nine-year-cycle",
    "new-zealand-sheep-shearer-seasonal-visa-and-margin-squeeze",
    "us-solar-panel-cleaning-subscription-pricing-and-margins",
    "ecuador-montecristi-toquilla-panama-hat-weaver-fair-pay",
    "czech-bohemia-crystal-glassblower-moser-apprenticeship-crisis",
    "spain-olive-oil-master-miller-almazara-harvest-and-price-gap",
    "norway-traditional-timber-restorer-stave-church-heritage-fund",
]
POST_COUNT = len(POST_SLUGS)
ART_FILES: dict[str, str] = {
    "korea-hidden-blue-ocean-special-cleaning-and-ac": "post1-open-door-tools.webp",
    "turkey-kalayci-tin-plating-coppersmith-philosophy": "turkey-kalayci.webp",
    "latin-america-hidden-low-capital-trades": "latam-trades.webp",
    "japan-kintsugi-and-aging-society-repair-trades": "japan-kintsugi.webp",
    "mumbai-dabbawala-six-sigma-logistics-philosophy": "india-dabbawala.webp",
    "europe-ebike-mechanic-shortage-blue-ocean-craft": "europe-ebike-mechanic.webp",
    "north-america-dryer-vent-and-trash-bin-cleaning-subscription": "north-america-maintenance.webp",
    "kenya-off-grid-solar-technicians-energy-craft": "kenya-solar-craft.webp",
    "vietnam-shoe-spa-and-24h-motorbike-repair-trust-economy": "vietnam-repair-trust.webp",
    "germany-chimney-sweep-schornsteinfeger-energy-consultant": "germany-chimney-sweep.webp",
    "australia-mobile-dog-grooming-van-routing-economics": "australia-mobile-grooming.webp",
    "uk-master-thatcher-roof-craft-shortage-and-two-year-wait": "uk-thatcher-craft.webp",
    "sweden-appliance-repair-rut-tax-deduction-circular-economy": "sweden-appliance-repair.webp",
    "switzerland-mechanical-watchmaker-horology-apprenticeship-shortage": "switzerland-watchmaker.webp",
    "mobile-knife-and-salon-shear-sharpening-economics": "usa-mobile-sharpening.webp",
    "france-stonemason-notre-dame-effect-heritage-craft": "france-stonemason.webp",
    "italy-cremona-violin-luthier-unesco-apprenticeship": "italy-cremona-luthier.webp",
    "morocco-fez-zellige-mosaic-artisan-clay-and-export": "morocco-zellige.webp",
    "finland-sauna-builder-craft-law-change-and-export-boom": "finland-sauna.webp",
    "netherlands-windmill-maker-molenmaker-fifty-year-cycle-shortage": "netherlands-windmill.webp",
    "portugal-cork-harvester-descorticador-nine-year-cycle": "portugal-cork.webp",
    "new-zealand-sheep-shearer-seasonal-visa-and-margin-squeeze": "nz-shearer.webp",
    "us-solar-panel-cleaning-subscription-pricing-and-margins": "us-solar-clean.webp",
    "ecuador-montecristi-toquilla-panama-hat-weaver-fair-pay": "ecuador-panama.webp",
    "czech-bohemia-crystal-glassblower-moser-apprenticeship-crisis": "czech-glass.webp",
    "spain-olive-oil-master-miller-almazara-harvest-and-price-gap": "spain-olive.webp",
    "norway-traditional-timber-restorer-stave-church-heritage-fund": "norway-timber.webp",
}
POST_CATEGORY: dict[str, str] = {
    "korea-hidden-blue-ocean-special-cleaning-and-ac": "blue-ocean",
    "turkey-kalayci-tin-plating-coppersmith-philosophy": "world-work",
    "latin-america-hidden-low-capital-trades": "side-hustle",
    "japan-kintsugi-and-aging-society-repair-trades": "blue-ocean",
    "mumbai-dabbawala-six-sigma-logistics-philosophy": "world-work",
    "europe-ebike-mechanic-shortage-blue-ocean-craft": "blue-ocean",
    "north-america-dryer-vent-and-trash-bin-cleaning-subscription": "side-hustle",
    "kenya-off-grid-solar-technicians-energy-craft": "world-work",
    "vietnam-shoe-spa-and-24h-motorbike-repair-trust-economy": "side-hustle",
    "germany-chimney-sweep-schornsteinfeger-energy-consultant": "blue-ocean",
    "australia-mobile-dog-grooming-van-routing-economics": "side-hustle",
    "uk-master-thatcher-roof-craft-shortage-and-two-year-wait": "blue-ocean",
    "sweden-appliance-repair-rut-tax-deduction-circular-economy": "world-work",
    "switzerland-mechanical-watchmaker-horology-apprenticeship-shortage": "world-work",
    "mobile-knife-and-salon-shear-sharpening-economics": "side-hustle",
    "france-stonemason-notre-dame-effect-heritage-craft": "blue-ocean",
    "italy-cremona-violin-luthier-unesco-apprenticeship": "world-work",
    "morocco-fez-zellige-mosaic-artisan-clay-and-export": "world-work",
    "finland-sauna-builder-craft-law-change-and-export-boom": "blue-ocean",
    "netherlands-windmill-maker-molenmaker-fifty-year-cycle-shortage": "world-work",
    "portugal-cork-harvester-descorticador-nine-year-cycle": "world-work",
    "new-zealand-sheep-shearer-seasonal-visa-and-margin-squeeze": "blue-ocean",
    "us-solar-panel-cleaning-subscription-pricing-and-margins": "side-hustle",
    "ecuador-montecristi-toquilla-panama-hat-weaver-fair-pay": "world-work",
    "czech-bohemia-crystal-glassblower-moser-apprenticeship-crisis": "world-work",
    "spain-olive-oil-master-miller-almazara-harvest-and-price-gap": "world-work",
    "norway-traditional-timber-restorer-stave-church-heritage-fund": "blue-ocean",
}
CATEGORY_SLUGS: list[str] = ["side-hustle", "blue-ocean", "world-work"]
ART_MAX_BYTES = 220 * 1024

REQUIRED: list[str] = ["sitemap.xml", "robots.txt", "ads.txt", "llms.txt", "404.html", "admin/index.html"]
for _lang in LANGS:
    _home = "" if _lang == DEFAULT_LANG else f"{_lang}/"
    REQUIRED += [
        f"{_home}index.html",
        f"{_lang}/about/index.html",
        rss_path(_lang).lstrip("/"),
    ]
    for _slug in POST_SLUGS:
        REQUIRED.append(f"{_lang}/{_slug}/index.html")
    for _cat in CATEGORY_SLUGS:
        REQUIRED.append(f"{_lang}/category/{_cat}/index.html")
for _art in ART_FILES.values():
    REQUIRED.append(f"assets/img/art/{_art}")

errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def resolve(path: str) -> Path | None:
    """Map an internal URL path (no origin) to a file in dist/."""
    p = path
    if PREFIX and p.startswith(PREFIX):
        p = p[len(PREFIX):]
    if not p.startswith("/"):
        p = "/" + p
    rel = p.lstrip("/")
    if rel == "":
        rel = "index.html"
    elif rel.endswith("/"):
        rel = rel + "index.html"
    target = DIST / rel
    if target.is_file():
        return target
    if (target / "index.html").is_file():
        return target / "index.html"
    return None


def url_from_abs(value: str) -> str | None:
    if value.startswith(SITE):
        return value[len(SITE):] or "/"
    return None


def main() -> int:
    if not DIST.is_dir():
        print("dist/ not found — run python3 build.py first")
        return 1

    for rel in REQUIRED:
        if not (DIST / rel).is_file():
            fail(f"missing required file: dist/{rel}")

    google_v = str(CFG.get("google_site_verification", "")).strip()
    naver_v = str(CFG.get("naver_site_verification", "")).strip()
    yandex_v = str(CFG.get("yandex_verification", "")).strip()
    adsense_client = str(CFG.get("adsense", {}).get("client", "")).strip()

    html_files = sorted(DIST.rglob("*.html"))
    page_info: dict[str, dict] = {}

    for fp in html_files:
        rel = "/" + fp.relative_to(DIST).as_posix()
        url_path = rel[: -len("index.html")] if rel.endswith("/index.html") else rel
        text = fp.read_text(encoding="utf-8")
        info: dict = {"path": url_path, "file": fp}

        if url_path == "/admin/":
            # Admin page: noindex,nofollow operator page, intentionally without
            # the public SEO chrome (hreflang, language switcher, ad scripts).
            info.update({"html_lang": "ko", "hreflang": {}, "lang_switch": {}, "jsonld_types": []})
            page_info[url_path] = info
            if '<meta name="robots" content="noindex, nofollow">' not in text:
                fail('/admin/: missing <meta name="robots" content="noindex, nofollow">')
            if not re.search(r"<title>[^<]+</title>", text):
                fail("/admin/: missing <title>")
            canon = re.search(r'<link rel="canonical" href="(.*?)">', text)
            if not canon or canon.group(1) != f"{SITE}/admin/":
                fail(f"/admin/: canonical should be {SITE}/admin/")
            if "<script src=" in text or "adsbygoogle" in text or "googlesyndication" in text:
                fail("/admin/: must not load external or ad scripts")
            if 'rel="alternate" hreflang=' in text:
                fail("/admin/: must not emit hreflang alternates")
            # The page is public: operator links belong behind the Google login.
            for host in ("search.google.com", "searchadvisor.naver.com", "webmaster.yandex.com"):
                if host in text:
                    fail(f"/admin/: operator link must not be public: {host}")
            app_url = str(CFG.get("admin_app_url", "")).strip()
            if app_url and not app_url.startswith("https://script.google.com/macros/s/"):
                fail("/admin/: admin_app_url must be an Apps Script web app URL")
            if app_url and f'href="{app_url}"' not in text:
                fail("/admin/: missing Google login link")
            for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
                value = m.group(1)
                if value.startswith(("http://", "https://", "mailto:", "#", "data:", "javascript:")):
                    continue
                path = value.split("#")[0].split("?")[0]
                if path and resolve(path) is None:
                    fail(f"/admin/: broken internal link/asset: {value}")
            continue

        title = re.search(r"<title>(.*?)</title>", text, re.S)
        if not title or not title.group(1).strip():
            fail(f"{url_path}: missing <title>")
        desc = re.search(r'<meta name="description" content="(.*?)">', text)
        if not desc or not desc.group(1).strip():
            fail(f"{url_path}: missing meta description")
        canon = re.search(r'<link rel="canonical" href="(.*?)">', text)
        if not canon:
            fail(f"{url_path}: missing canonical")
        else:
            expected = f"{SITE}{url_path}"
            if canon.group(1) != expected and not (url_path == "/404.html" and canon.group(1).endswith("/404.html")):
                fail(f"{url_path}: canonical {canon.group(1)} != {expected}")
        for prop in ("og:title", "og:description", "og:url", "og:type", "og:image"):
            if f'property="{prop}"' not in text:
                fail(f"{url_path}: missing {prop}")
        for name in ("twitter:card", "twitter:title", "twitter:description"):
            if f'name="{name}"' not in text:
                fail(f"{url_path}: missing {name}")
        if '<link rel="alternate" type="application/rss+xml"' not in text:
            fail(f"{url_path}: missing RSS alternate link")
        if f'href="{PREFIX}/admin/" rel="nofollow"' not in text:
            fail(f"{url_path}: missing footer admin link to {PREFIX}/admin/")

        # Search-engine verification meta tags must appear on every page.
        for meta_name, value in (
            ("google-site-verification", google_v),
            ("naver-site-verification", naver_v),
            ("yandex-verification", yandex_v),
        ):
            if value and f'<meta name="{meta_name}" content="{value}">' not in text:
                fail(f"{url_path}: missing {meta_name} meta tag")

        # AdSense script on every page when configured.
        if url_path.startswith("/ky/"):
            # Google does not permit ad code on pages in Kyrgyz.
            if "adsbygoogle" in text or "googlesyndication" in text:
                fail(f"{url_path}: AdSense code is not allowed on Kyrgyz pages")
        elif adsense_client and f"adsbygoogle.js?client={adsense_client}" not in text:
            fail(f"{url_path}: missing AdSense script for {adsense_client}")

        h1s = re.findall(r"<h1[^>]*>", text)
        if len(h1s) != 1:
            fail(f"{url_path}: expected exactly one <h1>, found {len(h1s)}")

        # Images: alt + lazy loading.
        for tag in re.findall(r"<img\b[^>]*>", text):
            if 'alt="' not in tag:
                fail(f"{url_path}: <img> without alt: {tag[:80]}")
            if 'loading="lazy"' not in tag:
                fail(f"{url_path}: <img> without loading=lazy: {tag[:80]}")

        m_html = re.search(r'<html\b[^>]*>', text)
        if not m_html:
            fail(f"{url_path}: missing <html> tag")
            html_tag = ""
        else:
            html_tag = m_html.group(0)
        html_lang_m = re.search(r'lang="([^"]+)"', html_tag)
        if not html_lang_m:
            fail(f"{url_path}: missing html lang")
            html_lang = ""
        else:
            html_lang = html_lang_m.group(1)
        info["html_lang"] = html_lang
        requires_rtl = html_lang in RTL_LANGS
        has_rtl = 'dir="rtl"' in html_tag
        if requires_rtl and not has_rtl:
            fail(f"{url_path}: <html lang=\"{html_lang}\"> must have dir=\"rtl\"")
        if has_rtl and not requires_rtl:
            fail(f"{url_path}: dir=\"rtl\" on non-RTL language {html_lang}")

        # hreflang block
        hr = {}
        for m in re.finditer(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', text):
            code, href = m.group(1), m.group(2)
            path = url_from_abs(href)
            if path is None:
                fail(f"{url_path}: hreflang {code} href not under site_url: {href}")
                continue
            hr[code] = path
            if code != "x-default" and resolve(path) is None:
                fail(f"{url_path}: hreflang {code} target missing: {path}")
        if url_path != "/404.html":
            for code in LANGS:
                if code not in hr:
                    fail(f"{url_path}: missing hreflang for {code}")
            if "x-default" not in hr:
                fail(f"{url_path}: missing hreflang x-default")
        info["hreflang"] = hr

        # language switcher (dropdown with one option per language)
        sw_block = re.search(r'<details class="lang-switch">(.*?)</details>', text, re.S)
        if not sw_block:
            fail(f"{url_path}: missing language switcher")
            info["lang_switch"] = {}
        else:
            options: dict[str, str] = {}
            for m in re.finditer(
                r'<a class="lang-option[^"]*" href="([^"]+)" hreflang="([^"]+)" lang="([^"]+)" data-lang="([^"]+)"',
                sw_block.group(1),
            ):
                href, hreflang, dlang = m.group(1), m.group(2), m.group(4)
                if hreflang != dlang:
                    fail(f"{url_path}: lang option hreflang {hreflang} != data-lang {dlang}")
                if resolve(href) is None:
                    fail(f"{url_path}: lang-switch target missing: {href}")
                options[dlang] = href
            for code in LANGS:
                if code not in options:
                    fail(f"{url_path}: language switcher missing option {code}")
            current = re.search(r'<a class="lang-option is-current" href="([^"]+)"[^>]*data-lang="([^"]+)"', sw_block.group(1))
            if not current:
                fail(f"{url_path}: language switcher has no current-language option")
            elif current.group(2) != html_lang:
                fail(f"{url_path}: current language option is {current.group(2)} but html lang is {html_lang}")
            info["lang_switch"] = options

        # Root-home language redirect script: root only.
        root_home = url_path == home_path(DEFAULT_LANG)
        if root_home:
            if "data-craftcoin-lang-redirect" not in text:
                fail(f"{url_path}: root home missing language-redirect script")
            else:
                script = re.search(r"<script data-craftcoin-lang-redirect>(.*?)</script>", text, re.S)
                js = script.group(1) if script else ""
                for code in LANGS:
                    if f'"{code}"' not in js:
                        fail(f"{url_path}: redirect script does not include language {code}")
                if "craftcoin_lang" not in js:
                    fail(f"{url_path}: redirect script does not use localStorage key craftcoin_lang")
                if "/bot|crawl|spider" not in js or "lighthouse" not in js:
                    fail(f"{url_path}: redirect script missing bot exclusion regex")
                if f'"{home_path("en")}"' not in js:
                    fail(f"{url_path}: redirect script missing /en/ fallback")
                if "navigator.languages" not in js or "location.replace" not in js:
                    fail(f"{url_path}: redirect script missing auto-detect/location.replace logic")
        elif "data-craftcoin-lang-redirect" in text:
            fail(f"{url_path}: redirect script must only exist on the root home")

        # JSON-LD
        types = []
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError as exc:
                fail(f"{url_path}: invalid JSON-LD ({exc})")
                continue
            blocks = data if isinstance(data, list) else [data]
            for b in blocks:
                if "@context" not in b or "@type" not in b:
                    fail(f"{url_path}: JSON-LD block missing @context/@type")
                types.append(b.get("@type"))
                if b.get("@type") == "BlogPosting":
                    for key in (
                        "inLanguage",
                        "datePublished",
                        "dateModified",
                        "mainEntityOfPage",
                        "image",
                        "author",
                        "publisher",
                    ):
                        if not b.get(key):
                            fail(f"{url_path}: BlogPosting JSON-LD missing {key}")
                    if b.get("inLanguage") != html_lang:
                        fail(f"{url_path}: BlogPosting inLanguage {b.get('inLanguage')} != html lang {html_lang}")
        info["jsonld_types"] = types
        page_info[url_path] = info

        # internal links + assets
        for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
            value = m.group(1)
            if value.startswith(("http://", "https://", "mailto:", "#", "data:", "javascript:")):
                continue
            path = value.split("#")[0].split("?")[0]
            if not path:
                continue
            if resolve(path) is None:
                fail(f"{url_path}: broken internal link/asset: {value}")

    # CNAME (custom domain), art plates, article coverage, categories
    custom_domain = str(CFG.get("custom_domain", "")).strip()
    cname_path = DIST / "CNAME"
    if not custom_domain:
        fail("site.config.json: custom_domain is empty")
    elif not cname_path.is_file():
        fail("missing dist/CNAME")
    elif cname_path.read_text(encoding="utf-8").strip() != custom_domain:
        fail(f"CNAME does not match custom_domain {custom_domain}")
    elif custom_domain != "craft.semihlee.com":
        fail(f"CNAME custom domain unexpected: {custom_domain}")

    # All signature art plates: present, valid WebP, reasonably sized.
    for slug, art_file in ART_FILES.items():
        art_path = DIST / "assets" / "img" / "art" / art_file
        if not art_path.is_file():
            fail(f"missing art plate: assets/img/art/{art_file}")
            continue
        head = art_path.read_bytes()[:12]
        if not (head[:4] == b"RIFF" and head[8:12] == b"WEBP"):
            fail(f"art plate is not a WebP file: assets/img/art/{art_file}")
        size = art_path.stat().st_size
        if size > ART_MAX_BYTES:
            fail(f"art plate too heavy ({size} bytes > {ART_MAX_BYTES}): assets/img/art/{art_file}")
    print(f"art plates checked: {len(ART_FILES)} ({', '.join(ART_FILES.values())})")

    expected_posts = {f"/{lang}/{slug}/": slug for lang in LANGS for slug in POST_SLUGS}
    art_pages = 0
    per_slug: dict[str, int] = {slug: 0 for slug in POST_SLUGS}
    for url_path, info in page_info.items():
        if url_path == "/404.html" or url_path == "/admin/":
            continue
        if "BlogPosting" not in info.get("jsonld_types", []):
            continue
        art_pages += 1
        slug = expected_posts.get(url_path)
        if slug is None:
            fail(f"{url_path}: unexpected article path (not one of the {POST_COUNT} configured posts)")
            continue
        per_slug[slug] += 1
        text = info["file"].read_text(encoding="utf-8")
        expected_art = f"/assets/img/art/{ART_FILES[slug]}"
        if expected_art not in text:
            fail(f"{url_path}: post is missing its illustration {expected_art}")
        img_srcs = set(re.findall(r'<img[^>]+src="(/assets/img/art/[^"]+)"', text))
        if img_srcs != {expected_art}:
            fail(f"{url_path}: art <img> sources {sorted(img_srcs)} != [{expected_art}]")
    if art_pages != len(LANGS) * POST_COUNT:
        fail(f"expected {len(LANGS) * POST_COUNT} article pages with art, found {art_pages}")
    for slug in POST_SLUGS:
        if per_slug[slug] != len(LANGS):
            fail(f"post {slug}: expected {len(LANGS)} language pages, found {per_slug[slug]}")
    print(
        f"post pages with illustration checked: {art_pages} "
        f"({POST_COUNT} posts × {len(LANGS)} languages)"
    )

    # Categories: exactly the 3 configured slugs, each populated on every language.
    cat_pages = 0
    for url_path, info in page_info.items():
        m_cat = re.fullmatch(r"/([^/]+)/category/([^/]+)/", url_path)
        if not m_cat:
            continue
        cat_pages += 1
        code, cat_slug = m_cat.group(1), m_cat.group(2)
        if cat_slug not in CATEGORY_SLUGS:
            fail(f"{url_path}: unexpected category slug {cat_slug}")
        text = info["file"].read_text(encoding="utf-8")
        if 'class="post-grid"' not in text or 'class="empty-state"' in text:
            fail(f"{url_path}: category page has no articles (empty state)")
        if "CollectionPage" not in info.get("jsonld_types", []):
            fail(f"{url_path}: category page missing CollectionPage JSON-LD")
        expected_in_cat = sorted(
            slug for slug, cat in POST_CATEGORY.items() if cat == cat_slug
        )
        for slug in POST_SLUGS:
            href_expected = f'href="{PREFIX}/{code}/{slug}/"'
            is_in = href_expected in text
            if slug in expected_in_cat and not is_in:
                fail(f"{url_path}: missing card for {slug}")
            if slug not in expected_in_cat and is_in:
                fail(f"{url_path}: unexpected card for {slug} (belongs to {POST_CATEGORY[slug]})")
    if cat_pages != len(LANGS) * len(CATEGORY_SLUGS):
        fail(
            f"expected {len(LANGS) * len(CATEGORY_SLUGS)} category pages, "
            f"found {cat_pages}"
        )
    print(
        f"category pages checked: {cat_pages} "
        f"({len(CATEGORY_SLUGS)} categories × {len(LANGS)} languages)"
    )

    # hreflang reciprocity across all languages
    for url_path, info in page_info.items():
        hr = info.get("hreflang", {})
        own_lang = info.get("html_lang", "")
        for code, target in hr.items():
            if code == "x-default":
                continue
            other = page_info.get(target)
            if not other:
                fail(f"{url_path}: hreflang {code} target is not a built page: {target}")
                continue
            back = other.get("hreflang", {})
            if back.get(own_lang) != url_path:
                fail(
                    f"{url_path}: hreflang not reciprocal with {target} "
                    f"(expected {own_lang} -> {url_path}, got {back.get(own_lang)})"
                )
        if "x-default" in hr and DEFAULT_LANG in hr and hr["x-default"] != hr[DEFAULT_LANG]:
            fail(f"{url_path}: x-default does not point to {DEFAULT_LANG} alternate")

    # language-switch reciprocity (404 is a single page whose options point at homes)
    for url_path, info in page_info.items():
        if url_path == "/404.html":
            continue
        options = info.get("lang_switch", {})
        own_lang = info.get("html_lang", "")
        for code, href in options.items():
            if href not in page_info:
                continue
            back = page_info[href].get("lang_switch", {})
            if back.get(own_lang) != url_path:
                warnings.append(
                    f"{url_path}: language switch to {href} ({code}) but back switch for {own_lang} is {back.get(own_lang)}"
                )

    # sitemap
    sm_path = DIST / "sitemap.xml"
    if sm_path.is_file():
        try:
            tree = ET.parse(sm_path)
            ns = {
                "s": "http://www.sitemaps.org/schemas/sitemap/0.9",
                "x": "http://www.w3.org/1999/xhtml",
            }
            urls = tree.findall(".//s:url", ns)
            locs = []
            for u in urls:
                loc = u.findtext("s:loc", default="", namespaces=ns)
                locs.append(loc)
                path = url_from_abs(loc)
                if path is None or resolve(path) is None:
                    fail(f"sitemap.xml: loc does not resolve: {loc}")
                elif path.rstrip("/") == "/admin" or path.startswith("/admin/"):
                    fail(f"sitemap.xml: must not include the noindex admin page: {loc}")
                lastmod = u.findtext("s:lastmod", default="", namespaces=ns)
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod or ""):
                    fail(f"sitemap.xml: {loc} lastmod is not an ISO date: {lastmod!r}")
                links = {}
                for lk in u.findall("x:link", ns):
                    links[lk.get("hreflang")] = lk.get("href")
                if not links:
                    fail(f"sitemap.xml: {loc} has no xhtml:link alternates")
                for code in LANGS:
                    if code not in links:
                        fail(f"sitemap.xml: {loc} missing xhtml:link for {code}")
                    else:
                        alt_path = url_from_abs(links[code] or "")
                        if alt_path is None or resolve(alt_path) is None:
                            fail(f"sitemap.xml: {loc} alternate {code} does not resolve: {links[code]}")
                if "x-default" not in links:
                    fail(f"sitemap.xml: {loc} missing x-default link")
                elif DEFAULT_LANG in links and links["x-default"] != links[DEFAULT_LANG]:
                    fail(f"sitemap.xml: {loc} x-default is not the {DEFAULT_LANG} alternate")
            if not locs:
                fail("sitemap.xml has no <loc> entries")
            loc_paths = {url_from_abs(loc) or loc for loc in locs}
            expected_locs: set[str] = set()
            for lang in LANGS:
                expected_locs.add(home_path(lang))
                expected_locs.add(f"/{lang}/about/")
                for slug in POST_SLUGS:
                    expected_locs.add(f"/{lang}/{slug}/")
                for cat_slug in CATEGORY_SLUGS:
                    expected_locs.add(f"/{lang}/category/{cat_slug}/")
            for path in sorted(expected_locs - loc_paths):
                fail(f"sitemap.xml: missing {path}")
            for path in sorted(loc_paths - expected_locs):
                fail(f"sitemap.xml: unexpected entry {path}")
            if len(locs) != len(expected_locs):
                fail(f"sitemap.xml: expected {len(expected_locs)} URLs, found {len(locs)}")
            print(
                f"sitemap URLs checked: {len(locs)} "
                f"({len(LANGS)} homes + {len(LANGS) * POST_COUNT} posts + "
                f"{len(LANGS) * len(CATEGORY_SLUGS)} categories + {len(LANGS)} about)"
            )
        except ET.ParseError as exc:
            fail(f"sitemap.xml parse error: {exc}")

    # RSS: one feed per language
    for lang in LANGS:
        rel = rss_path(lang).lstrip("/")
        p = DIST / rel
        if not p.is_file():
            continue
        try:
            tree = ET.parse(p)
            channel_lang = tree.findtext(".//channel/language")
            if not channel_lang:
                fail(f"{rel}: missing <language>")
            items = tree.findall(".//item")
            expected_item_paths = {f"/{lang}/{slug}/" for slug in POST_SLUGS}
            item_paths: set[str] = set()
            for item in items:
                link = item.findtext("link")
                path = url_from_abs(link or "")
                if path is None or resolve(path) is None:
                    fail(f"{rel}: item link does not resolve: {link}")
                elif path.rstrip("/") == "/admin" or path.startswith("/admin/"):
                    fail(f"{rel}: must not include the noindex admin page: {link}")
                else:
                    item_paths.add(path)
                if not item.findtext("title"):
                    fail(f"{rel}: item missing <title>")
                if not item.findtext("pubDate"):
                    fail(f"{rel}: item missing <pubDate>")
            if len(items) != POST_COUNT:
                fail(f"{rel}: expected {POST_COUNT} items, found {len(items)}")
            if item_paths != expected_item_paths:
                fail(
                    f"{rel}: item links {sorted(item_paths)} != expected "
                    f"{sorted(expected_item_paths)}"
                )
            print(f"{rel} items checked: {len(items)} (expected {POST_COUNT})")
        except ET.ParseError as exc:
            fail(f"{rel} parse error: {exc}")

    # robots.txt
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").is_file() else ""
    for bot in (
        "Googlebot",
        "Yeti",
        "Daumoa",
        "Bingbot",
        "Yandex",
        "GPTBot",
        "OAI-SearchBot",
        "ClaudeBot",
        "PerplexityBot",
        "Google-Extended",
        "CCBot",
    ):
        if f"User-agent: {bot}" not in robots:
            fail(f"robots.txt: missing {bot} block")
    if f"Sitemap: {SITE}/sitemap.xml" not in robots:
        fail("robots.txt: missing Sitemap line")
    if "/llms.txt" not in robots:
        fail("robots.txt: missing llms.txt reference")

    # ads.txt
    ads_path = DIST / "ads.txt"
    if ads_path.is_file() and adsense_client:
        pub = re.sub(r"^ca-", "", adsense_client)
        expected_line = f"google.com, {pub}, DIRECT, f08c47fec0942fa0"
        ads_text = ads_path.read_text(encoding="utf-8")
        if expected_line not in ads_text:
            fail(f"ads.txt: missing line '{expected_line}'")

    # llms.txt
    llms_path = DIST / "llms.txt"
    if llms_path.is_file():
        llms = llms_path.read_text(encoding="utf-8")
        if f"{SITE}/admin" in llms:
            fail("llms.txt: must not include the noindex admin page (/admin/)")
        for lang in LANGS:
            if f"{SITE}{home_path(lang)}" not in llms:
                fail(f"llms.txt: missing home link for {lang}")
            for slug in POST_SLUGS:
                if f"{SITE}/{lang}/{slug}/" not in llms:
                    fail(f"llms.txt: missing article link {lang}/{slug}/")
            for cat_slug in CATEGORY_SLUGS:
                if f"{SITE}/{lang}/category/{cat_slug}/" not in llms:
                    fail(f"llms.txt: missing category link {lang}/{cat_slug}/")
        for url_path, info in page_info.items():
            if "BlogPosting" in info.get("jsonld_types", []):
                if f"{SITE}{url_path}" not in llms:
                    fail(f"llms.txt: missing article link {url_path}")
        for m in re.finditer(r"\((https?://[^)]+)\)", llms):
            link = m.group(1)
            if link.startswith(SITE):
                path = url_from_abs(link)
                if path is None or resolve(path) is None:
                    fail(f"llms.txt: link does not resolve: {link}")
        if len(llms.splitlines()) < 20:
            fail("llms.txt: unexpectedly short")

    print(f"HTML pages checked: {len(html_files)}")
    print(f"Languages verified: {', '.join(LANGS)}")
    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print(" -", w)
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        print(f"FAILED: {len(errors)} error(s)")
        return 1
    print("OK: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
