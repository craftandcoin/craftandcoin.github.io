# Craft & Coin (`craft.semihlee.com`)

"손으로 짓는 일, 정직하게 버는 돈" — 남이 안 해서 되는 일, 소자본 사업, 세계의 일과 철학을 15개 언어로 다루는 편집 매거진의 정적 사이트입니다.
Python 표준 라이브러리만으로 동작하는 자체 생성기(`build.py`)로 `content/<lang>/*.md` 를 `dist/` HTML 로 빌드하고, GitHub Pages 가 배포합니다.

- 한국어 홈: `/` · 영어 홈: `/en/` · 그 외 13개 언어: `/<lang>/`
- 글: `/<lang>/korea-hidden-blue-ocean-special-cleaning-and-ac/`
- 카테고리: `/<lang>/category/side-hustle/`, `.../blue-ocean/`, `.../world-work/`
- 소개: `/<lang>/about/`

## 폴더 구조

```
craftandcoin-blog/
├── build.py                 # 정적 사이트 생성기 (표준 라이브러리만 사용)
├── site.config.json         # 사이트 URL · 브랜드 · AdSense · 카테고리 15개 언어
├── content/<lang>/*.md      # 글/페이지 15개 언어 (ko, en, tr, ar, th, bg, ru, de, fr, el, pl, ky, ja, zh, es)
├── templates/               # base / home / post / page / category / notfound / admin
├── static/assets/           # dist/assets 로 그대로 복사 (css, js, img/{art,og,brand})
├── tools/
│   ├── make_og_images.py    # OG 미리보기 이미지 생성 (선택, Pillow 필요)
│   └── verify.py            # 빌드 결과 검증
├── deploy/pages-workflow.yml # GitHub Actions 배포 워크플로 원본 (deploy/ 보관)
└── dist/                    # 빌드 결과 (git 추적 제외, gh-pages 브랜치로 배포)
```

## 로컬 빌드 & 검증

```bash
cd craftandcoin-blog
python3 build.py          # dist/ 재생성
python3 tools/verify.py   # 링크·hreflang·canonical·JSON-LD·sitemap·RSS·아트 이미지 검증
```

## 글 추가하기

`content/<lang>/` 에 `.md` 파일을 만들고 상단에 front matter 를 적습니다.

```markdown
---
title: "글 제목"
description: "검색 결과에 보일 1~2문장 요약"
date: 2026-12-30
updated: 2026-12-30
category: blue-ocean          # side-hustle | blue-ocean | world-work
tags: ["태그1", "태그2"]
affiliate: false
slug: post-slug               # URL 경로 (/<lang>/<slug>/)
translationKey: post-slug     # 언어별 짝 연결 (모든 언어에서 같은 값)
lang: ko
type: post                    # post | page
featured: true
cover_label: "01"
cover_sub: "짧은 부제"
---
```

본문 Markdown: 표준 제목(`##`, `###`), 목록, 표, 인용, 링크, 굵게/기울임, 이미지(`/assets/img/art/<file>.webp`),
콜아웃 `> [!SUMMARY]`, `> [!NOTE]`, `> [!WARNING]`.

## 15개 언어

`site.config.json` 의 `languages` 배열이 단일 기준입니다: `ko, en, tr, ar, th, bg, ru, de, fr, el, pl, ky, ja, zh, es`.
아랍어(`ar`)는 `<html lang="ar" dir="rtl">` + CSS RTL 보정이 자동 적용됩니다.

- 헤더 언어 전환기: `<details class="lang-switch">` 드롭다운(스크롤)
- 루트 홈(`/`)만 브라우저 언어/저장 선택(`localStorage.craftcoin_lang`)으로 자동 이동, 봇 제외, 미지원 언어는 `/en/`
- `hreflang`(전 언어 + `x-default` → ko) · `og:locale:alternate` · sitemap `xhtml:link` 자동 생성
- `/llms.txt` · `robots.txt`(Googlebot, Yeti, Daumoa, Bingbot, Yandex + AI 크롤러) · 언어별 `rss.xml` 15개

## 도메인 설정

`site.config.json` 의 `site_url` 만 바꾸면 canonical · OG · hreflang · sitemap · RSS · 내부 링크가 모두 바뀝니다.

```json
{
  "site_url": "https://craft.semihlee.com",
  "custom_domain": "craft.semihlee.com"
}
```

- `custom_domain` 이 있으면 `dist/CNAME` 이 자동 생성됩니다.
- Cloudflare DNS: `CNAME` / 이름 `craft` / 대상 `craftandcoin.github.io` / 프록시 끄기(회색 구름).
- GitHub 저장소 **Settings → Pages**: Source `Deploy from a branch` → `gh-pages` / `(root)`, Custom domain `craft.semihlee.com`.

## 배포

```bash
# main: 소스 커밋·푸시
git add -A && git commit -m "update" && git push origin main
# gh-pages: dist 재배포
python3 build.py
rm -rf /tmp/cc-ghpages && cp -r dist /tmp/cc-ghpages && cd /tmp/cc-ghpages \
  && git init -b gh-pages && git remote add origin https://github.com/craftandcoin/craftandcoin.github.io.git \
  && git add -A && git commit -m "deploy" && git push -f origin gh-pages
```

GitHub Actions 자동 배포가 필요하면 `deploy/pages-workflow.yml` 내용을 GitHub 웹에서 `.github/workflows/pages.yml` 로 만들고
**Settings → Pages → Source** 를 **GitHub Actions** 로 지정합니다.

## 수익화 — Google AdSense

`site.config.json` 의 `adsense.client = "ca-pub-2593360757733558"` 이 설정되어 있어:

- 모든 페이지 `<head>` 에 `<meta name="google-adsense-account" content="ca-pub-2593360757733558">` 와
  `adsbygoogle.js?client=ca-pub-2593360757733558` 스크립트가 들어갑니다.
- `dist/ads.txt` 에 `google.com, pub-2593360757733558, DIRECT, f08c47fec0942fa0` 이 생성됩니다.
- `adsense.slots` (in_article_top / in_article_bottom / home_inline) 에 광고 단위 ID를 넣으면 해당 위치에 수동 광고가 출력됩니다.
  비어 있으면 주석 placeholder 만 남습니다.
- Auto ads 가 넣는 `.google-auto-placed` / `ins.adsbygoogle` 요소는 `style.css` 끝의 "Google AdSense — defensive layout rules" 블록이
  폭 제한·여백·미채움 슬롯 접힘(`data-ad-status="unfilled"`)·헤더/카드 보호를 처리합니다.

## 검색엔진 등록

`site.config.json` 의 `google_site_verification`, `naver_site_verification`, `bing_site_verification`, `yandex_verification` 에
인증 값을 넣고 다시 빌드하면 `<head>` 에 메타 태그가 출력됩니다. `sitemap.xml` 제출 주소: `https://craft.semihlee.com/sitemap.xml`.

### `/admin/` 관리자 페이지

모든 페이지 푸터 맨 아래의 **`관리자`** 링크가 `/admin/` 으로 연결됩니다. 이 사이트와 저장소는 공개이므로
`/admin/` 에는 로그인 버튼만 있고, 검색엔진 링크 등 실제 내용은 Google Apps Script 웹 앱에 있습니다.

- 웹 앱은 **실행 계정: 나 / 액세스 권한: 나만** 으로 배포해, 구글이 소유자 계정에만 열어 줍니다.
- 웹 앱 주소(`https://script.google.com/macros/s/.../exec`)는 `site.config.json` 의 `admin_app_url` 에 넣습니다.
- `/admin/` 은 `noindex, nofollow` 이며 `sitemap.xml` · `rss.xml` · `llms.txt` 에 넣지 않습니다.
- 운영용 내용을 `templates/admin.html` 에 다시 넣지 마세요. 누구나 볼 수 있습니다.
