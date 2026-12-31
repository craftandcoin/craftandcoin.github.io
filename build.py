#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Craft & Coin static site generator.

Zero third-party dependencies (Python 3.10+ standard library only), so it runs
the same locally and in GitHub Actions without `pip install`.

Usage:
    python3 build.py

What it does
------------
1. Reads site.config.json (site_url is the single place to switch domains).
2. Reads content/<lang>/*.md (Markdown with a simple front matter block).
3. Renders semantic, responsive HTML pages into dist/:
      /                      Korean home
      /en/                   English home
      /ko/<slug>/            Korean post / page
      /en/<slug>/            English post / page
      /ko/category/<cat>/    Korean topic page
      /en/category/<cat>/    English topic page
      /admin/                noindex entrance to the Google-login operator page
      404.html
4. Generates sitemap.xml, robots.txt, rss.xml, en/rss.xml, ads.txt, CNAME (optional).
5. Copies static/assets/** into dist/assets/**.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote, urlparse
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "site.config.json"
CONTENT_DIR = ROOT / "content"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

KST = timezone(timedelta(hours=9))

# ---------------------------------------------------------------------------
# Locale strings (UI chrome). Content lives in content/<lang>/*.md.
# ---------------------------------------------------------------------------

STRINGS: dict[str, dict] = {
    "ko": {
        "html_lang": "ko",
        "dir": "ltr",
        "lang_native": "한국어",
        "og_locale": "ko_KR",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — 남이 안 해서 되는 일, 세계의 진짜 일과 정직한 수익",
        "home_og_title": "Craft & Coin — 남이 안 해서 되는 일, 정직한 수익",
        "home_desc": "Craft & Coin은 남들이 꺼리거나 몰라서 비어 있는 일, 소자본으로 시작하는 진짜 부업, 그리고 사회에서 다른 사람의 필요를 채워 주는 일의 철학을 이야기합니다. 과장 없이 비용·수익·법적 요건을 함께 확인합니다.",
        "brand_sub": "손으로 짓는 일, 정직하게 버는 돈",
        "skip": "본문으로 건너뛰기",
        "primary_nav": "주요 메뉴",
        "home": "홈",
        "about": "소개",
        "breadcrumb": "현재 위치",
        "hero_eyebrow": "Craft & Coin · 크래프트 앤 코인",
        "hero_title": "남이 안 해서 되는 일, <span class=\"nowrap\">정직하게 버는 돈</span>",
        "hero_desc": "남들이 꺼리거나 몰라서 비어 있는 일, 소자본으로 시작하는 진짜 부업, 그리고 다른 사람의 필요를 채워 주는 일의 철학을 이야기합니다. 과장 없이 비용·수익·법적 요건을 함께 확인합니다.",
        "hero_cta": "1호 글 읽기",
        "hero_cta2": "크래프트 앤 코인 소개",
        "hero_points_aria": "편집 원칙",
        "hero_points": [
            "통계청·보건복지부·제조사 공시 가격 등 1차 자료 직접 확인",
            "과장·수익 보장 표현 없이 비용과 위험까지",
            "광고·제휴와 편집 분리"
        ],
        "featured": "1호 글",
        "featured_sub": "먼저 읽어볼 이야기",
        "latest": "최신 글",
        "latest_sub": "새로 올라온 글",
        "categories": "주제별로 찾기",
        "categories_sub": "세 가지 주제로 정리합니다",
        "reading_time": "{n}분 읽기",
        "updated": "수정",
        "byline": "크래프트 앤 코인 편집팀",
        "toc": "이 글의 목차",
        "tags": "태그",
        "affiliate_label": "제휴 고지",
        "affiliate_text": "이 글에는 제휴 링크가 포함될 수 있으며, 링크를 통한 구매 시 사이트가 일정 수수료를 받을 수 있습니다.",
        "affiliate_extra": "제휴 여부는 글의 기준과 결론에 영향을 주지 않습니다.",
        "post_disclaimer": "이 글은 확인된 1차 자료와 편집 관점을 바탕으로 한 기사이며, 특정 사업의 수익을 보장하지 않습니다. 창업·법적 요건은 관련 법령과 관할 기관 안내를 직접 확인하세요.",
        "footer_disclaimer": "Craft & Coin의 모든 콘텐츠는 일반적인 정보와 편집 관점을 담은 것이며, 투자·창업·법률·세무 자문이 아닙니다. 수익은 지역·시기·개인에 따라 달라집니다. 사업을 시작하기 전에 관할 지자체·세무서·전문가에게 확인하세요.",
        "footer_desc": "손으로 짓는 일, 정직하게 버는 돈. 남들이 꺼리는 일과 소자본 사업의 현실을 과장 없이 이야기합니다.",
        "footer_explore": "주제",
        "footer_site": "사이트",
        "note_eyebrow": "편집 원칙",
        "note_title": "과장 대신 현실을 적습니다",
        "note_desc": "1차 통계와 공시 가격을 확인하고, 비용·위험·법적 요건까지 같은 무게로 다룹니다. 광고와 편집은 분리되어 있습니다.",
        "note_cta": "소개 · 편집 원칙 보기",
        "category_eyebrow": "주제",
        "article_count": "글 {n}개",
        "empty_category": "이 주제의 글을 준비 중입니다. 곧 관련 글을 올릴 예정입니다.",
        "not_found_title": "페이지를 찾을 수 없습니다",
        "not_found_desc": "주소가 바뀌었거나 다른 곳으로 옮겨진 글일 수 있습니다. 홈으로 돌아가 다른 이야기를 찾아보세요.",
        "not_found_cta": "한국어 홈으로",
        "lang_switch_aria": "언어 선택",
        "lang_switch_label": "KO",
        "alt_home_label": "English",
        "read": "읽기",
        "more": "목록으로",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "광고"
    },
    "en": {
        "html_lang": "en",
        "dir": "ltr",
        "lang_native": "English",
        "og_locale": "en_US",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — The work others avoid, and the honest money in it",
        "home_og_title": "Craft & Coin — Real work. Honest money.",
        "home_desc": "Craft & Coin tells the story of the jobs left open because others avoid them or look past them, real side incomes you can start with little capital, and a philosophy of work that meets someone else's need in society. Costs, earnings and legal requirements — checked, with no hype.",
        "brand_sub": "Real work, honest money",
        "skip": "Skip to content",
        "primary_nav": "Primary navigation",
        "home": "Home",
        "about": "About",
        "breadcrumb": "Breadcrumb",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "The work others avoid — and the <span class=\"nowrap\">honest money</span> in it",
        "hero_desc": "The trades left open because others avoid them or overlook them, real side incomes that start with little capital, and a philosophy of work that meets another person's need. Costs, earnings and legal requirements, checked without hype.",
        "hero_cta": "Read the first essay",
        "hero_cta2": "About Craft & Coin",
        "hero_points_aria": "Editorial principles",
        "hero_points": [
            "Primary sources checked directly — KOSTAT, Ministry of Health & Welfare, manufacturer price lists",
            "No hype and no income guarantees — costs and risks included",
            "Advertising and editorial kept separate"
        ],
        "featured": "First essay",
        "featured_sub": "Start here",
        "latest": "Latest",
        "latest_sub": "Newly published",
        "categories": "Browse by topic",
        "categories_sub": "Three themes, one honest standard",
        "reading_time": "{n} min read",
        "updated": "Updated",
        "byline": "Craft & Coin Editorial",
        "toc": "In this essay",
        "tags": "Tags",
        "affiliate_label": "Affiliate disclosure",
        "affiliate_text": "Some links on this page may be affiliate links, and the site may earn a commission if you buy through them.",
        "affiliate_extra": "Commissions never change our standard or our conclusions.",
        "post_disclaimer": "This article is based on verified primary sources and editorial judgment. It does not guarantee income from any business. Check current laws and local rules with the relevant authority before starting.",
        "footer_disclaimer": "All Craft & Coin content is general information and editorial perspective, not investment, business, legal or tax advice. Earnings vary by region, season and person. Confirm requirements with your local government, tax office or a professional before starting a business.",
        "footer_desc": "Real work, honest money. Stories of the jobs people avoid and the small-capital businesses around them — told without hype.",
        "footer_explore": "Topics",
        "footer_site": "Site",
        "note_eyebrow": "Editorial policy",
        "note_title": "Reality instead of hype",
        "note_desc": "We check primary statistics and official price lists, and weigh cost, risk and legal requirements equally. Advertising and editorial stay separate.",
        "note_cta": "About & editorial policy",
        "category_eyebrow": "Topic",
        "article_count": "{n} article(s)",
        "empty_category": "Articles on this topic are on the way.",
        "not_found_title": "Page not found",
        "not_found_desc": "The address may have changed or the article may have moved. Head back home to find another story.",
        "not_found_cta": "English home",
        "lang_switch_aria": "Choose language",
        "lang_switch_label": "EN",
        "alt_home_label": "한국어",
        "read": "Read",
        "more": "more",
        "back_arrow": "←",
        "rss_alt_label": "한국어",
        "ad_label": "Advertisement"
    },
    "tr": {
        "html_lang": "tr",
        "dir": "ltr",
        "lang_native": "Türkçe",
        "og_locale": "tr_TR",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Başkalarının kaçındığı işler ve içindeki dürüst kazanç",
        "home_og_title": "Craft & Coin — Gerçek emek. Dürüst para.",
        "home_desc": "Craft & Coin, başkaları kaçındığı ya da gözden kaçırdığı için boş kalan işleri, az sermayeyle başlanabilen gerçek ek gelirleri ve toplumda bir başkasının ihtiyacını karşılamak üzerine bir iş felsefesini anlatır. Maliyet, kazanç ve yasal koşullar abartısız.",
        "brand_sub": "Gerçek emek, dürüst para",
        "skip": "İçeriğe geç",
        "primary_nav": "Ana menü",
        "home": "Ana sayfa",
        "about": "Hakkında",
        "breadcrumb": "Sayfa yolu",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Başkalarının kaçındığı işler ve içindeki <span class=\"nowrap\">dürüst kazanç</span>",
        "hero_desc": "Başkalarının kaçındığı ya da gözden kaçırdığı için boş kalan işler, az sermayeyle başlanan gerçek ek gelirler ve bir başkasının ihtiyacını karşılamak üzerine bir iş felsefesi. Maliyet, kazanç ve yasal koşullar abartısız.",
        "hero_cta": "İlk yazıyı okuyun",
        "hero_cta2": "Craft & Coin hakkında",
        "hero_points_aria": "Editöryel ilkeler",
        "hero_points": [
            "Birincil kaynaklar doğrudan kontrol edilir — KOSTAT, Sağlık Bakanlığı, üretici fiyat listeleri",
            "Abartı ve kazanç garantisi yok — maliyet ve risk de yazılır",
            "Reklam ve editöryel içerik ayrı tutulur"
        ],
        "featured": "İlk yazı",
        "featured_sub": "Buradan başlayın",
        "latest": "En yeni",
        "latest_sub": "Yeni yayınlananlar",
        "categories": "Konuya göre göz atın",
        "categories_sub": "Üç konu, tek dürüst ölçüt",
        "reading_time": "{n} dk okuma",
        "updated": "Güncellendi",
        "byline": "Craft & Coin Editör Ekibi",
        "toc": "Bu yazıda",
        "tags": "Etiketler",
        "affiliate_label": "Satış ortaklığı bildirimi",
        "affiliate_text": "Bu sayfadaki bazı bağlantılar satış ortaklığı bağlantısı olabilir; bu bağlantılar üzerinden yapılan alışverişlerden site komisyon kazanabilir.",
        "affiliate_extra": "Komisyonlar yazının ölçütlerini ve sonuçlarını değiştirmez.",
        "post_disclaimer": "Bu yazı doğrulanmış birincil kaynaklara ve editöryel değerlendirmeye dayanır; hiçbir işin kazancını garanti etmez. Başlamadan önce güncel mevzuatı ve yerel kuralları yetkili kurumdan teyit edin.",
        "footer_disclaimer": "Craft & Coin içeriklerinin tamamı genel bilgi ve editöryel görüştür; yatırım, iş, hukuk ya da vergi danışmanlığı değildir. Kazanç bölgeye, mevsime ve kişiye göre değişir. İşe başlamadan önce yerel idareye, vergi dairesine veya bir uzmana danışın.",
        "footer_desc": "Gerçek emek, dürüst para. İnsanların kaçındığı işleri ve az sermayeli işlerin gerçekliğini abartısız anlatan yazılar.",
        "footer_explore": "Konular",
        "footer_site": "Site",
        "note_eyebrow": "Editöryel ilke",
        "note_title": "Abartı yerine gerçek",
        "note_desc": "Birincil istatistikleri ve resmi fiyat listelerini kontrol eder; maliyet, risk ve yasal koşulları aynı ciddiyetle ele alırız. Reklam ve editöryel içerik ayrıdır.",
        "note_cta": "Hakkında ve editöryel ilkeler",
        "category_eyebrow": "Konu",
        "article_count": "{n} yazı",
        "empty_category": "Bu konudaki yazılar hazırlanıyor.",
        "not_found_title": "Sayfa bulunamadı",
        "not_found_desc": "Adres değişmiş veya yazı başka bir yere taşınmış olabilir. Ana sayfaya dönüp başka bir yazıya göz atın.",
        "not_found_cta": "Türkçe ana sayfa",
        "lang_switch_aria": "Dil seçin",
        "lang_switch_label": "TR",
        "alt_home_label": "English",
        "read": "Oku",
        "more": "tümü",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Reklam"
    },
    "ar": {
        "html_lang": "ar",
        "dir": "rtl",
        "lang_native": "العربية",
        "og_locale": "ar_AR",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — الأعمال التي يتجنبها الآخرون والرزق الشريف فيها",
        "home_og_title": "Craft & Coin — عمل حقيقي. مال شريف.",
        "home_desc": "يحكي Craft & Coin عن المهن التي تبقى فارغة لأن الآخرين يتجنبونها أو لا يرونها، وعن مصادر دخل إضافي حقيقية تبدأ برأس مال صغير، وفلسفة العمل: أن تلبي حاجة إنسان آخر في المجتمع. التكلفة والربح والشروط القانونية، بلا مبالغة.",
        "brand_sub": "عمل حقيقي، مال شريف",
        "skip": "انتقل إلى المحتوى",
        "primary_nav": "التنقل الرئيسي",
        "home": "الرئيسية",
        "about": "عن الموقع",
        "breadcrumb": "مسار الصفحة",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "أعمال يتجنبها الآخرون، وفيها <span class=\"nowrap\">رزق شريف</span>",
        "hero_desc": "مهن تُترك فارغة لأن الناس يتجنبونها أو يغفلون عنها، ودخل إضافي حقيقي يبدأ برأس مال صغير، وفلسفة عمل تقوم على تلبية حاجة إنسان آخر. التكلفة والربح والشروط القانونية، بلا مبالغة.",
        "hero_cta": "اقرأ المقال الأول",
        "hero_cta2": "عن Craft & Coin",
        "hero_points_aria": "المبادئ التحريرية",
        "hero_points": [
            "التحقق المباشر من المصادر الأولية — الإحصاء الكوري، وزارة الصحة، قوائم أسعار المصنّعين",
            "بلا مبالغة ولا وعود بالربح — التكلفة والمخاطر جزء من الصورة",
            "الفصل بين الإعلان والمحتوى التحريري"
        ],
        "featured": "المقال الأول",
        "featured_sub": "ابدأ من هنا",
        "latest": "الأحدث",
        "latest_sub": "مقالات نُشرت حديثًا",
        "categories": "تصفّح حسب الموضوع",
        "categories_sub": "ثلاثة مواضيع، معيار صادق واحد",
        "reading_time": "قراءة {n} دقيقة",
        "updated": "حُدِّث",
        "byline": "هيئة تحرير Craft & Coin",
        "toc": "في هذا المقال",
        "tags": "الوسوم",
        "affiliate_label": "إفصاح عن الروابط التسويقية",
        "affiliate_text": "قد تحتوي بعض الروابط في هذه الصفحة على روابط تسويق بالعمولة، وقد يتلقى الموقع عمولة عند الشراء عبرها.",
        "affiliate_extra": "لا تؤثر العمولات على معاييرنا ولا على استنتاجاتنا.",
        "post_disclaimer": "هذا المقال مبني على مصادر أولية موثقة ورؤية تحريرية، ولا يضمن ربحًا من أي مشروع. تحقق من القوانين والأنظمة المحلية السارية لدى الجهة المختصة قبل البدء.",
        "footer_disclaimer": "جميع محتويات Craft & Coin معلومات عامة ورؤية تحريرية، وليست استشارة استثمارية أو قانونية أو ضريبية. تختلف الأرباح بحسب المنطقة والموسم والشخص. تحقق من المتطلبات لدى البلدية أو مكتب الضرائب أو مختص قبل بدء أي عمل.",
        "footer_desc": "عمل حقيقي ومال شريف. حكايات عن أعمال يتجنبها الناس وواقع المشاريع صغيرة الرأس مال، بلا مبالغة.",
        "footer_explore": "المواضيع",
        "footer_site": "الموقع",
        "note_eyebrow": "السياسة التحريرية",
        "note_title": "الواقع بدلًا من المبالغة",
        "note_desc": "نتحقق من الإحصاءات الأولية وقوائم الأسعار الرسمية، ونتعامل مع التكلفة والمخاطر والشروط القانونية بالوزن نفسه. الإعلان والمحتوى التحريري منفصلان.",
        "note_cta": "عن الموقع وسياسة التحرير",
        "category_eyebrow": "موضوع",
        "article_count": "{n} مقال",
        "empty_category": "مقالات هذا الموضوع قيد الإعداد.",
        "not_found_title": "الصفحة غير موجودة",
        "not_found_desc": "قد يكون العنوان قد تغيّر أو نُقل المقال. عُد إلى الصفحة الرئيسية للعثور على قصة أخرى.",
        "not_found_cta": "الصفحة الرئيسية",
        "lang_switch_aria": "اختر اللغة",
        "lang_switch_label": "AR",
        "alt_home_label": "English",
        "read": "اقرأ",
        "more": "القائمة الكاملة",
        "back_arrow": "→",
        "rss_alt_label": "English",
        "ad_label": "إعلان"
    },
    "th": {
        "html_lang": "th",
        "dir": "ltr",
        "lang_native": "ไทย",
        "og_locale": "th_TH",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — งานที่คนอื่นเลี่ยง และรายได้สุจริตที่ซ่อนอยู่",
        "home_og_title": "Craft & Coin — งานจริง เงินสุจริต",
        "home_desc": "Craft & Coin เล่าเรื่องงานที่ว่างอยู่เพราะคนอื่นเลี่ยงหรือมองข้าม งานเสริมจริงที่เริ่มได้ด้วยทุนน้อย และปรัชญาของงานคือการตอบโจทย์ความต้องการของคนอื่นในสังคม ต้นทุน รายได้ และข้อกฎหมาย ตรวจสอบตามจริง ไม่กล่าวเกินจริง",
        "brand_sub": "งานจริง เงินสุจริต",
        "skip": "ข้ามไปยังเนื้อหา",
        "primary_nav": "เมนูหลัก",
        "home": "หน้าแรก",
        "about": "เกี่ยวกับเรา",
        "breadcrumb": "เส้นทางหน้า",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "งานที่คนอื่นเลี่ยง และ<span class=\"nowrap\">รายได้สุจริต</span>ที่อยู่ในนั้น",
        "hero_desc": "งานที่ว่างอยู่เพราะคนอื่นเลี่ยงหรือมองข้าม งานเสริมจริงที่เริ่มได้ด้วยทุนน้อย และปรัชญาของงานคือการตอบโจทย์ความต้องการของคนอื่น ต้นทุน รายได้ และข้อกฎหมาย ตรวจสอบตามจริง ไม่กล่าวเกินจริง",
        "hero_cta": "อ่านบทความแรก",
        "hero_cta2": "เกี่ยวกับ Craft & Coin",
        "hero_points_aria": "หลักการบรรณาธิการ",
        "hero_points": [
            "ตรวจแหล่งข้อมูลปฐมภูมิด้วยตนเอง — สถิติแห่งชาติกระทรวงสาธารณสุข ราคาประกาศของผู้ผลิต",
            "ไม่กล่าวเกินจริงและไม่รับประกันรายได้ — รวมต้นทุนและความเสี่ยง",
            "แยกโฆษณาออกจากเนื้อหา"
        ],
        "featured": "บทความแรก",
        "featured_sub": "เริ่มที่นี่",
        "latest": "ล่าสุด",
        "latest_sub": "บทความที่เพิ่งเผยแพร่",
        "categories": "เลือกดูตามหัวข้อ",
        "categories_sub": "สามหัวข้อ มาตรฐานเดียวที่ซื่อตรง",
        "reading_time": "อ่าน {n} นาที",
        "updated": "อัปเดต",
        "byline": "ทีมบรรณาธิการ Craft & Coin",
        "toc": "ในบทความนี้",
        "tags": "แท็ก",
        "affiliate_label": "แจ้งลิงก์พันธมิตร",
        "affiliate_text": "หน้าเหล่านี้อาจมีลิงก์พันธมิตร และเว็บไซต์อาจได้รับค่าคอมมิชชันเมื่อซื้อผ่านลิงก์นั้น",
        "affiliate_extra": "ค่าคอมมิชชันไม่ส่งผลต่อเกณฑ์หรือข้อสรุปของเรา",
        "post_disclaimer": "บทความนี้อ้างอิงแหล่งข้อมูลปฐมภูมิที่ตรวจสอบแล้วและมุมมองบรรณาธิการ ไม่รับประกันรายได้ของธุรกิจใด โปรดตรวจสอบกฎหมายและข้อกำหนดท้องถิ่นกับหน่วยงานที่เกี่ยวข้องก่อนเริ่ม",
        "footer_disclaimer": "เนื้อหาทั้งหมดของ Craft & Coin เป็นข้อมูลทั่วไปและมุมมองบรรณาธิการ ไม่ใช่คำแนะนำด้านการลงทุน ธุรกิจ กฎหมาย หรือภาษี รายได้แตกต่างตามพื้นที่ ฤดูกาล และบุคคล ปรึกษาหน่วยงานท้องถิ่น สำนักงานสรรพากร หรือผู้เชี่ยวชาญก่อนเริ่มธุรกิจ",
        "footer_desc": "งานจริง เงินสุจริต เรื่องเล่างานที่คนอื่นเลี่ยงและความจริงของธุรกิจทุนน้อย โดยไม่กล่าวเกินจริง",
        "footer_explore": "หัวข้อ",
        "footer_site": "เว็บไซต์",
        "note_eyebrow": "นโยบายบรรณาธิการ",
        "note_title": "ความจริงแทนคำโฆษณา",
        "note_desc": "เราตรวจสถิติปฐมภูมิและราคาประกาศทางการ และให้น้ำหนักกับต้นทุน ความเสี่ยง และข้อกฎหมายเท่าเทียมกัน โฆษณาและเนื้อหาแยกจากกัน",
        "note_cta": "เกี่ยวกับเราและนโยบายบรรณาธิการ",
        "category_eyebrow": "หัวข้อ",
        "article_count": "{n} บทความ",
        "empty_category": "กำลังเตรียมบทความในหัวข้อนี้",
        "not_found_title": "ไม่พบหน้าที่ต้องการ",
        "not_found_desc": "ที่อยู่อาจเปลี่ยนไปหรือบทความถูกย้าย กลับไปหน้าแรกเพื่อค้นหาเรื่องอื่น",
        "not_found_cta": "หน้าแรกภาษาไทย",
        "lang_switch_aria": "เลือกภาษา",
        "lang_switch_label": "TH",
        "alt_home_label": "English",
        "read": "อ่าน",
        "more": "ทั้งหมด",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "โฆษณา"
    },
    "bg": {
        "html_lang": "bg",
        "dir": "ltr",
        "lang_native": "Български",
        "og_locale": "bg_BG",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Работата, която другите отбягват, и честният доход в нея",
        "home_og_title": "Craft & Coin — Истински труд. Честни пари.",
        "home_desc": "Craft & Coin разказва за професиите, които остават празни, защото други ги отбягват или не ги забелязват, за реални допълнителни доходи с малко капитал и за философията на труда: да посрещаш нуждата на друг човек в обществото. Разходи, печалба и правни изисквания — проверени, без преувеличения.",
        "brand_sub": "Истински труд, честни пари",
        "skip": "Към съдържанието",
        "primary_nav": "Основна навигация",
        "home": "Начало",
        "about": "За сайта",
        "breadcrumb": "Навигационна пътека",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Работата, която другите отбягват — и <span class=\"nowrap\">честните пари</span> в нея",
        "hero_desc": "Професии, които остават празни, защото други ги отбягват или не ги забелязват; реални допълнителни доходи с малко капитал; и философия на труда, която посреща нуждата на друг човек. Разходи, печалба и правни изисквания, проверени без преувеличения.",
        "hero_cta": "Прочетете първото есе",
        "hero_cta2": "За Craft & Coin",
        "hero_points_aria": "Редакционни принципи",
        "hero_points": [
            "Проверка на първични източници — статистика, Министерство на здравеопазването, официални ценоразписи",
            "Без преувеличения и без обещания за доходи — с разходи и рискове",
            "Рекламата и редакционното съдържание са разделени"
        ],
        "featured": "Първото есе",
        "featured_sub": "Започнете тук",
        "latest": "Най-ново",
        "latest_sub": "Ново публикувани",
        "categories": "Преглед по тема",
        "categories_sub": "Три теми, един честен стандарт",
        "reading_time": "{n} мин четене",
        "updated": "Обновено",
        "byline": "Редакция Craft & Coin",
        "toc": "В това есе",
        "tags": "Етикети",
        "affiliate_label": "Разкриване на партньорски връзки",
        "affiliate_text": "Някои връзки на тази страница може да са партньорски и сайтът може да получи комисиона при покупка през тях.",
        "affiliate_extra": "Комисионите не променят нашите критерии и изводи.",
        "post_disclaimer": "Тази статия се основава на проверени първични източници и редакционна преценка и не гарантира доход от който и да е бизнес. Проверете действащите закони и местните изисквания в съответната институция, преди да започнете.",
        "footer_disclaimer": "Цялото съдържание на Craft & Coin е обща информация и редакционно мнение, а не инвестиционен, бизнес, правен или данъчен съвет. Доходите зависят от региона, сезона и човека. Консултирайте се с местната администрация, данъчната служба или специалист, преди да започнете.",
        "footer_desc": "Истински труд, честни пари. Истории за работата, която хората отбягват, и реалността на малкия бизнес — без преувеличения.",
        "footer_explore": "Теми",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакционна политика",
        "note_title": "Реалност вместо преувеличение",
        "note_desc": "Проверяваме първична статистика и официални ценоразписи и теглим разходи, риск и правни изисквания с еднаква тежест. Рекламата и редакцията са отделни.",
        "note_cta": "За сайта и редакционната политика",
        "category_eyebrow": "Тема",
        "article_count": "{n} статии",
        "empty_category": "Статии по тази тема предстоят.",
        "not_found_title": "Страницата не е намерена",
        "not_found_desc": "Адресът може да се е променил или статията да е преместена. Върнете се в началото, за да намерите друга история.",
        "not_found_cta": "Начало на български",
        "lang_switch_aria": "Изберете език",
        "lang_switch_label": "BG",
        "alt_home_label": "English",
        "read": "Прочетете",
        "more": "всички",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Реклама"
    },
    "ru": {
        "html_lang": "ru",
        "dir": "ltr",
        "lang_native": "Русский",
        "og_locale": "ru_RU",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Работа, которую другие обходят стороной, и честный доход в ней",
        "home_og_title": "Craft & Coin — Настоящий труд. Честные деньги.",
        "home_desc": "Craft & Coin рассказывает о профессиях, которые остаются свободными, потому что другие их избегают или не замечают, о реальном дополнительном доходе с небольшим капиталом и о философии труда: закрывать нужду другого человека в обществе. Расходы, доход и правовые требования — проверенные, без преувеличений.",
        "brand_sub": "Настоящий труд, честные деньги",
        "skip": "Перейти к содержанию",
        "primary_nav": "Основная навигация",
        "home": "Главная",
        "about": "О сайте",
        "breadcrumb": "Навигационная цепочка",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Работа, которую другие обходят стороной, и <span class=\"nowrap\">честные деньги</span> в ней",
        "hero_desc": "Профессии, которые пустуют, потому что другие их избегают или не замечают; реальный дополнительный доход с небольшим капиталом; и философия труда, которая закрывает нужду другого человека. Расходы, доход и правовые требования, проверенные без преувеличений.",
        "hero_cta": "Читать первое эссе",
        "hero_cta2": "О Craft & Coin",
        "hero_points_aria": "Редакционные принципы",
        "hero_points": [
            "Прямая проверка первоисточников — статистика, Минздрав, официальные прайсы производителей",
            "Без преувеличений и обещаний дохода — с расходами и рисками",
            "Реклама и редакция разделены"
        ],
        "featured": "Первое эссе",
        "featured_sub": "Начните здесь",
        "latest": "Новое",
        "latest_sub": "Недавно опубликованные",
        "categories": "По темам",
        "categories_sub": "Три темы, один честный стандарт",
        "reading_time": "{n} мин чтения",
        "updated": "Обновлено",
        "byline": "Редакция Craft & Coin",
        "toc": "В этом эссе",
        "tags": "Теги",
        "affiliate_label": "Раскрытие партнёрских связей",
        "affiliate_text": "Некоторые ссылки на этой странице могут быть партнёрскими, и сайт может получить комиссию при покупке через них.",
        "affiliate_extra": "Комиссии не меняют наши критерии и выводы.",
        "post_disclaimer": "Эта статья основана на проверенных первоисточниках и редакционном подходе и не гарантирует доход от какого-либо бизнеса. Проверьте действующие законы и местные требования в компетентном органе, прежде чем начинать.",
        "footer_disclaimer": "Весь контент Craft & Coin — общая информация и редакционное мнение, а не инвестиционная, деловая, правовая или налоговая консультация. Доход зависит от региона, сезона и человека. Перед началом дела проконсультируйтесь с местной администрацией, налоговой или специалистом.",
        "footer_desc": "Настоящий труд, честные деньги. Истории о работе, которую люди избегают, и о реальности малого бизнеса — без преувеличений.",
        "footer_explore": "Темы",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакционная политика",
        "note_title": "Реальность вместо преувеличений",
        "note_desc": "Мы проверяем первичную статистику и официальные прайсы и оцениваем расходы, риск и правовые требования с равным весом. Реклама и редакция разделены.",
        "note_cta": "О сайте и редакционной политике",
        "category_eyebrow": "Тема",
        "article_count": "{n} статей",
        "empty_category": "Статьи по этой теме скоро появятся.",
        "not_found_title": "Страница не найдена",
        "not_found_desc": "Адрес мог измениться, или статья была перемещена. Вернитесь на главную, чтобы найти другую историю.",
        "not_found_cta": "Главная страница",
        "lang_switch_aria": "Выберите язык",
        "lang_switch_label": "RU",
        "alt_home_label": "English",
        "read": "Читать",
        "more": "все",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Реклама"
    },
    "de": {
        "html_lang": "de",
        "dir": "ltr",
        "lang_native": "Deutsch",
        "og_locale": "de_DE",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Die Arbeit, die andere meiden, und das ehrliche Geld darin",
        "home_og_title": "Craft & Coin — Echte Arbeit. Ehrliches Geld.",
        "home_desc": "Craft & Coin erzählt von den Berufen, die leer bleiben, weil andere sie meiden oder übersehen, von echten Nebeneinkünften mit wenig Kapital und von einer Philosophie der Arbeit, die in der Gesellschaft die Not eines anderen Menschen stillt. Kosten, Verdienst und rechtliche Pflichten — geprüft, ohne Werbesprache.",
        "brand_sub": "Echte Arbeit, ehrliches Geld",
        "skip": "Zum Inhalt springen",
        "primary_nav": "Hauptnavigation",
        "home": "Startseite",
        "about": "Über uns",
        "breadcrumb": "Navigationspfad",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Die Arbeit, die andere meiden — und das <span class=\"nowrap\">ehrliche Geld</span> darin",
        "hero_desc": "Berufe, die leer bleiben, weil andere sie meiden oder übersehen; echte Nebeneinkünfte mit wenig Kapital; und eine Philosophie der Arbeit, die die Not eines anderen stillt. Kosten, Verdienst und rechtliche Pflichten, geprüft ohne Werbesprache.",
        "hero_cta": "Ersten Essay lesen",
        "hero_cta2": "Über Craft & Coin",
        "hero_points_aria": "Redaktionelle Grundsätze",
        "hero_points": [
            "Primärquellen direkt geprüft — Statistik, Gesundheitsministerium, offizielle Herstellerpreise",
            "Keine Werbesprache, keine Einkommensversprechen — Kosten und Risiken gehören dazu",
            "Werbung und Redaktion bleiben getrennt"
        ],
        "featured": "Erster Essay",
        "featured_sub": "Hier beginnen",
        "latest": "Neueste",
        "latest_sub": "Neu veröffentlicht",
        "categories": "Nach Thema stöbern",
        "categories_sub": "Drei Themen, ein ehrlicher Standard",
        "reading_time": "{n} Min. Lesezeit",
        "updated": "Aktualisiert",
        "byline": "Craft & Coin Redaktion",
        "toc": "In diesem Essay",
        "tags": "Schlagworte",
        "affiliate_label": "Affiliate-Hinweis",
        "affiliate_text": "Einige Links auf dieser Seite können Affiliate-Links sein, und die Website kann beim Kauf über sie eine Provision erhalten.",
        "affiliate_extra": "Provisionen ändern unsere Kriterien und Schlussfolgerungen nicht.",
        "post_disclaimer": "Dieser Artikel stützt sich auf geprüfte Primärquellen und redaktionelle Einschätzung und garantiert kein Einkommen aus einem Geschäft. Prüfen Sie vor einem Start die geltenden Gesetze und örtlichen Regelungen bei der zuständigen Stelle.",
        "footer_disclaimer": "Alle Inhalte von Craft & Coin sind allgemeine Information und redaktionelle Einschätzung, keine Anlage-, Geschäfts-, Rechts- oder Steuerberatung. Einkommen hängen von Region, Jahreszeit und Person ab. Klären Sie Anforderungen vor einem Start mit Kommune, Finanzamt oder Fachleuten.",
        "footer_desc": "Echte Arbeit, ehrliches Geld. Geschichten über Berufe, die andere meiden, und die Realität kleiner Selbstständigkeiten — ohne Werbesprache.",
        "footer_explore": "Themen",
        "footer_site": "Website",
        "note_eyebrow": "Redaktionelle Leitlinien",
        "note_title": "Realität statt Versprechen",
        "note_desc": "Wir prüfen Primärstatistiken und offizielle Preislisten und gewichten Kosten, Risiko und rechtliche Pflichten gleich. Werbung und Redaktion bleiben getrennt.",
        "note_cta": "Über uns und redaktionelle Leitlinien",
        "category_eyebrow": "Thema",
        "article_count": "{n} Artikel",
        "empty_category": "Artikel zu diesem Thema sind in Vorbereitung.",
        "not_found_title": "Seite nicht gefunden",
        "not_found_desc": "Die Adresse könnte sich geändert haben oder der Artikel wurde verschoben. Gehen Sie zur Startseite zurück und suchen Sie eine andere Geschichte.",
        "not_found_cta": "Deutsche Startseite",
        "lang_switch_aria": "Sprache wählen",
        "lang_switch_label": "DE",
        "alt_home_label": "English",
        "read": "Lesen",
        "more": "alle",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Werbung"
    },
    "fr": {
        "html_lang": "fr",
        "dir": "ltr",
        "lang_native": "Français",
        "og_locale": "fr_FR",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Le travail que les autres évitent, et l'argent honnête qu'il contient",
        "home_og_title": "Craft & Coin — Vrai travail. Argent honnête.",
        "home_desc": "Craft & Coin raconte les métiers laissés vacants parce que d'autres les évitent ou ne les voient pas, de vrais revenus d'appoint à petit capital, et une philosophie du travail : répondre au besoin d'un autre dans la société. Coûts, gains et obligations légales — vérifiés, sans surenchère.",
        "brand_sub": "Vrai travail, argent honnête",
        "skip": "Aller au contenu",
        "primary_nav": "Navigation principale",
        "home": "Accueil",
        "about": "À propos",
        "breadcrumb": "Fil d'Ariane",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Le travail que les autres évitent — et l'<span class=\"nowrap\">argent honnête</span> qu'il contient",
        "hero_desc": "Des métiers laissés vacants parce que d'autres les évitent ou ne les voient pas ; de vrais revenus d'appoint à petit capital ; et une philosophie du travail qui répond au besoin d'un autre. Coûts, gains et obligations légales, vérifiés sans surenchère.",
        "hero_cta": "Lire le premier essai",
        "hero_cta2": "À propos de Craft & Coin",
        "hero_points_aria": "Principes éditoriaux",
        "hero_points": [
            "Sources primaires vérifiées directement — statistiques, ministère de la Santé, tarifs officiels",
            "Pas de surenchère ni de promesse de revenus — coûts et risques inclus",
            "Publicité et éditorial tenus séparés"
        ],
        "featured": "Premier essai",
        "featured_sub": "Commencez ici",
        "latest": "Derniers articles",
        "latest_sub": "Nouvellement publiés",
        "categories": "Parcourir par thème",
        "categories_sub": "Trois thèmes, un même standard honnête",
        "reading_time": "{n} min de lecture",
        "updated": "Mis à jour",
        "byline": "La rédaction Craft & Coin",
        "toc": "Dans cet essai",
        "tags": "Mots-clés",
        "affiliate_label": "Déclaration d'affiliation",
        "affiliate_text": "Certains liens sur cette page peuvent être des liens d'affiliation, et le site peut recevoir une commission si vous achetez par leur intermédiaire.",
        "affiliate_extra": "Les commissions ne changent pas nos critères ni nos conclusions.",
        "post_disclaimer": "Cet article s'appuie sur des sources primaires vérifiées et un jugement éditorial ; il ne garantit aucun revenu. Vérifiez les lois et règles locales en vigueur auprès de l'administration compétente avant de commencer.",
        "footer_disclaimer": "Tout le contenu de Craft & Coin est une information générale et un point de vue éditorial, et non un conseil en investissement, en affaires, juridique ou fiscal. Les revenus varient selon la région, la saison et la personne. Renseignez-vous auprès de votre mairie, des impôts ou d'un professionnel avant de vous lancer.",
        "footer_desc": "Vrai travail, argent honnête. Des histoires sur les métiers que l'on évite et la réalité des petites activités à petit capital — sans surenchère.",
        "footer_explore": "Thèmes",
        "footer_site": "Site",
        "note_eyebrow": "Politique éditoriale",
        "note_title": "La réalité plutôt que la surenchère",
        "note_desc": "Nous vérifions les statistiques primaires et les tarifs officiels, et pesons coûts, risques et obligations légales à parts égales. Publicité et éditorial restent séparés.",
        "note_cta": "À propos et politique éditoriale",
        "category_eyebrow": "Thème",
        "article_count": "{n} article(s)",
        "empty_category": "Les articles sur ce thème arrivent bientôt.",
        "not_found_title": "Page introuvable",
        "not_found_desc": "L'adresse a peut-être changé ou l'article a été déplacé. Revenez à l'accueil pour trouver une autre histoire.",
        "not_found_cta": "Accueil en français",
        "lang_switch_aria": "Choisir la langue",
        "lang_switch_label": "FR",
        "alt_home_label": "English",
        "read": "Lire",
        "more": "tout",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Publicité"
    },
    "el": {
        "html_lang": "el",
        "dir": "ltr",
        "lang_native": "Ελληνικά",
        "og_locale": "el_GR",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Η δουλειά που αποφεύγουν οι άλλοι και το τίμιο κέρδος μέσα της",
        "home_og_title": "Craft & Coin — Πραγματική δουλειά. Τίμια χρήματα.",
        "home_desc": "Το Craft & Coin αφηγείται τα επαγγέλματα που μένουν κενά επειδή οι άλλοι τα αποφεύγουν ή δεν τα προσέχουν, πραγματικά συμπληρωματικά εισοδήματα με μικρό κεφάλαιο και μια φιλοσοφία της δουλειάς: να καλύπτεις την ανάγκη ενός άλλου ανθρώπου στην κοινωνία. Κόστος, κέρδος και νομικές υποχρεώσεις — ελεγμένα, χωρίς υπερβολές.",
        "brand_sub": "Πραγματική δουλειά, τίμια χρήματα",
        "skip": "Μετάβαση στο περιεχόμενο",
        "primary_nav": "Κύρια πλοήγηση",
        "home": "Αρχική",
        "about": "Σχετικά",
        "breadcrumb": "Διαδρομή",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Η δουλειά που αποφεύγουν οι άλλοι — και το <span class=\"nowrap\">τίμιο κέρδος</span> μέσα της",
        "hero_desc": "Επαγγέλματα που μένουν κενά επειδή οι άλλοι τα αποφεύγουν ή τα προσπερνούν· πραγματικά συμπληρωματικά εισοδήματα με μικρό κεφάλαιο· και μια φιλοσοφία της δουλειάς που καλύπτει την ανάγκη ενός άλλου. Κόστος, κέρδος και νομικές υποχρεώσεις, ελεγμένα χωρίς υπερβολές.",
        "hero_cta": "Διάβασε το πρώτο κείμενο",
        "hero_cta2": "Σχετικά με το Craft & Coin",
        "hero_points_aria": "Συντακτικές αρχές",
        "hero_points": [
            "Άμεσος έλεγχος πρωτογενών πηγών — στατιστική, Υπουργείο Υγείας, επίσημοι τιμοκατάλογοι",
            "Χωρίς υπερβολές και υποσχέσεις εισοδήματος — με κόστος και κίνδυνο",
            "Η διαφήμιση μένει χωριστά από τη σύνταξη"
        ],
        "featured": "Πρώτο κείμενο",
        "featured_sub": "Ξεκίνα εδώ",
        "latest": "Πρόσφατα",
        "latest_sub": "Νέες δημοσιεύσεις",
        "categories": "Περιήγηση ανά θέμα",
        "categories_sub": "Τρία θέματα, ένα τίμιο πρότυπο",
        "reading_time": "{n} λεπτά ανάγνωση",
        "updated": "Ενημερώθηκε",
        "byline": "Συντακτική ομάδα Craft & Coin",
        "toc": "Σε αυτό το κείμενο",
        "tags": "Ετικέτες",
        "affiliate_label": "Γνωστοποίηση συνεργασιών",
        "affiliate_text": "Ορισμένοι σύνδεσμοι σε αυτή τη σελίδα μπορεί να είναι σύνδεσμοι συνεργασίας και το site μπορεί να λάβει προμήθεια αν αγοράσεις μέσω αυτών.",
        "affiliate_extra": "Οι προμήθειες δεν αλλάζουν τα κριτήρια και τα συμπεράσματά μας.",
        "post_disclaimer": "Το άρθρο βασίζεται σε ελεγμένες πρωτογενείς πηγές και συντακτική κρίση και δεν εγγυάται εισόδημα από καμία επιχείρηση. Έλεγξε τους ισχύοντες νόμους και τους τοπικούς κανόνες στην αρμόδια υπηρεσία πριν ξεκινήσεις.",
        "footer_disclaimer": "Όλο το περιεχόμενο του Craft & Coin είναι γενική πληροφορία και συντακτική άποψη, όχι επενδυτική, επιχειρηματική, νομική ή φορολογική συμβουλή. Το εισόδημα διαφέρει ανά περιοχή, εποχή και άτομο. Ρώτησε τον δήμο, την εφορία ή έναν ειδικό πριν ξεκινήσεις.",
        "footer_desc": "Πραγματική δουλειά, τίμια χρήματα. Ιστορίες για τα επαγγέλματα που αποφεύγουν οι άνθρωποι και την πραγματικότητα των μικρών επιχειρήσεων — χωρίς υπερβολές.",
        "footer_explore": "Θέματα",
        "footer_site": "Ιστότοπος",
        "note_eyebrow": "Συντακτική πολιτική",
        "note_title": "Πραγματικότητα αντί υπερβολής",
        "note_desc": "Ελέγχουμε πρωτογενή στατιστικά και επίσημους τιμοκαταλόγους, και ζυγίζουμε το ίδιο κόστος, κίνδυνο και νομικές υποχρεώσεις. Διαφήμιση και σύνταξη μένουν χωριστά.",
        "note_cta": "Σχετικά και συντακτική πολιτική",
        "category_eyebrow": "Θέμα",
        "article_count": "{n} άρθρα",
        "empty_category": "Άρθρα για αυτό το θέμα έρχονται σύντομα.",
        "not_found_title": "Η σελίδα δεν βρέθηκε",
        "not_found_desc": "Η διεύθυνση μπορεί να άλλαξε ή το άρθρο να μετακινήθηκε. Επίστρεψε στην αρχική για να βρεις άλλη ιστορία.",
        "not_found_cta": "Ελληνική αρχική",
        "lang_switch_aria": "Επιλογή γλώσσας",
        "lang_switch_label": "EL",
        "alt_home_label": "English",
        "read": "Διάβασε",
        "more": "όλα",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Διαφήμιση"
    },
    "pl": {
        "html_lang": "pl",
        "dir": "ltr",
        "lang_native": "Polski",
        "og_locale": "pl_PL",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Praca, której inni unikają, i uczciwe pieniądze w niej",
        "home_og_title": "Craft & Coin — Prawdziwa praca. Uczciwe pieniądze.",
        "home_desc": "Craft & Coin opowiada o zawodach, które zostają puste, bo inni ich unikają albo nie zauważają, o realnych dodatkowych dochodach z małym kapitałem i o filozofii pracy: zaspokajać w społeczeństwie potrzebę drugiego człowieka. Koszty, zarobki i wymogi prawne — sprawdzone, bez przesady.",
        "brand_sub": "Prawdziwa praca, uczciwe pieniądze",
        "skip": "Przejdź do treści",
        "primary_nav": "Nawigacja główna",
        "home": "Strona główna",
        "about": "O nas",
        "breadcrumb": "Ścieżka nawigacji",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Praca, której inni unikają — i <span class=\"nowrap\">uczciwe pieniądze</span> w niej",
        "hero_desc": "Zawody, które zostają puste, bo inni ich unikają albo nie zauważają; realne dodatkowe dochody z małym kapitałem; i filozofia pracy, która zaspokaja potrzebę drugiego człowieka. Koszty, zarobki i wymogi prawne, sprawdzone bez przesady.",
        "hero_cta": "Przeczytaj pierwszy esej",
        "hero_cta2": "O Craft & Coin",
        "hero_points_aria": "Zasady redakcyjne",
        "hero_points": [
            "Bezpośrednie sprawdzanie źródeł pierwotnych — statystyka, Ministerstwo Zdrowia, oficjalne cenniki producentów",
            "Bez przesady i obietnic zarobku — wraz z kosztami i ryzykiem",
            "Reklama oddzielona od treści redakcyjnych"
        ],
        "featured": "Pierwszy esej",
        "featured_sub": "Zacznij tutaj",
        "latest": "Najnowsze",
        "latest_sub": "Świeżo opublikowane",
        "categories": "Przeglądaj według tematu",
        "categories_sub": "Trzy tematy, jeden uczciwy standard",
        "reading_time": "{n} min czytania",
        "updated": "Zaktualizowano",
        "byline": "Redakcja Craft & Coin",
        "toc": "W tym eseju",
        "tags": "Tagi",
        "affiliate_label": "Ujawnienie linków partnerskich",
        "affiliate_text": "Niektóre linki na tej stronie mogą być linkami partnerskimi, a serwis może otrzymać prowizję od zakupu przez nie.",
        "affiliate_extra": "Prowizje nie zmieniają naszych kryteriów ani wniosków.",
        "post_disclaimer": "Ten artykuł opiera się na sprawdzonych źródłach pierwotnych i ocenie redakcji; nie gwarantuje zarobku z żadnej działalności. Przed rozpoczęciem sprawdź obowiązujące przepisy i lokalne wymogi w odpowiednim urzędzie.",
        "footer_disclaimer": "Cała treść Craft & Coin to ogólna informacja i opinia redakcji, a nie doradztwo inwestycyjne, biznesowe, prawne ani podatkowe. Zarobki zależą od regionu, sezonu i osoby. Przed startem skonsultuj się z urzędem gminy, urzędem skarbowym lub specjalistą.",
        "footer_desc": "Prawdziwa praca, uczciwe pieniądze. Historie o zawodach, których ludzie unikają, i o realiach małych działalności — bez przesady.",
        "footer_explore": "Tematy",
        "footer_site": "Serwis",
        "note_eyebrow": "Polityka redakcyjna",
        "note_title": "Rzeczywistość zamiast przesady",
        "note_desc": "Sprawdzamy pierwotne statystyki i oficjalne cenniki, a koszty, ryzyko i wymogi prawne traktujemy równie poważnie. Reklama i redakcja są oddzielone.",
        "note_cta": "O nas i polityka redakcyjna",
        "category_eyebrow": "Temat",
        "article_count": "{n} artykułów",
        "empty_category": "Artykuły na ten temat już wkrótce.",
        "not_found_title": "Nie znaleziono strony",
        "not_found_desc": "Adres mógł się zmienić lub artykuł został przeniesiony. Wróć na stronę główną, aby znaleźć inną historię.",
        "not_found_cta": "Polska strona główna",
        "lang_switch_aria": "Wybierz język",
        "lang_switch_label": "PL",
        "alt_home_label": "English",
        "read": "Czytaj",
        "more": "wszystkie",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Reklama"
    },
    "ky": {
        "html_lang": "ky",
        "dir": "ltr",
        "lang_native": "Кыргызча",
        "og_locale": "ky_KG",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — Башкалар качкан эмгек жана анын ичиндеги акыйкат киреше",
        "home_og_title": "Craft & Coin — Чыныгы эмгек. Акыйкат акча.",
        "home_desc": "Craft & Coin башкалар качкан же байкабагандыктан бош калган кесиптерди, аз каражат менен башталган чыныгы кошумча кирешелерди жана эмгектин философиясын — коомдо башка бирөөнүн муктаждыгын канааттандырууну — баяндайт. Чыгым, киреше жана укуктук талаптар — текшерилген, ашыкча кооздоосуз.",
        "brand_sub": "Чыныгы эмгек, акыйкат акча",
        "skip": "Мазмунга өтүү",
        "primary_nav": "Негизги меню",
        "home": "Башкы бет",
        "about": "Сайт жөнүндө",
        "breadcrumb": "Учурдагы жер",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "Башкалар качкан эмгек — жана анын ичиндеги <span class=\"nowrap\">акыйкат киреше</span>",
        "hero_desc": "Башкалар качкан же байкабагандыктан бош калган кесиптер; аз каражат менен башталган чыныгы кошумча кирешелер; жана башка бирөөнүн муктаждыгын канааттандырган эмгектин философиясы. Чыгым, киреше жана укуктук талаптар, ашыкча кооздоосуз.",
        "hero_cta": "Биринчи макаланы окуу",
        "hero_cta2": "Craft & Coin жөнүндө",
        "hero_points_aria": "Редакциялык принциптер",
        "hero_points": [
            "Баштапкы булактар түз текшерилет — статистика, Саламаттык сактоо министрлиги, расмий баа тизмелери",
            "Ашыкча мактоо жана киреше кепилдиги жок — чыгым менен тобокелдик кошо",
            "Жарнак менен редакциялык мазмун бөлүнгөн"
        ],
        "featured": "Биринчи макала",
        "featured_sub": "Бул жерден баштаңыз",
        "latest": "Эң жаңы",
        "latest_sub": "Жаңы чыккандар",
        "categories": "Тема боюнча тандаңыз",
        "categories_sub": "Үч тема, бир акыйкат стандарт",
        "reading_time": "{n} мүнөт окуу",
        "updated": "Жаңыланды",
        "byline": "Craft & Coin редакциясы",
        "toc": "Бул макаланын мазмуну",
        "tags": "Тегдер",
        "affiliate_label": "Аффилиат эскертүүсү",
        "affiliate_text": "Бул баракчадагы айрым шилтемелер аффилиаттык шилтемелер болушу мүмкүн; алар аркылуу сатып алсаңыз, сайт комиссия ала алат.",
        "affiliate_extra": "Комиссиялар биздин критерийлерге жана жыйынтыктарга таасир кылбайт.",
        "post_disclaimer": "Бул макала текшерилген баштапкы булактарга жана редакциялык көз карашка таянат, эч бир бизнестин кирешесин кепилдебейт. Баштоодон мурун колдонуудагы мыйзамдарды жана жергиликтүү эрежелерди ыйгарымдуу органдан текшериңиз.",
        "footer_disclaimer": "Craft & Coin'дун бардык мазмуну жалпы маалымат жана редакциялык пикир, инвестициялык, бизнес, укуктук же салыктык кеңеш эмес. Киреше аймакка, сезонго жана адамга жараша өзгөрөт. Баштоодон мурун жергиликтүү бийликтен, салык кызматынан же адистен кеңеш алыңыз.",
        "footer_desc": "Чыныгы эмгек, акыйкат акча. Адамдар качкан кесиптер жана аз капиталдуу бизнестин чыныгы абалы жөнүндө ашыкча кооздоосуз баяндаган жазуулар.",
        "footer_explore": "Темалар",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакциялык саясат",
        "note_title": "Ашыкча сөздүн ордуна чыныгы абал",
        "note_desc": "Баштапкы статистиканы жана расмий баа тизмелерин текшерип, чыгым, тобокелдик жана укуктук талаптарды бирдей салмакта карайбыз. Жарнак менен редакция өз-өзүнчө.",
        "note_cta": "Сайт жөнүндө жана редакциялык саясат",
        "category_eyebrow": "Тема",
        "article_count": "{n} макала",
        "empty_category": "Бул тема боюнча макалалар даярдалып жатат.",
        "not_found_title": "Баракча табылган жок",
        "not_found_desc": "Дарек өзгөргөн же макала башка жерге жылган болушу мүмкүн. Башкы бетке кайтып, башка окуяны табыңыз.",
        "not_found_cta": "Кыргыз тилиндеги башкы бет",
        "lang_switch_aria": "Тилди тандаңыз",
        "lang_switch_label": "KY",
        "alt_home_label": "English",
        "read": "Окуу",
        "more": "баары",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Жарнак"
    },
    "ja": {
        "html_lang": "ja",
        "dir": "ltr",
        "lang_native": "日本語",
        "og_locale": "ja_JP",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — 人が避ける仕事に、まっとうな収入がある",
        "home_og_title": "Craft & Coin — 手でつくる仕事、まっすぐ稼ぐお金",
        "home_desc": "Craft & Coin は、人が避けたり知らなかったりして空いている仕事、小さな元手で始められる本当の副収入、そして「社会で誰かの必要を満たすこと」という仕事の哲学を語ります。費用・収入・法的要件を誇張せずに確かめます。",
        "brand_sub": "手でつくる仕事、まっすぐ稼ぐお金",
        "skip": "本文へスキップ",
        "primary_nav": "メインメニュー",
        "home": "ホーム",
        "about": "サイトについて",
        "breadcrumb": "現在の位置",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "人が避ける仕事に、<span class=\"nowrap\">まっとうな収入</span>がある",
        "hero_desc": "人が避けたり知らなかったりして空いている仕事、小さな元手で始められる本当の副収入、そして誰かの必要を満たすという仕事の哲学。費用・収入・法的要件を誇張せずに確かめます。",
        "hero_cta": "最初の記事を読む",
        "hero_cta2": "Craft & Coin について",
        "hero_points_aria": "編集方針",
        "hero_points": [
            "統計庁・保健福祉部・メーカー公式価格など一次資料を直接確認",
            "誇張も収入保証もなし — 費用とリスクも同じ重さで",
            "広告・アフィリエイトと編集を分離"
        ],
        "featured": "最初の記事",
        "featured_sub": "まず読む記事",
        "latest": "最新記事",
        "latest_sub": "新しく公開した記事",
        "categories": "テーマから探す",
        "categories_sub": "3つのテーマ、ひとつの誠実な基準",
        "reading_time": "{n}分で読めます",
        "updated": "更新",
        "byline": "Craft & Coin 編集部",
        "toc": "この記事の目次",
        "tags": "タグ",
        "affiliate_label": "アフィリエイト開示",
        "affiliate_text": "本ページの一部のリンクはアフィリエイトリンクであり、リンク経由で購入された場合にサイトが一定の手数料を受け取ることがあります。",
        "affiliate_extra": "手数料の有無は記事の基準や結論に影響しません。",
        "post_disclaimer": "この記事は確認済みの一次資料と編集の視点に基づくもので、特定の事業の収入を保証するものではありません。開始前に、関連法令と管轄機関の案内を必ず確認してください。",
        "footer_disclaimer": "Craft & Coin のすべてのコンテンツは一般的な情報と編集の見解であり、投資・事業・法律・税務の助言ではありません。収入は地域・季節・個人によって異なります。開始前に自治体・税務署・専門家に確認してください。",
        "footer_desc": "手でつくる仕事、まっすぐ稼ぐお金。人が避ける仕事と小さな元手の事業の現実を、誇張せずに語ります。",
        "footer_explore": "テーマ",
        "footer_site": "サイト",
        "note_eyebrow": "編集方針",
        "note_title": "誇張の代わりに現実を",
        "note_desc": "一次統計と公式価格を確認し、費用・リスク・法的要件を同じ重さで扱います。広告と編集は分離されています。",
        "note_cta": "サイトについて・編集方針",
        "category_eyebrow": "テーマ",
        "article_count": "記事 {n} 件",
        "empty_category": "このテーマの記事を準備中です。もうすぐ公開します。",
        "not_found_title": "ページが見つかりません",
        "not_found_desc": "アドレスが変わったか、記事が移動した可能性があります。ホームに戻って別の記事を探してください。",
        "not_found_cta": "日本語ホームへ",
        "lang_switch_aria": "言語を選択",
        "lang_switch_label": "JA",
        "alt_home_label": "English",
        "read": "読む",
        "more": "一覧へ",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "広告"
    },
    "zh": {
        "html_lang": "zh",
        "dir": "ltr",
        "lang_native": "简体中文",
        "og_locale": "zh_CN",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — 别人不愿做的活，里面藏着干净的钱",
        "home_og_title": "Craft & Coin — 踏实做事，干净挣钱",
        "home_desc": "Craft & Coin 讲述那些因为别人嫌弃或看不见而空着的行当、低资本就能上手的真实副业，以及「在社会中满足他人的需要」这一工作哲学。成本、收入与法律要件，实打实查证，不夸大。",
        "brand_sub": "踏实做事，干净挣钱",
        "skip": "跳到正文",
        "primary_nav": "主导航",
        "home": "首页",
        "about": "关于",
        "breadcrumb": "当前位置",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "别人不愿做的活，<span class=\"nowrap\">干净的钱</span>就在里面",
        "hero_desc": "因为别人嫌弃或看不见而空着的行当，低资本就能上手的真实副业，以及满足他人需要的工作哲学。成本、收入与法律要件，实打实查证，不夸大。",
        "hero_cta": "阅读首篇文章",
        "hero_cta2": "关于 Craft & Coin",
        "hero_points_aria": "编辑原则",
        "hero_points": [
            "直接核对一手资料——统计厅、保健福祉部、厂商官方价目表",
            "不夸大、不保证收入——成本与风险同样写清",
            "广告与编辑内容分开"
        ],
        "featured": "首篇文章",
        "featured_sub": "从这里开始",
        "latest": "最新",
        "latest_sub": "最新发布",
        "categories": "按主题浏览",
        "categories_sub": "三个主题，一套诚实标准",
        "reading_time": "阅读约 {n} 分钟",
        "updated": "更新于",
        "byline": "Craft & Coin 编辑部",
        "toc": "本文目录",
        "tags": "标签",
        "affiliate_label": "联盟链接披露",
        "affiliate_text": "本页面的部分链接为联盟链接；通过链接购买时，网站可能获得一定比例的佣金。",
        "affiliate_extra": "佣金不会改变我们的标准和结论。",
        "post_disclaimer": "本文基于已核实的一手资料与编辑判断，不保证任何生意的收入。开始前请向主管部门核实现行法律与当地规定。",
        "footer_disclaimer": "Craft & Coin 的全部内容为一般信息与编辑观点，不构成投资、经营、法律或税务建议。收入因地区、季节与个人而异。开始之前请咨询当地政府、税务部门或专业人士。",
        "footer_desc": "踏实做事，干净挣钱。讲述别人嫌弃的行当与低资本生意的现实，不夸大。",
        "footer_explore": "主题",
        "footer_site": "网站",
        "note_eyebrow": "编辑方针",
        "note_title": "写现实，不写噱头",
        "note_desc": "核对一手统计与官方价格，成本、风险与法律要件同样重视。广告与编辑内容分开。",
        "note_cta": "关于与编辑方针",
        "category_eyebrow": "主题",
        "article_count": "{n} 篇文章",
        "empty_category": "该主题的文章正在准备中。",
        "not_found_title": "页面未找到",
        "not_found_desc": "地址可能已变更，或文章已移动。请返回首页查找其他故事。",
        "not_found_cta": "中文首页",
        "lang_switch_aria": "选择语言",
        "lang_switch_label": "ZH",
        "alt_home_label": "English",
        "read": "阅读",
        "more": "全部",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "广告"
    },
    "es": {
        "html_lang": "es",
        "dir": "ltr",
        "lang_native": "Español",
        "og_locale": "es_ES",
        "site_title_suffix": "Craft & Coin",
        "home_title": "Craft & Coin — El trabajo que otros evitan y el dinero honesto que contiene",
        "home_og_title": "Craft & Coin — Trabajo real. Dinero honesto.",
        "home_desc": "Craft & Coin cuenta la historia de los oficios que quedan libres porque otros los evitan o no los ven, de ingresos extra reales que empiezan con poco capital y de una filosofía del trabajo: cubrir en la sociedad la necesidad de otra persona. Costes, ganancias y requisitos legales, comprobados sin exageraciones.",
        "brand_sub": "Trabajo real, dinero honesto",
        "skip": "Saltar al contenido",
        "primary_nav": "Navegación principal",
        "home": "Inicio",
        "about": "Acerca de",
        "breadcrumb": "Ruta de navegación",
        "hero_eyebrow": "Craft & Coin",
        "hero_title": "El trabajo que otros evitan — y el <span class=\"nowrap\">dinero honesto</span> que contiene",
        "hero_desc": "Oficios que quedan libres porque otros los evitan o no los ven; ingresos extra reales que empiezan con poco capital; y una filosofía del trabajo que cubre la necesidad de otra persona. Costes, ganancias y requisitos legales, comprobados sin exageraciones.",
        "hero_cta": "Leer el primer ensayo",
        "hero_cta2": "Acerca de Craft & Coin",
        "hero_points_aria": "Principios editoriales",
        "hero_points": [
            "Fuentes primarias comprobadas directamente — estadística, Ministerio de Salud, tarifas oficiales",
            "Sin exageraciones ni promesas de ingresos: costes y riesgos incluidos",
            "La publicidad y lo editorial se mantienen separados"
        ],
        "featured": "Primer ensayo",
        "featured_sub": "Empieza aquí",
        "latest": "Lo más reciente",
        "latest_sub": "Recién publicado",
        "categories": "Ver por tema",
        "categories_sub": "Tres temas, un mismo criterio honesto",
        "reading_time": "{n} min de lectura",
        "updated": "Actualizado",
        "byline": "Equipo editorial de Craft & Coin",
        "toc": "En este ensayo",
        "tags": "Etiquetas",
        "affiliate_label": "Divulgación de afiliados",
        "affiliate_text": "Algunos enlaces de esta página son enlaces de afiliado y el sitio puede recibir una comisión si compras a través de ellos.",
        "affiliate_extra": "Las comisiones no cambian nuestros criterios ni nuestras conclusiones.",
        "post_disclaimer": "Este artículo se basa en fuentes primarias verificadas y criterio editorial, y no garantiza ingresos de ningún negocio. Comprueba las leyes vigentes y las normas locales en el organismo competente antes de empezar.",
        "footer_disclaimer": "Todo el contenido de Craft & Coin es información general y opinión editorial, no asesoramiento de inversión, negocios, legal ni fiscal. Los ingresos varían según la región, la temporada y la persona. Consulta con tu ayuntamiento, hacienda o un profesional antes de empezar.",
        "footer_desc": "Trabajo real, dinero honesto. Historias sobre los oficios que la gente evita y la realidad de los pequeños negocios, sin exageraciones.",
        "footer_explore": "Temas",
        "footer_site": "Sitio",
        "note_eyebrow": "Política editorial",
        "note_title": "Realidad en lugar de exageración",
        "note_desc": "Comprobamos estadísticas primarias y tarifas oficiales, y damos el mismo peso a costes, riesgos y requisitos legales. La publicidad y lo editorial se mantienen separados.",
        "note_cta": "Acerca de y política editorial",
        "category_eyebrow": "Tema",
        "article_count": "{n} artículo(s)",
        "empty_category": "Los artículos sobre este tema están en camino.",
        "not_found_title": "Página no encontrada",
        "not_found_desc": "Puede que la dirección haya cambiado o que el artículo se haya movido. Vuelve al inicio para encontrar otra historia.",
        "not_found_cta": "Inicio en español",
        "lang_switch_aria": "Elegir idioma",
        "lang_switch_label": "ES",
        "alt_home_label": "English",
        "read": "Leer",
        "more": "todos",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Publicidad"
    }
}

CALLOUT_LABELS = {
    "ko": {"summary": "핵심 요약", "note": "참고", "warning": "주의", "tip": "핵심 요약"},
    "en": {"summary": "At a glance", "note": "Note", "warning": "Caution", "tip": "At a glance"},
    "tr": {"summary": "Kısaca", "note": "Not", "warning": "Dikkat", "tip": "Kısaca"},
    "ar": {"summary": "ملخص سريع", "note": "ملاحظة", "warning": "تحذير", "tip": "ملخص سريع"},
    "th": {"summary": "สรุปสั้น ๆ", "note": "หมายเหตุ", "warning": "ข้อควรระวัง", "tip": "สรุปสั้น ๆ"},
    "bg": {"summary": "Накратко", "note": "Бележка", "warning": "Внимание", "tip": "Накратко"},
    "ru": {"summary": "Коротко", "note": "Примечание", "warning": "Внимание", "tip": "Коротко"},
    "de": {"summary": "Auf einen Blick", "note": "Hinweis", "warning": "Vorsicht", "tip": "Auf einen Blick"},
    "fr": {"summary": "L'essentiel", "note": "Remarque", "warning": "Attention", "tip": "L'essentiel"},
    "el": {"summary": "Με μια ματιά", "note": "Σημείωση", "warning": "Προσοχή", "tip": "Με μια ματιά"},
    "pl": {"summary": "W skrócie", "note": "Uwaga", "warning": "Ostrożnie", "tip": "W skrócie"},
    "ky": {"summary": "Кыскача", "note": "Эскертүү", "warning": "Абайлаңыз", "tip": "Кыскача"},
    "ja": {"summary": "要点", "note": "注記", "warning": "注意", "tip": "要点"},
    "zh": {"summary": "要点速览", "note": "备注", "warning": "注意", "tip": "要点速览"},
    "es": {"summary": "En resumen", "note": "Nota", "warning": "Precaución", "tip": "En resumen"},
}

# Right-to-left languages (adds dir="rtl" to <html> and RTL CSS adjustments).
RTL_LANGS = {"ar", "he", "fa", "ur"}

# Localised month names for display dates (index 1..12).
MONTHS: dict[str, list[str]] = {
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
    "th": ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"],
    "bg": ["януари", "февруари", "март", "април", "май", "юни", "юли", "август", "септември", "октомври", "ноември", "декември"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "el": ["Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου", "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου", "Νοεμβρίου", "Δεκεμβρίου"],
    "pl": ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"],
    "ky": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"],
    "ja": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "zh": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
}

# RFC 5646 language tags for RSS <language>.
RSS_LANG_CODES: dict[str, str] = {
    "ko": "ko-KR",
    "en": "en-US",
    "tr": "tr-TR",
    "ar": "ar",
    "th": "th-TH",
    "bg": "bg-BG",
    "ru": "ru-RU",
    "de": "de-DE",
    "fr": "fr-FR",
    "el": "el-GR",
    "pl": "pl-PL",
    "ky": "ky-KG",
    "ja": "ja-JP",
    "zh": "zh-CN",
    "es": "es-ES",
}

COVER_VARIANTS = ["", "card-cover--alt", "card-cover--sand"]

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as fh:
        cfg = json.load(fh)
    # Defaults for optional SEO keys so build.py never crashes on a partial config.
    for key in (
        "google_site_verification",
        "naver_site_verification",
        "bing_site_verification",
        "yandex_verification",
        "custom_domain",
    ):
        cfg.setdefault(key, "")
    cfg.setdefault("adsense", {})
    cfg["adsense"].setdefault("client", "")
    cfg["adsense"].setdefault("slots", {})
    cfg.setdefault("affiliate", {})
    return cfg


CFG = load_config()
SITE_URL = CFG["site_url"].rstrip("/")
_PARSED = urlparse(SITE_URL)
ORIGIN = f"{_PARSED.scheme}://{_PARSED.netloc}"
PREFIX = _PARSED.path.rstrip("/")  # "" for a root domain / user site
DEFAULT_LANG = CFG.get("default_lang", "ko")
LANGS: list[str] = list(CFG.get("languages", ["ko", "en"]))
CATEGORIES: list[dict] = CFG.get("categories", [])
CATEGORY_BY_SLUG = {c["slug"]: c for c in CATEGORIES}


def _asset_version() -> str:
    """Short cache-busting hash of the CSS/JS bundle (changes only when assets change)."""
    digest = hashlib.sha256()
    for rel in ("assets/css/style.css", "assets/js/site.js"):
        path = STATIC_DIR / rel
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()[:10]


ASSET_VER = _asset_version()


def ui_for(lang: str) -> dict:
    return STRINGS.get(lang, STRINGS[DEFAULT_LANG])


def href(path: str) -> str:
    """Root-relative href including any sub-path in site_url."""
    if not path.startswith("/"):
        path = "/" + path
    return f"{PREFIX}{path}"


def abs_url(path: str) -> str:
    if not path.startswith("/"):
        path = "/" + path
    return f"{ORIGIN}{PREFIX}{path}"


def home_path(lang: str) -> str:
    return "/" if lang == DEFAULT_LANG else f"/{lang}/"


def post_path(post: "Post") -> str:
    return f"/{post.lang}/{post.slug}/"


def category_path(lang: str, slug: str) -> str:
    return f"/{lang}/category/{slug}/"


def rss_path(lang: str) -> str:
    return "/rss.xml" if lang == DEFAULT_LANG else f"/{lang}/rss.xml"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def attr(text: str) -> str:
    return html.escape(str(text), quote=True)


_TEMPLATE_CACHE: dict[str, str] = {}


def fill(template_name: str, mapping: dict) -> str:
    if template_name not in _TEMPLATE_CACHE:
        _TEMPLATE_CACHE[template_name] = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")

    def repl(match: re.Match) -> str:
        key = match.group(1)
        cur = mapping
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                raise KeyError(f"Template {template_name}: missing value for {{{{{key}}}}}")
        if isinstance(cur, (list, tuple)):
            return "\n".join(str(x) for x in cur)
        return str(cur)

    return re.sub(r"\{\{([\w.]+)\}\}", repl, _TEMPLATE_CACHE[template_name])


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def format_date_iso(iso: str, lang: str) -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%d")
    except ValueError:
        return iso
    if lang == "ko":
        return f"{dt.year}년 {dt.month}월 {dt.day}일"
    if lang in ("ja", "zh"):
        return f"{dt.year}年{dt.month}月{dt.day}日"
    if lang in MONTHS:
        return f"{dt.day} {MONTHS[lang][dt.month - 1]} {dt.year}"
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def strip_tags(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def format_datetime_rfc822(iso: str) -> str:
    dt = datetime.strptime(iso, "%Y-%m-%d").replace(hour=9, minute=0, tzinfo=KST)
    return format_datetime(dt)


# ---------------------------------------------------------------------------
# Front matter + Markdown
# ---------------------------------------------------------------------------


def parse_front_matter(text: str) -> tuple[dict, str]:
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    lines = text.split("\n")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {}, text
    meta: dict = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if value.startswith("[") or value.startswith('"') or value.startswith("{"):
            try:
                meta[key] = json.loads(value)
                continue
            except json.JSONDecodeError:
                if value.startswith("[") and value.endswith("]"):
                    inner = value[1:-1].strip()
                    meta[key] = [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()]
                    continue
                value = value.strip('"')
        if value.lower() in ("true", "false"):
            meta[key] = value.lower() == "true"
        else:
            meta[key] = value
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body


def heading_id(text: str) -> str:
    t = strip_tags(text).strip().lower()
    t = unicodedata.normalize("NFC", t)
    kept = []
    for ch in t:
        category = unicodedata.category(ch)
        if ch in " -_" or category[0] in ("L", "N", "M"):
            kept.append(ch)
    t = "".join(kept)
    t = re.sub(r"\s+", "-", t).strip("-")
    return t or "section"


INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
INLINE_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
RAW_INLINE_TAG_RE = re.compile(r"</?(?:sup|sub|br|strong|em)\b[^>]*>", re.I)
IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(?=\S)(.+?)(?<=\S)(?<!\*)\*(?!\*)")


def inline(text: str) -> str:
    stash: list[str] = []

    def keep(value: str) -> str:
        stash.append(value)
        return f"\x00{len(stash) - 1}\x00"

    text = INLINE_CODE_RE.sub(lambda m: keep("<code>" + esc(m.group(1)) + "</code>"), text)
    text = INLINE_COMMENT_RE.sub(lambda m: keep(m.group(0)), text)
    text = RAW_INLINE_TAG_RE.sub(lambda m: keep(m.group(0).lower()), text)

    text = esc(text)

    def img_repl(m: re.Match) -> str:
        alt = m.group(1)
        url = m.group(2)
        title = f' title="{m.group(3)}"' if m.group(3) else ""
        return f'<img src="{url}" alt="{alt}"{title} loading="lazy">'

    text = IMG_RE.sub(img_repl, text)

    def link_repl(m: re.Match) -> str:
        label, url, title = m.group(1), m.group(2), m.group(3)
        title_attr = f' title="{title}"' if title else ""
        if url.startswith(("http://", "https://", "mailto:")):
            return f'<a href="{url}"{title_attr} target="_blank" rel="noopener noreferrer">{label}</a>'
        return f'<a href="{url}"{title_attr}>{label}</a>'

    text = LINK_RE.sub(link_repl, text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = ITALIC_RE.sub(r"<em>\1</em>", text)

    def restore(s: str) -> str:
        for _ in range(4):
            if "\x00" not in s:
                break
            s = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], s)
        return s

    return restore(text)


TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^(\*\*\*|---|___)\s*$")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def is_table_start(lines: list[str], i: int) -> bool:
    return (
        i + 1 < len(lines)
        and "|" in lines[i]
        and bool(TABLE_SEP_RE.match(lines[i + 1].strip()))
    )


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def _render_list_block(lines: list[str], start: int) -> tuple[str, int]:
    """Parse a flat or one-level-nested list block. Returns (html, next_index)."""
    n = len(lines)
    i = start
    first = LIST_RE.match(lines[i])
    base_indent = len(first.group(1))
    top_ordered = first.group(2)[0].isdigit()
    # items: list of {"text": str, "children": [(ordered, text)]}
    items: list[dict] = []
    while i < n:
        line = lines[i]
        if not line.strip():
            break
        m = LIST_RE.match(line)
        if m:
            indent = len(m.group(1))
            ordered = m.group(2)[0].isdigit()
            text = m.group(3).strip()
            if indent >= base_indent + 2 and items:
                items[-1]["children"].append((ordered, text))
            elif indent <= base_indent + 1 and ordered == top_ordered:
                items.append({"text": text, "children": []})
            elif indent <= base_indent and ordered != top_ordered:
                break
            else:
                # different indent / marker: treat as sibling continuation
                if items:
                    items[-1]["text"] += " " + text
                else:
                    items.append({"text": text, "children": []})
        elif line.startswith((" ", "\t")) and items:
            # continuation line for the previous item
            if items[-1]["children"]:
                o, t = items[-1]["children"][-1]
                items[-1]["children"][-1] = (o, t + " " + line.strip())
            else:
                items[-1]["text"] += " " + line.strip()
        else:
            break
        i += 1

    tag = "ol" if top_ordered else "ul"
    parts = [f"<{tag}>"]
    for item in items:
        parts.append("<li>" + inline(item["text"]))
        if item["children"]:
            child_ordered = item["children"][0][0]
            ctag = "ol" if child_ordered else "ul"
            parts.append(f"<{ctag}>")
            for _, ctext in item["children"]:
                parts.append("<li>" + inline(ctext) + "</li>")
            parts.append(f"</{ctag}>")
        parts.append("</li>")
    parts.append(f"</{tag}>")
    return "\n".join(parts), i


def markdown_to_html(
    md: str,
    lang: str = "ko",
    toc: list | None = None,
    used_ids: dict | None = None,
    collect_toc: bool = True,
) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    n = len(lines)
    i = 0
    out: list[str] = []
    if used_ids is None:
        used_ids = {}

    def make_id(raw: str) -> str:
        base = heading_id(raw)
        count = used_ids.get(base, 0) + 1
        used_ids[base] = count
        return base if count == 1 else f"{base}-{count}"

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            info = stripped[3:].strip().split(" ")[0]
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{attr(info)}"' if info else ""
            out.append(f"<pre><code{cls}>{esc(chr(10).join(buf))}</code></pre>")
            continue

        # Raw HTML comment block (used for COUPANG_SLOT / AMAZON_SLOT / ADSENSE markers)
        if stripped.startswith("<!--"):
            buf = [line]
            while "-->" not in buf[-1] and i + 1 < n:
                i += 1
                buf.append(lines[i])
            i += 1
            out.append("\n".join(buf).strip())
            continue

        # Heading
        m = HEADING_RE.match(stripped)
        if m:
            level = len(m.group(1))
            raw = m.group(2).strip()
            hid = make_id(raw)
            inner = inline(raw)
            out.append(f'<h{level} id="{hid}">{inner}</h{level}>')
            if collect_toc and toc is not None:
                toc.append({"level": level, "id": hid, "html": inner})
            i += 1
            continue

        # Horizontal rule
        if HR_RE.match(stripped):
            out.append("<hr>")
            i += 1
            continue

        # Table
        if is_table_start(lines, i):
            header = _split_row(lines[i])
            sep = _split_row(lines[i + 1])
            aligns = []
            for c in sep:
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("center")
                elif c.endswith(":"):
                    aligns.append("right")
                elif c.startswith(":"):
                    aligns.append("left")
                else:
                    aligns.append("")
            while len(aligns) < len(header):
                aligns.append("")
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                cells = _split_row(lines[i])
                if len(cells) < len(header):
                    cells += [""] * (len(header) - len(cells))
                rows.append(cells[: len(header)])
                i += 1

            def cell_html(tag: str, text: str, align: str) -> str:
                style = f' style="text-align:{align}"' if align else ""
                return f"<{tag}{style}>{inline(text)}</{tag}>"

            table_parts = ['<div class="table-wrap"><table><thead><tr>']
            for idx, cell in enumerate(header):
                table_parts.append(cell_html("th", cell, aligns[idx] if idx < len(aligns) else ""))
            table_parts.append("</tr></thead><tbody>")
            for row in rows:
                table_parts.append("<tr>")
                for idx, cell in enumerate(row):
                    table_parts.append(cell_html("td", cell, aligns[idx] if idx < len(aligns) else ""))
                table_parts.append("</tr>")
            table_parts.append("</tbody></table></div>")
            out.append("".join(table_parts))
            continue

        # Blockquote / callout
        if stripped.startswith(">"):
            bq: list[str] = []
            while i < n and lines[i].lstrip().startswith(">"):
                bq.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            cm = re.match(r"^\[!(\w+)\]\s*(.*)$", bq[0].strip()) if bq else None
            if cm:
                kind = cm.group(1).lower()
                rest = bq[1:] if not cm.group(2).strip() else [cm.group(2)] + bq[1:]
                inner = markdown_to_html("\n".join(rest), lang=lang, collect_toc=False)
                cls = kind if kind in ("summary", "note", "warning") else "note"
                label = CALLOUT_LABELS.get(lang, CALLOUT_LABELS["en"]).get(kind, kind.title())
                out.append(
                    f'<div class="callout callout--{cls}"><p class="callout-title">{esc(label)}</p>{inner}</div>'
                )
            else:
                inner = markdown_to_html("\n".join(bq), lang=lang, collect_toc=False)
                out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # List
        if LIST_RE.match(line):
            list_html, i = _render_list_block(lines, i)
            out.append(list_html)
            continue

        # Paragraph
        para = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            if not nxt.strip():
                break
            if (
                HEADING_RE.match(nxt.strip())
                or HR_RE.match(nxt.strip())
                or nxt.lstrip().startswith(">")
                or nxt.strip().startswith("```")
                or nxt.strip().startswith("<!--")
                or LIST_RE.match(nxt)
                or is_table_start(lines, i)
            ):
                break
            para.append(nxt.strip())
            i += 1
        out.append("<p>" + inline(" ".join(para)) + "</p>")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# Content model
# ---------------------------------------------------------------------------


@dataclass
class Post:
    lang: str
    slug: str
    title: str
    description: str
    date: str
    updated: str
    category: str
    tags: list = field(default_factory=list)
    affiliate: bool = False
    translation_key: str = ""
    type: str = "post"
    featured: bool = False
    draft: bool = False
    body_md: str = ""
    source: str = ""
    html: str = ""
    toc: list = field(default_factory=list)
    reading_minutes: int = 1
    cover_label: str = "WN"
    cover_sub: str = ""
    word_count: int = 0


def reading_minutes(plain: str, lang: str) -> int:
    if lang in ("ko", "th", "ja", "zh"):
        # Character-based scripts (no space-delimited words): count CJK/Thai characters.
        chars = len(re.sub(r"\s", "", plain))
        per_min = {"ko": 500, "th": 700, "ja": 500, "zh": 450}.get(lang, 500)
        return max(1, round(chars / per_min))
    words = len(plain.split())
    return max(1, round(words / 220))


def load_posts() -> list[Post]:
    posts: list[Post] = []
    for lang in LANGS:
        folder = CONTENT_DIR / lang
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            meta, body = parse_front_matter(raw)
            if meta.get("draft") is True:
                continue
            slug = str(meta.get("slug") or path.stem)
            post = Post(
                lang=lang,
                slug=slug,
                title=str(meta.get("title", slug)),
                description=str(meta.get("description", "")),
                date=str(meta.get("date", "2026-01-01")),
                updated=str(meta.get("updated", meta.get("date", "2026-01-01"))),
                category=str(meta.get("category", "") or ""),
                tags=list(meta.get("tags", []) or []),
                affiliate=bool(meta.get("affiliate", False)),
                translation_key=str(meta.get("translationKey") or slug),
                type=str(meta.get("type", "post")),
                featured=bool(meta.get("featured", False)),
                draft=bool(meta.get("draft", False)),
                body_md=body,
                source=str(path.relative_to(ROOT)),
                cover_label=str(meta.get("cover_label") or "WN"),
                cover_sub=str(meta.get("cover_sub") or ""),
            )
            toc: list = []
            post.html = markdown_to_html(body, lang=lang, toc=toc, collect_toc=True)
            post.toc = toc
            plain = strip_tags(post.html)
            post.word_count = len(plain.split())
            post.reading_minutes = reading_minutes(plain, lang)
            posts.append(post)
    posts.sort(key=lambda p: (p.date, p.slug), reverse=True)
    return posts


POSTS = load_posts()
PAIRS: dict[str, dict[str, Post]] = {}
for _p in POSTS:
    PAIRS.setdefault(_p.translation_key, {})[_p.lang] = _p


def posts_for(lang: str, kind: str = "post") -> list[Post]:
    return [p for p in POSTS if p.lang == lang and p.type == kind]


def category_name(lang: str, slug: str) -> str:
    cat = CATEGORY_BY_SLUG.get(slug)
    if not cat:
        return slug
    return cat.get(lang, {}).get("name") or cat.get(DEFAULT_LANG, {}).get("name", slug)


def category_description(lang: str, slug: str) -> str:
    cat = CATEGORY_BY_SLUG.get(slug)
    if not cat:
        return ""
    return cat.get(lang, {}).get("description") or cat.get(DEFAULT_LANG, {}).get("description", "")


def category_index(slug: str) -> int:
    for idx, cat in enumerate(CATEGORIES):
        if cat["slug"] == slug:
            return idx
    return 0


def cover_variant(slug: str) -> str:
    return COVER_VARIANTS[category_index(slug) % len(COVER_VARIANTS)]


# ---------------------------------------------------------------------------
# SEO pieces
# ---------------------------------------------------------------------------


def verification_meta() -> str:
    rows = []
    mapping = [
        ("google_site_verification", "google-site-verification"),
        ("naver_site_verification", "naver-site-verification"),
        ("bing_site_verification", "msvalidate.01"),
        ("yandex_verification", "yandex-verification"),
    ]
    for cfg_key, meta_name in mapping:
        value = str(CFG.get(cfg_key, "")).strip()
        if value:
            rows.append(f'  <meta name="{meta_name}" content="{attr(value)}">')
    return "\n".join(rows)


ADSENSE_UNSUPPORTED = {"ky"}


def adsense_head(lang: str = "") -> str:
    if lang in ADSENSE_UNSUPPORTED:
        return ""
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    if not client:
        return "  <!-- ADSENSE_HEAD: site.config.json 의 adsense.client 에 \"ca-pub-...\" 값을 넣으면 AdSense 스크립트와 계정 확인 메타가 자동으로 추가됩니다. -->"
    return (
        f'  <meta name="google-adsense-account" content="{attr(client)}">\n'
        f'  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={attr(client)}" crossorigin="anonymous"></script>'
    )


def adsense_slot(lang: str, slot_name: str) -> str:
    if lang in ADSENSE_UNSUPPORTED:
        return ""
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    slots = CFG.get("adsense", {}).get("slots", {})
    slot_id = str(slots.get(slot_name, "")).strip()
    if client and slot_id:
        return (
            f'<div class="ad-slot" aria-label="{attr(ui_for(lang)["ad_label"])}">\n'
            f'<ins class="adsbygoogle" style="display:block" data-ad-client="{attr(client)}" '
            f'data-ad-slot="{attr(slot_id)}" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
            f'<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>\n'
            f"</div>"
        )
    if lang == "ko":
        note = (
            "Google AdSense 광고 슬롯 자리입니다. site.config.json 의 adsense.client(\"ca-pub-...\")와 "
            f"adsense.slots.{slot_name} 에 광고 단위 ID를 입력하면 이 주석이 실제 광고 코드로 바뀝니다."
        )
    else:
        note = (
            "Google AdSense slot placeholder. Fill in adsense.client (\"ca-pub-...\") and "
            f"adsense.slots.{slot_name} in site.config.json to replace this comment with live ad code."
        )
    return (
        f"<!-- ADSENSE_SLOT: {slot_name} | {note}\n"
        '     <ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-XXXXXXXXXXXXXXXX" '
        'data-ad-slot="0000000000" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
        "     <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>\n"
        "-->"
    )


def hreflang_tags(paths: dict[str, str]) -> str:
    lines = []
    for lang in LANGS:
        if lang in paths:
            lines.append(
                f'  <link rel="alternate" hreflang="{lang}" href="{attr(abs_url(paths[lang]))}">'
            )
    if DEFAULT_LANG in paths:
        lines.append(
            f'  <link rel="alternate" hreflang="x-default" href="{attr(abs_url(paths[DEFAULT_LANG]))}">'
        )
    return "\n".join(lines)


def jsonld_script(blocks: list[dict]) -> str:
    scripts = []
    for block in blocks:
        payload = json.dumps(block, ensure_ascii=False, indent=2).replace("</", "<\\/")
        scripts.append(f'  <script type="application/ld+json">\n{payload}\n  </script>')
    return "\n".join(scripts)


def organization_block() -> dict:
    logo_path = "/assets/img/og/default-ko.png"
    return {
        "@type": "Organization",
        "@id": abs_url("/#organization"),
        "name": "Craft & Coin",
        "alternateName": "크래프트 앤 코인",
        "url": abs_url("/"),
        "logo": {"@type": "ImageObject", "url": abs_url(logo_path)},
    }


def website_block(lang: str) -> dict:
    ui = ui_for(lang)
    return {
        "@type": "WebSite",
        "@id": abs_url("/#website"),
        "name": "Craft & Coin",
        "alternateName": "크래프트 앤 코인",
        "url": abs_url(home_path(lang)),
        "description": ui["home_desc"],
        "inLanguage": lang,
        "publisher": {"@id": abs_url("/#organization")},
    }


def breadcrumb_block(lang: str, items: list[tuple[str, str]]) -> dict:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": name,
                "item": abs_url(path),
            }
            for idx, (name, path) in enumerate(items)
        ],
    }


OG_FALLBACK_LANGS = ["ko", "en"]


def og_image_for(lang: str, slug: str | None = None) -> str | None:
    """Pick an OG card: slug-language → default-language → en fallback."""
    order: list[str] = [lang]
    for fb in OG_FALLBACK_LANGS + ([DEFAULT_LANG] if DEFAULT_LANG not in OG_FALLBACK_LANGS else []):
        if fb not in order:
            order.append(fb)
    candidates = []
    if slug:
        candidates.extend(f"assets/img/og/{slug}-{code}.png" for code in order)
    candidates.extend(f"assets/img/og/default-{code}.png" for code in order)
    for rel in candidates:
        if (STATIC_DIR / rel).is_file():
            return href("/" + rel)
    return None


# ---------------------------------------------------------------------------
# Shared page chrome
# ---------------------------------------------------------------------------


def nav_links(lang: str, active: str) -> str:
    ui = ui_for(lang)
    links = [
        (
            f'<a class="nav-link{" is-active" if active == "home" else ""}" href="{attr(href(home_path(lang)))}">{esc(ui["home"])}</a>'
        )
    ]
    for cat in CATEGORIES:
        slug = cat["slug"]
        is_active = active == f"cat:{slug}"
        links.append(
            f'<a class="nav-link{" is-active" if is_active else ""}" href="{attr(href(category_path(lang, slug)))}">'
            f'{esc(cat.get(lang, {}).get("name", slug))}</a>'
        )
    links.append(
        f'<a class="nav-link{" is-active" if active == "about" else ""}" href="{attr(href(f"/{lang}/about/"))}">{esc(ui["about"])}</a>'
    )
    return "\n".join("        " + link for link in links)


def footer_cat_links(lang: str) -> str:
    rows = []
    for cat in CATEGORIES:
        slug = cat["slug"]
        rows.append(
            f'          <li><a href="{attr(href(category_path(lang, slug)))}">{esc(cat.get(lang, {}).get("name", slug))}</a></li>'
        )
    return "\n".join(rows)


def footer_site_links(lang: str) -> str:
    ui = ui_for(lang)
    alt_lang = next((l for l in LANGS if l != lang), lang)
    rows = [
        f'          <li><a href="{attr(href(f"/{lang}/about/"))}">{esc(ui["about"])}</a></li>',
        f'          <li><a href="{attr(href(rss_path(lang)))}">RSS ({esc(lang.upper())})</a></li>',
        f'          <li><a href="{attr(href("/sitemap.xml"))}">Sitemap</a></li>',
        f'          <li><a href="{attr(href("/robots.txt"))}">robots.txt</a></li>',
    ]
    return "\n".join(rows)


def lang_switcher_html(lang: str, alternates: dict[str, str] | None) -> str:
    """Language dropdown with one link per configured language.

    Scalable to any number of languages: the <details> menu scrolls vertically
    in CSS, so adding languages to site.config.json needs no template change.
    """
    alternates = alternates or {}
    rows = []
    for code in LANGS:
        ui_code = ui_for(code)
        target = alternates.get(code) or home_path(code)
        is_current = code == lang
        current_attr = ' aria-current="true"' if is_current else ""
        cls = "lang-option is-current" if is_current else "lang-option"
        rows.append(
            f'          <li><a class="{cls}" href="{attr(href(target))}" hreflang="{attr(code)}" lang="{attr(code)}" '
            f'data-lang="{attr(code)}"{current_attr}><span class="lang-option-name">{esc(ui_code.get("lang_native", code))}</span>'
            f'<span class="lang-option-code">{esc(code.upper())}</span></a></li>'
        )
    return "\n".join(rows)


def og_locale_alternates(lang: str) -> str:
    rows = []
    for code in LANGS:
        if code == lang:
            continue
        rows.append(f'  <meta property="og:locale:alternate" content="{attr(ui_for(code)["og_locale"])}">')
    return "\n".join(rows)


def lang_redirect_script() -> str:
    """Tiny inline script for the root home only: sends visitors to the page
    matching their saved choice or browser language; falls back to English.

    The supported-language list and paths come from site.config.json at build
    time, so new languages are picked up automatically.
    """
    en_lang = "en" if "en" in LANGS else (LANGS[1] if len(LANGS) > 1 else DEFAULT_LANG)
    config = {
        "langs": list(LANGS),
        "default": DEFAULT_LANG,
        "home": {code: href(home_path(code)) for code in LANGS},
        "fallback": href(home_path(en_lang)),
        "storeKey": "craftcoin_lang",
    }
    payload = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    js = (
        "(function(){try{"
        f"var C={payload};"
        "var ua=navigator.userAgent||'';"
        "if(/bot|crawl|spider|slurp|yeti|daumoa|bingbot|yandex|duckduck|baiduspider|facebookexternalhit|lighthouse/i.test(ua))return;"
        "var pick=null,saved=null;"
        "try{saved=localStorage.getItem(C.storeKey);}catch(e){}"
        "if(saved&&C.langs.indexOf(saved)!==-1){pick=saved;}"
        "else{"
        "var prefs=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||''];"
        "for(var i=0;i<prefs.length;i++){var c=String(prefs[i]||'').toLowerCase().slice(0,2);"
        "if(C.langs.indexOf(c)!==-1){pick=c;break;}}"
        "if(!pick)pick=" + json.dumps(en_lang) + ";"
        "}"
        "if(pick&&pick!==C.default){location.replace(C.home[pick]||C.fallback);}"
        "}catch(e){}})();"
    )
    return '  <script data-craftcoin-lang-redirect>' + js + "</script>"


def render_page(
    *,
    lang: str,
    path: str,
    title: str,
    description: str,
    content: str,
    jsonld: list[dict],
    og_type: str = "website",
    og_title: str | None = None,
    og_image: str | None = None,
    hreflang_map: dict[str, str] | None = None,
    alternates: dict[str, str] | None = None,
    active: str = "",
    robots: str = "index,follow,max-snippet:-1,max-image-preview:large",
    body_class: str = "",
    lang_redirect: bool = False,
) -> str:
    ui = ui_for(lang)
    if hreflang_map is None:
        hreflang_map = alternates if alternates else {lang: path}
    if alternates is None:
        alternates = dict(hreflang_map)
    image = og_image if og_image is not None else og_image_for(lang)
    og_image_tags = ""
    twitter_image_tag = ""
    if image:
        og_image_tags = (
            f'  <meta property="og:image" content="{attr(abs_url(image))}">\n'
            f'  <meta property="og:image:width" content="1200">\n'
            f'  <meta property="og:image:height" content="630">\n'
            f'  <meta property="og:image:alt" content="{attr(og_title or title)}">'
        )
        twitter_image_tag = f'  <meta name="twitter:image" content="{attr(abs_url(image))}">'
    canonical = abs_url(path)
    footer_alt_lang = "ko" if lang == "en" and "ko" in LANGS else ("en" if "en" in LANGS and lang != "en" else DEFAULT_LANG)
    rss_alt_lang = "en" if lang != "en" and "en" in LANGS else DEFAULT_LANG
    mapping = {
        "html_lang": ui["html_lang"],
        "html_dir": ' dir="rtl"' if ui.get("dir") == "rtl" or lang in RTL_LANGS else "",
        "title": esc(title),
        "description": attr(description),
        "canonical": canonical,
        "hreflang_links": hreflang_tags(hreflang_map),
        "robots": robots,
        "site_name": "Craft & Coin",
        "og_locale": ui["og_locale"],
        "og_locale_alternates": og_locale_alternates(lang),
        "og_type": og_type,
        "og_title": og_title or title,
        "og_image_tags": og_image_tags,
        "twitter_image_tag": twitter_image_tag,
        "rss_url": abs_url(rss_path(lang)),
        "rss_alt_url": abs_url(rss_path(rss_alt_lang)),
        "rss_alt_label": ui_for(rss_alt_lang).get("lang_native", rss_alt_lang.upper()),
        "lang_redirect_script": lang_redirect_script() if lang_redirect else "",
        "prefix": PREFIX,
        "asset_ver": ASSET_VER,
        "adsense_head": adsense_head(lang),
        "verification_meta": verification_meta(),
        "jsonld": jsonld_script(jsonld),
        "body_class": body_class,
        "ui": ui,
        "home_href": href(home_path(lang)),
        "brand_sub": ui["brand_sub"],
        "nav_links": nav_links(lang, active),
        "lang_switch_aria": ui["lang_switch_aria"],
        "lang_switch_label": ui["lang_switch_label"],
        "lang_switch_options": lang_switcher_html(lang, alternates),
        "content": content,
        "footer_desc": ui["footer_desc"],
        "footer_cat_links": footer_cat_links(lang),
        "footer_site_links": footer_site_links(lang),
        "footer_disclaimer": ui["footer_disclaimer"],
        "year": str(datetime.now(KST).year),
        "sitemap_url": abs_url("/sitemap.xml"),
        "alt_home_href": href(home_path(footer_alt_lang)),
        "alt_lang": footer_alt_lang,
        "alt_home_label": "한국어" if footer_alt_lang == "ko" else "English",
        "footer_admin_label": "관리자" if lang == DEFAULT_LANG else "Admin",
        "verification_meta_placeholder": "",
    }
    return fill("base.html", mapping)


# ---------------------------------------------------------------------------
# Cards / partials
# ---------------------------------------------------------------------------


def post_card_html(post: Post, lang: str) -> str:
    ui = ui_for(lang)
    if not post.category:
        cat_label = "Craft & Coin"
    else:
        cat_label = category_name(lang, post.category)
    cover = f'<div class="card-cover {cover_variant(post.category)}">'
    cover += f'<div class="cover-top"><span>{esc(cat_label)}</span></div>'
    cover += f'<div class="cover-label">{esc(post.cover_label)}</div>'
    if post.cover_sub:
        cover += f'<div class="cover-sub">{esc(post.cover_sub)}</div>'
    cover += "</div>"
    badge = f'<span class="badge">{esc(cat_label)}</span>' if post.category else ""
    return (
        f'      <a class="post-card" href="{attr(href(post_path(post)))}">\n'
        f"        {cover}\n"
        f'        <div class="post-card-body">\n'
        f"          {badge}\n"
        f'          <h3 class="post-card-title">{esc(post.title)}</h3>\n'
        f'          <p class="post-card-desc">{esc(post.description)}</p>\n'
        f'          <div class="card-meta"><time datetime="{attr(post.date)}">{esc(format_date_iso(post.date, lang))}</time>'
        f'<span aria-hidden="true">·</span><span>{esc(ui["reading_time"].format(n=post.reading_minutes))}</span></div>\n'
        f"        </div>\n"
        f"      </a>"
    )


def featured_card_html(post: Post, lang: str) -> str:
    ui = ui_for(lang)
    cat_label = category_name(lang, post.category) if post.category else "Craft & Coin"
    cover = f'<div class="card-cover {cover_variant(post.category)}">'
    cover += f'<div class="cover-top"><span>{esc(cat_label)}</span><span>Featured</span></div>'
    cover += f'<div class="cover-label">{esc(post.cover_label)}</div>'
    if post.cover_sub:
        cover += f'<div class="cover-sub">{esc(post.cover_sub)}</div>'
    cover += "</div>"
    badge = f'<span class="badge">{esc(cat_label)}</span>' if post.category else ""
    return (
        f'<a class="featured-card" href="{attr(href(post_path(post)))}">\n'
        f"  {cover}\n"
        f'  <div class="featured-body">\n'
        f"    {badge}\n"
        f'    <h3 class="featured-title">{esc(post.title)}</h3>\n'
        f'    <p class="featured-desc">{esc(post.description)}</p>\n'
        f'    <div class="featured-meta"><time datetime="{attr(post.date)}">{esc(format_date_iso(post.date, lang))}</time>'
        f'<span aria-hidden="true">·</span><span>{esc(ui["reading_time"].format(n=post.reading_minutes))}</span></div>\n'
        f"  </div>\n"
        f"</a>"
    )


def category_cards_html(lang: str) -> str:
    ui = ui_for(lang)
    cards = []
    for idx, cat in enumerate(CATEGORIES):
        slug = cat["slug"]
        count = len([p for p in POSTS if p.lang == lang and p.type == "post" and p.category == slug])
        cards.append(
            f'      <a class="category-card" href="{attr(href(category_path(lang, slug)))}">\n'
            f'        <span class="category-index">{idx + 1:02d}</span>\n'
            f"        <h3>{esc(cat.get(lang, {}).get('name', slug))}</h3>\n"
            f"        <p>{esc(cat.get(lang, {}).get('description', ''))}</p>\n"
            f'        <span class="category-count">{esc(ui["article_count"].format(n=count))}</span>\n'
            f"      </a>"
        )
    return "\n".join(cards)


# ---------------------------------------------------------------------------
# Page renderers
# ---------------------------------------------------------------------------


def build_home(lang: str) -> str:
    ui = ui_for(lang)
    posts = posts_for(lang, "post")
    featured = next((p for p in posts if p.featured), posts[0] if posts else None)
    rest = [p for p in posts if p is not featured]

    if featured:
        featured_section = (
            '<section class="section">\n'
            '  <div class="container">\n'
            f'    <div class="section-head"><h2>{esc(ui["featured"])}</h2><p>{esc(ui["featured_sub"])}</p></div>\n'
            f"    {featured_card_html(featured, lang)}\n"
            "  </div>\n"
            "</section>"
        )
        hero_cta_href = href(post_path(featured))
    else:
        featured_section = ""
        hero_cta_href = href(f"/{lang}/about/")

    if rest:
        cards = "\n".join(post_card_html(p, lang) for p in rest)
        latest_section = (
            '<section class="section section--tint">\n'
            '  <div class="container">\n'
            f'    <div class="section-head"><h2>{esc(ui["latest"])}</h2><p>{esc(ui["latest_sub"])}</p></div>\n'
            f'    <div class="post-grid">\n{cards}\n    </div>\n'
            "  </div>\n"
            "</section>"
        )
    else:
        latest_section = ""

    points = "\n".join(f"      <li>{esc(pt)}</li>" for pt in ui["hero_points"])
    content = fill(
        "home.html",
        {
            "ui": ui,
            "hero_eyebrow": ui["hero_eyebrow"],
            "hero_title": ui["hero_title"],
            "hero_desc": ui["hero_desc"],
            "hero_cta": ui["hero_cta"],
            "hero_cta_href": hero_cta_href,
            "hero_cta2": ui["hero_cta2"],
            "about_href": href(f"/{lang}/about/"),
            "hero_points": points,
            "featured_section": featured_section,
            "adsense_home": adsense_slot(lang, "home_inline"),
            "latest_section": latest_section,
            "category_cards": category_cards_html(lang),
        },
    )

    hreflang_map = {l: home_path(l) for l in LANGS}
    latest_mod = max([p.updated for p in posts], default="2026-12-30")
    website = website_block(lang)
    website["@context"] = "https://schema.org"
    organization = organization_block()
    organization["@context"] = "https://schema.org"
    item_list = {
        "@type": "ItemList",
        "@context": "https://schema.org",
        "name": ui["featured"] + " / " + ui["latest"],
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": abs_url(post_path(p)),
                "name": p.title,
            }
            for idx, p in enumerate(posts[:20])
        ],
    }
    return render_page(
        lang=lang,
        path=home_path(lang),
        title=ui["home_title"],
        description=ui["home_desc"],
        content=content,
        jsonld=[website, organization, item_list],
        og_type="website",
        og_title=ui["home_og_title"],
        hreflang_map=hreflang_map,
        alternates=hreflang_map,
        active="home",
        body_class="page-home",
        lang_redirect=(lang == DEFAULT_LANG),
    )


def breadcrumb_html(items: list[tuple[str, str | None]]) -> str:
    parts = []
    for idx, (name, path) in enumerate(items):
        if path is None:
            parts.append(f'<span aria-current="page">{esc(name)}</span>')
        else:
            parts.append(f'<a href="{attr(href(path))}">{esc(name)}</a>')
        if idx < len(items) - 1:
            parts.append('<span class="sep" aria-hidden="true">/</span>')
    return "\n        ".join(parts)


def toc_html(toc: list[dict], lang: str) -> str:
    ui = ui_for(lang)
    h2_count = sum(1 for t in toc if t["level"] == 2)
    entries = [t for t in toc if t["level"] == 2 or (t["level"] == 3 and h2_count < 3)]
    if not entries:
        return ""
    rows = []
    for item in entries:
        cls = "toc-link toc-link--sub" if item["level"] == 3 else "toc-link"
        rows.append(f'        <li><a class="{cls}" href="#{attr(item["id"])}">{item["html"]}</a></li>')
    return (
        '<aside class="post-aside">\n'
        f'  <nav class="toc" aria-label="{attr(ui["toc"])}">\n'
        f'    <p class="toc-title">{esc(ui["toc"])}</p>\n'
        '    <ul class="toc-list">\n'
        + "\n".join(rows)
        + "\n    </ul>\n  </nav>\n</aside>"
    )


def affiliate_disclosure_html(post: Post, lang: str) -> str:
    if not post.affiliate:
        return ""
    ui = ui_for(lang)
    text = ui["affiliate_text"]
    extra = ui.get("affiliate_extra", "")
    extra_html = f' <span class="affiliate-extra">{esc(extra)}</span>' if extra else ""
    return (
        '<div class="affiliate-disclosure">\n'
        '  <div class="container">\n'
        f"    <p><strong>{esc(ui['affiliate_label'])}</strong> <span>{esc(text)}</span>{extra_html}</p>\n"
        "  </div>\n"
        "</div>"
    )


def build_post(post: Post) -> str:
    lang = post.lang
    ui = ui_for(lang)
    path = post_path(post)
    alternates = {
        l: post_path(alt_post)
        for l, alt_post in PAIRS.get(post.translation_key, {}).items()
        if alt_post.type == post.type
    }
    hreflang_map = dict(alternates)

    cat_name = category_name(lang, post.category) if post.category else ui["home"]
    cat_href = href(category_path(lang, post.category)) if post.category else href(home_path(lang))
    crumbs = [(ui["home"], home_path(lang))]
    if post.category:
        crumbs.append((cat_name, category_path(lang, post.category)))
    crumbs.append((post.title, None))

    updated_html = ""
    if post.updated and post.updated != post.date:
        updated_html = (
            f'<span class="meta-dot" aria-hidden="true">·</span>'
            f'<span>{esc(ui["updated"])} <time datetime="{attr(post.updated)}">{esc(format_date_iso(post.updated, lang))}</time></span>'
        )

    tags_html = ""
    if post.tags:
        tags = "".join(f'<span class="tag">#{esc(t)}</span>' for t in post.tags)
        tags_html = f'<div class="tags"><span class="tags-label">{esc(ui["tags"])}</span>{tags}</div>'

    content = fill(
        "post.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "category_href": cat_href,
            "category_name": cat_name,
            "reading_time": ui["reading_time"].format(n=post.reading_minutes),
            "title": esc(post.title),
            "description": esc(post.description),
            "byline": esc(ui["byline"]),
            "date_iso": attr(post.date),
            "date_display": esc(format_date_iso(post.date, lang)),
            "updated_html": updated_html,
            "affiliate_disclosure": affiliate_disclosure_html(post, lang),
            "toc_html": toc_html(post.toc, lang),
            "adsense_top": adsense_slot(lang, "in_article_top"),
            "content_html": post.html,
            "adsense_bottom": adsense_slot(lang, "in_article_bottom"),
            "tags_html": tags_html,
            "home_href": href(home_path(lang)),
            "back_arrow": ui.get("back_arrow", "←"),
        },
    )

    og_image = og_image_for(lang, post.slug)
    article = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post.title,
        "description": post.description,
        "inLanguage": lang,
        "datePublished": f"{post.date}T09:00:00+09:00",
        "dateModified": f"{post.updated}T09:00:00+09:00",
        "author": {"@type": "Organization", "name": "Craft & Coin", "url": abs_url("/")},
        "publisher": organization_block(),
        "mainEntityOfPage": {"@type": "WebPage", "@id": abs_url(path)},
        "isPartOf": {"@type": "WebSite", "name": "Craft & Coin", "url": abs_url(home_path(lang))},
        "articleSection": cat_name if post.category else "Craft & Coin",
        "keywords": ", ".join(post.tags) if post.tags else "",
        "wordCount": post.word_count,
        "url": abs_url(path),
    }
    if og_image:
        article["image"] = [abs_url(og_image)]
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(name, p or path) for name, p in crumbs]),
    }
    return render_page(
        lang=lang,
        path=path,
        title=f"{post.title} | Craft & Coin",
        description=post.description,
        content=content,
        jsonld=[article, breadcrumbs],
        og_type="article",
        og_title=post.title,
        og_image=og_image,
        hreflang_map=hreflang_map,
        alternates=alternates,
        active=f"cat:{post.category}" if post.category else "",
        robots="index,follow,max-snippet:-1,max-image-preview:large",
        body_class="page-post",
    )


def build_page(post: Post) -> str:
    """Static page such as About / Privacy (type: page)."""
    lang = post.lang
    ui = ui_for(lang)
    path = post_path(post)
    alternates = {
        l: post_path(alt_post)
        for l, alt_post in PAIRS.get(post.translation_key, {}).items()
        if alt_post.type == post.type
    }
    hreflang_map = dict(alternates)

    crumbs = [(ui["home"], home_path(lang)), (post.title, None)]
    content = fill(
        "page.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "title": esc(post.title),
            "description": esc(post.description),
            "updated_iso": attr(post.updated),
            "updated_display": esc(format_date_iso(post.updated, lang)),
            "content_html": post.html,
        },
    )
    page_ld = {
        "@context": "https://schema.org",
        "@type": "AboutPage" if post.slug == "about" else "WebPage",
        "name": post.title,
        "description": post.description,
        "url": abs_url(path),
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": "Craft & Coin", "url": abs_url(home_path(lang))},
        "dateModified": f"{post.updated}T09:00:00+09:00",
    }
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(name, p or path) for name, p in crumbs]),
    }
    return render_page(
        lang=lang,
        path=path,
        title=f"{post.title} | Craft & Coin",
        description=post.description,
        content=content,
        jsonld=[page_ld, breadcrumbs],
        og_type="website",
        og_title=post.title,
        hreflang_map=hreflang_map,
        alternates=alternates,
        active="about" if post.slug == "about" else "",
        body_class="page-page",
    )


def build_category(lang: str, cat: dict) -> tuple[str, bool]:
    ui = ui_for(lang)
    slug = cat["slug"]
    path = category_path(lang, slug)
    name = cat.get(lang, {}).get("name", slug)
    description = cat.get(lang, {}).get("description", "")
    posts = [p for p in posts_for(lang, "post") if p.category == slug]
    hreflang_map = {l: category_path(l, slug) for l in LANGS}

    if posts:
        cards = "\n".join(post_card_html(p, lang) for p in posts)
        list_html = f'<div class="post-grid">\n{cards}\n</div>'
    else:
        list_html = f'<div class="empty-state">{esc(ui["empty_category"])}</div>'

    crumbs = [(ui["home"], home_path(lang)), (name, None)]
    content = fill(
        "category.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "eyebrow": f'{ui["category_eyebrow"]} · {len(posts)}',
            "category_name": esc(name),
            "category_description": esc(description),
            "list_html": list_html,
        },
    )
    collection = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": name,
        "description": description,
        "url": abs_url(path),
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": "Craft & Coin", "url": abs_url(home_path(lang))},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "url": abs_url(post_path(p)),
                    "name": p.title,
                }
                for idx, p in enumerate(posts)
            ],
        },
    }
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(n, p or path) for n, p in crumbs]),
    }
    robots = (
        "index,follow,max-snippet:-1,max-image-preview:large"
        if posts
        else "noindex,follow"
    )
    html_out = render_page(
        lang=lang,
        path=path,
        title=f"{name} | Craft & Coin",
        description=description or name,
        content=content,
        jsonld=[collection, breadcrumbs],
        og_type="website",
        og_title=f"{name} — Craft & Coin",
        hreflang_map=hreflang_map,
        alternates=hreflang_map,
        active=f"cat:{slug}",
        robots=robots,
        body_class="page-category",
    )
    return html_out, bool(posts)


def build_admin() -> str:
    """Build /admin/ — a noindex entrance to the operator page.

    This site and its repository are public, so nothing on /admin/ can be
    private. The operator page itself is a Google Apps Script web app that
    Google serves only to the owner's account; its URL is `admin_app_url` in
    site.config.json. Never put operator content back into this page.
    """
    app_url = str(CFG.get("admin_app_url", "")).strip()
    if app_url:
        chooser = "https://accounts.google.com/AccountChooser?continue=" + quote(app_url, safe="")
        gate = (
            '      <p class="admin-lead">운영자 본인의 구글 계정으로 로그인해야 열립니다.</p>\n'
            '      <div class="admin-actions">\n'
            f'        <a class="admin-btn admin-btn--primary" href="{attr(app_url)}" rel="noopener noreferrer">구글 로그인으로 열기</a>\n'
            f'        <a class="admin-btn" href="{attr(chooser)}" rel="noopener noreferrer">다른 구글 계정 선택</a>\n'
            "      </div>"
        )
    else:
        gate = '      <p class="admin-lead">관리자 페이지를 준비하고 있습니다.</p>'

    mapping = {
        "prefix": PREFIX,
        "asset_ver": ASSET_VER,
        "canonical": attr(abs_url("/admin/")),
        "home_href": attr(href(home_path(DEFAULT_LANG))),
        "gate": gate,
    }
    return fill("admin.html", mapping)


def build_404() -> str:
    lang = DEFAULT_LANG
    ui = ui_for(lang)
    alt_lang = "en" if (lang != "en" and "en" in LANGS) else DEFAULT_LANG
    content = fill(
        "notfound.html",
        {
            "ui": ui,
            "title": esc(ui["not_found_title"]),
            "desc": esc(ui["not_found_desc"]),
            "cta": esc(ui["not_found_cta"]),
            "home_href": href(home_path(lang)),
            "alt_home_href": href(home_path(alt_lang)),
            "alt_lang": alt_lang,
            "alt_cta": "English home" if alt_lang == "en" else ("한국어 홈" if alt_lang == "ko" else ui_for(alt_lang)["home"]),
        },
    )
    return render_page(
        lang=lang,
        path="/404.html",
        title=f"404 — {ui['not_found_title']} | Craft & Coin",
        description=ui["not_found_desc"],
        content=content,
        jsonld=[],
        og_type="website",
        hreflang_map={},
        alternates={},
        robots="noindex,follow",
        body_class="page-404",
    )


# ---------------------------------------------------------------------------
# Feeds, sitemap, robots, ads.txt, CNAME
# ---------------------------------------------------------------------------


def build_rss(lang: str) -> str:
    ui = ui_for(lang)
    posts = posts_for(lang, "post")
    channel_link = abs_url(home_path(lang))
    self_link = abs_url(rss_path(lang))
    items = []
    for post in posts[:30]:
        link = abs_url(post_path(post))
        cats = "".join(f"\n      <category>{xml_escape(t)}</category>" for t in post.tags)
        items.append(
            "    <item>\n"
            f"      <title>{xml_escape(post.title)}</title>\n"
            f"      <link>{xml_escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{xml_escape(link)}</guid>\n'
            f"      <pubDate>{format_datetime_rfc822(post.date)}</pubDate>\n"
            f"      <description>{xml_escape(post.description)}</description>{cats}\n"
            "    </item>"
        )
    lang_code = RSS_LANG_CODES.get(lang, lang)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>Craft &amp; Coin — {xml_escape(ui['brand_sub'])}</title>\n"
        f"    <link>{xml_escape(channel_link)}</link>\n"
        f"    <description>{xml_escape(ui['home_desc'])}</description>\n"
        f"    <language>{lang_code}</language>\n"
        f'    <atom:link href="{xml_escape(self_link)}" rel="self" type="application/rss+xml"/>\n'
        "    <lastBuildDate>"
        + format_datetime_rfc822(max([p.updated for p in posts], default="2026-12-30"))
        + "</lastBuildDate>\n"
        + "\n".join(items)
        + ("\n" if items else "")
        + "  </channel>\n</rss>\n"
    )


def build_sitemap(entries: list[dict]) -> str:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for entry in entries:
        parts.append("  <url>")
        parts.append(f"    <loc>{xml_escape(abs_url(entry['path']))}</loc>")
        parts.append(f"    <lastmod>{xml_escape(entry['lastmod'])}</lastmod>")
        if entry.get("changefreq"):
            parts.append(f"    <changefreq>{entry['changefreq']}</changefreq>")
        if entry.get("priority"):
            parts.append(f"    <priority>{entry['priority']}</priority>")
        for lang, alt_path in entry.get("alternates", {}).items():
            parts.append(
                f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{xml_escape(abs_url(alt_path))}"/>'
            )
        if DEFAULT_LANG in entry.get("alternates", {}):
            parts.append(
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{xml_escape(abs_url(entry["alternates"][DEFAULT_LANG]))}"/>'
            )
        parts.append("  </url>")
    parts.append("</urlset>\n")
    return "\n".join(parts)


def build_robots() -> str:
    sitemap_line = f"Sitemap: {abs_url('/sitemap.xml')}"
    standard_bots = [
        ("Google", "Googlebot"),
        ("Naver (Yeti)", "Yeti"),
        ("Daum / Kakao (Daumoa)", "Daumoa"),
        ("Bing", "Bingbot"),
        ("Yandex", "Yandex"),
        ("DuckDuckGo", "DuckDuckBot"),
        ("Apple", "Applebot"),
    ]
    # AI search / assistant crawlers are explicitly allowed so the site can be
    # quoted with correct attribution in ChatGPT Search, Perplexity, Claude, etc.
    ai_bots = [
        ("OpenAI — ChatGPT search & training", "GPTBot"),
        ("OpenAI — ChatGPT search", "OAI-SearchBot"),
        ("OpenAI — user-initiated browsing", "ChatGPT-User"),
        ("Anthropic — Claude", "ClaudeBot"),
        ("Anthropic — Claude search", "Claude-SearchBot"),
        ("Anthropic — user-initiated", "Claude-User"),
        ("Perplexity", "PerplexityBot"),
        ("Perplexity — user-initiated", "Perplexity-User"),
        ("Google — AI experiences", "Google-Extended"),
        ("Apple — AI", "Applebot-Extended"),
        ("Common Crawl", "CCBot"),
        ("Cohere", "cohere-ai"),
        ("Meta AI", "meta-externalagent"),
        ("Amazon", "Amazonbot"),
        ("DuckDuckGo — AI answers", "DuckAssistBot"),
    ]
    parts = [
        "# robots.txt — Craft & Coin",
        f"# {abs_url('/')}",
        f"# LLM-friendly index: {abs_url('/llms.txt')}",
        "",
    ]
    for label, agent in standard_bots:
        parts += [f"# {label}", f"User-agent: {agent}", "Allow: /", ""]
    parts += ["# AI search and assistant crawlers", ""]
    for label, agent in ai_bots:
        parts += [f"# {label}", f"User-agent: {agent}", "Allow: /", ""]
    parts += ["# Everything else", "User-agent: *", "Allow: /", "", sitemap_line, ""]
    return "\n".join(parts)


def build_llms_txt() -> str:
    """llms.txt — a compact Markdown map of the site for AI search crawlers."""
    lines = [
        "# Craft & Coin",
        "",
        "> Craft & Coin is an editorial magazine about real work and honest money: low-capital side "
        "hustles, blue-ocean trades and businesses that thrive because others avoid them, and the "
        "philosophy of work as meeting another person's need in society. Primary sources (KOSTAT, "
        "Ministry of Health and Welfare, official manufacturer price lists) are checked directly; no "
        "hype and no income guarantees. Advertising and editorial are kept separate.",
        "",
        "Key facts:",
        f"- Site: {abs_url('/')}",
        "- Languages: " + ", ".join(code + " (" + ui_for(code).get("lang_native", code) + ")" for code in LANGS),
        "- Default language: " + DEFAULT_LANG + f" ({abs_url(home_path(DEFAULT_LANG))}); x-default points to the Korean root home.",
        "- Content is general information and editorial perspective, not investment, legal or tax advice; earnings vary by region, season and person.",
        f"- Sitemap: {abs_url('/sitemap.xml')}",
        f"- Feeds: " + ", ".join(f"{code}: {abs_url(rss_path(code))}" for code in LANGS),
        "",
        "## Language home pages",
        "",
    ]
    for code in LANGS:
        ui = ui_for(code)
        lines.append(f"- [{ui.get('lang_native', code)} ({code}) — {ui['home_title']}]({abs_url(home_path(code))})")
    lines += ["", "## Articles"]
    for code in LANGS:
        posts = posts_for(code, "post")
        if not posts:
            continue
        lines += ["", f"### {ui_for(code).get('lang_native', code)} ({code})", ""]
        for post in posts:
            lines.append(
                f"- [{post.title}]({abs_url(post_path(post))}) — {post.description} "
                f"(published {post.date}, updated {post.updated})"
            )
    lines += ["", "## Pages"]
    for code in LANGS:
        pages = posts_for(code, "page")
        if not pages:
            continue
        lines += ["", f"### {ui_for(code).get('lang_native', code)} ({code})", ""]
        for page in pages:
            lines.append(f"- [{page.title}]({abs_url(post_path(page))}) — {page.description}")
    lines += [
        "",
        "## Categories",
        "",
    ]
    for code in LANGS:
        for cat in CATEGORIES:
            name = cat.get(code, {}).get("name", cat["slug"])
            lines.append(f"- [{name} ({code})]({abs_url(category_path(code, cat['slug']))})")
    lines.append("")
    return "\n".join(lines)


def build_ads_txt() -> str:
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    pub = re.sub(r"^ca-", "", client) if client else ""
    if pub:
        return (
            "# ads.txt — Google AdSense\n"
            f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n"
        )
    return (
        "# ads.txt — Google AdSense (승인 후 사용)\n"
        "#\n"
        "# AdSense 승인이 나면 site.config.json 의 adsense.client 에 \"ca-pub-1234567890123456\" 을 입력하고\n"
        "# build.py 를 다시 실행하면 이 파일이 아래 한 줄로 자동 생성됩니다.\n"
        "#\n"
        "#   google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n"
        "#\n"
        "# (앞의 'ca-'는 빼고 pub- 숫자만 적습니다.)\n"
    )


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------


def build() -> dict:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # 1. Static assets -> dist/assets
    assets_src = STATIC_DIR / "assets"
    if assets_src.is_dir():
        shutil.copytree(assets_src, DIST_DIR / "assets")

    # 2. Static files in static/ root (e.g. naver verification HTML files) -> dist/
    for item in STATIC_DIR.iterdir():
        if item.name == "assets" or item.name.startswith("."):
            continue
        target = DIST_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    html_count = 0
    sitemap_entries: list[dict] = []

    # 3. Homes
    for lang in LANGS:
        out = build_home(lang)
        target = DIST_DIR / ("index.html" if lang == DEFAULT_LANG else f"{lang}/index.html")
        write(target, out)
        html_count += 1
        latest = max([p.updated for p in posts_for(lang, "post")], default="2026-12-30")
        sitemap_entries.append(
            {
                "path": home_path(lang),
                "lastmod": latest,
                "changefreq": "daily",
                "priority": "1.0",
                "alternates": {l: home_path(l) for l in LANGS},
            }
        )

    # 4. Posts & pages
    for post in POSTS:
        out = build_post(post) if post.type == "post" else build_page(post)
        write(DIST_DIR / post.lang / post.slug / "index.html", out)
        html_count += 1

        alternates = {}
        for l, alt_post in PAIRS.get(post.translation_key, {}).items():
            if alt_post.type == post.type:
                alternates[l] = post_path(alt_post)
        if post.type == "post":
            sitemap_entries.append(
                {
                    "path": post_path(post),
                    "lastmod": post.updated,
                    "changefreq": "weekly",
                    "priority": "0.8" if post.slug == "korea-hidden-blue-ocean-special-cleaning-and-ac" else "0.7",
                    "alternates": alternates,
                }
            )
        else:
            sitemap_entries.append(
                {
                    "path": post_path(post),
                    "lastmod": post.updated,
                    "changefreq": "monthly",
                    "priority": "0.4",
                    "alternates": alternates,
                }
            )

    # 5. Category pages
    for lang in LANGS:
        for cat in CATEGORIES:
            out, has_posts = build_category(lang, cat)
            write(DIST_DIR / lang / "category" / cat["slug"] / "index.html", out)
            html_count += 1
            if has_posts:
                lastmod = max(
                    [
                        p.updated
                        for p in POSTS
                        if p.lang == lang and p.type == "post" and p.category == cat["slug"]
                    ],
                    default="2026-12-30",
                )
                sitemap_entries.append(
                    {
                        "path": category_path(lang, cat["slug"]),
                        "lastmod": lastmod,
                        "changefreq": "weekly",
                        "priority": "0.6",
                        "alternates": {l: category_path(l, cat["slug"]) for l in LANGS},
                    }
                )

    # 6. 404
    write(DIST_DIR / "404.html", build_404())
    html_count += 1

    # 6b. Admin page (/admin/): noindex,nofollow and kept out of sitemap,
    # RSS, and llms.txt. It only links to the Google-login operator page.
    write(DIST_DIR / "admin" / "index.html", build_admin())
    html_count += 1

    # 7. Feeds
    for lang in LANGS:
        write(DIST_DIR / rss_path(lang).lstrip("/"), build_rss(lang))

    # 8. Sitemap, robots, ads.txt, CNAME, .nojekyll
    write(DIST_DIR / "sitemap.xml", build_sitemap(sitemap_entries))
    write(DIST_DIR / "robots.txt", build_robots())
    write(DIST_DIR / "llms.txt", build_llms_txt())
    write(DIST_DIR / "ads.txt", build_ads_txt())
    write(DIST_DIR / ".nojekyll", "")
    custom_domain = str(CFG.get("custom_domain", "")).strip()
    if custom_domain:
        write(DIST_DIR / "CNAME", custom_domain + "\n")

    return {
        "html_pages": html_count,
        "posts": len([p for p in POSTS if p.type == "post"]),
        "pages": len([p for p in POSTS if p.type == "page"]),
        "categories": len(CATEGORIES) * len(LANGS),
        "sitemap_urls": len(sitemap_entries),
        "assets": len(list((DIST_DIR / "assets").rglob("*"))) if (DIST_DIR / "assets").exists() else 0,
        "dist": str(DIST_DIR),
    }


def main() -> int:
    try:
        result = build()
    except Exception as exc:  # pragma: no cover - CLI surface
        print(f"[build] FAILED: {exc}", file=sys.stderr)
        raise
    print("[build] Craft & Coin site built successfully")
    for key, value in result.items():
        print(f"  {key:14s}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
