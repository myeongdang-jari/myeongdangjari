"""도깨비 시장 HTML에 겨울호 표지와 상품 장 바로가기를 넣는다."""
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import os
import re

import shop_front

BASE = "https://myeongdang-jari.github.io/myeongdangjari/"
CATEGORIES = (
    ("window", "단열·방한", "bm-bubble-wrap"),
    ("street", "차량·외출", "bm-touch-gloves"),
    ("bed", "난방·이불", "bm-fleece-blanket"),
    ("soup", "간식·어묵", "bm-hoppang"),
    ("xmas", "크리스마스", "bm-mini-tree"),
    ("chores", "욕실·살림", "bm-silicone-container-s"),
    ("wow", "남편 위시", "bm-drone"),
    ("resilience", "재난·비상", "bm-lantern-powerbank"),
    ("made-in-korea", "국내 생산", "bm-pure-sunday-dishcloth"),
    ("gift-xmas", "크리스마스 선물", "bm-gift-stanley"),
)

def apply_brand(page):
    """브랜드 표식은 사이트에 이미 있는 공식 로고(assets/brand/logo.svg)를 쓴다.
    Codex 시안은 같은 그림을 base64로 다시 그려 넣었지만, 원본 파일을 그대로 두는 편이
    브랜드가 흔들리지 않고 파비콘·애플 터치 아이콘도 지금 PNG를 유지할 수 있다."""
    logo = BASE + "assets/brand/logo.svg"
    mark = '<span class="mk"><img class="mdj-brand-icon" src="' + logo + '" width="36" height="36" alt="" decoding="async"></span>'
    page = re.sub(r'<span class="mk">(?:<svg\b.*?</svg>|<img\b[^>]*>)</span>', lambda _: mark, page, flags=re.S)
    page = re.sub(r'<img\b(?=[^>]*\bclass="mdjlogo")[^>]*>', lambda _: '<img class="mdjlogo" src="' + logo + '" width="46" height="46" alt="" loading="lazy">', page)
    return page


def configure_stats(page):
    raw = os.environ.get("DOKKAEBI_COUNTER_URL", "").strip()
    if raw:
        url = urlsplit(raw)
        if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment or url.path != "/counter":
            raise ValueError("DOKKAEBI_COUNTER_URL은 HTTPS /counter 주소여야 합니다.")
    meta = '<meta name="dokkaebi-counter" content="' + escape(raw, quote=True) + '">\n'
    return page.replace("</head>", meta + "</head>", 1)


def remove_remote_fonts(page):
    return re.sub(r'(?m)^[ \t]*<link\b[^>\n]*https://fonts\.(?:googleapis|gstatic)\.com[^>\n]*>[ \t]*\n?', '', page)


def apply_layout(page, data, toss_items=None, details=None, best_notes=None):
    folder = Path(__file__).resolve().parent
    by_id = {p["id"]: p for p in data}
    counts = Counter(p["s"] for p in data)
    categories = []
    for key, label, featured in CATEGORIES:
        if not counts[key]:
            continue
        item = by_id.get(featured)
        if not item or item.get("s") != key:
            item = next(p for p in data if p["s"] == key)
        img = escape(item["imgs"][0], quote=True)
        categories.append(
            f'<li><button type="button" data-mk-category="{key}" aria-label="{label} 상품 {counts[key]}가지 보기">'
            f'<img src="{img}" alt="" width="66" height="66" loading="eager"><span>{label}</span>'
            f'<small>{counts[key]}가지</small></button></li>'
        )
    original = re.search(r'<section class="hero">.*?</section>', page, re.S)
    if not original:
        raise ValueError("기존 hero 섹션을 찾을 수 없습니다.")
    # 2026-12-10 — 표지(매거진 커버) 자리에 쇼핑몰 히어로와 카테고리 탭·상품 그리드를 세운다.
    # 상품·링크·장·#p= 딥링크는 손대지 않고 첫 화면의 옷만 바꾼다.
    labels = {k: v for k, v, _ in CATEGORIES}
    hero, shop, shop_css, shop_js = shop_front.render(
        data, labels, toss_items or [], details or {}, best_notes or {})
    cover = hero + shop + f'''<nav class="mk-depts" aria-labelledby="mk-dept-title"><h2 id="mk-dept-title">장별로 둘러보기</h2><ul class="mk-deptlist">{"".join(categories)}</ul></nav>'''
    page = page[:original.start()] + cover + page[original.end():]
    page = page.replace('<div class="tin" role="tablist">', '<div class="tin"><div class="mk-tabgroup" role="tablist" aria-label="시장 화면">', 1)
    nav_end = page.index("</div>", page.index('id="tab-b"'))
    search = '<button type="button" class="mk-search" id="mk-search" aria-label="전체 상품 검색"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/></svg><span>상품 검색</span></button>'
    page = page[:nav_end] + "</div>" + search + page[nav_end:]
    page = page.replace('<a class="brand" href="./">','<a class="brand" href="#main">',1)
    title = re.search(r'(<h2 id="h-reels">).*?(</h2>)',page,re.S)
    if not title:
        raise ValueError("릴스 제목을 찾을 수 없습니다.")
    page = page[:title.start()] + title[1] + "영상으로 만나는 살림" + title[2] + page[title.end():]
    rsub = re.search(r'<p class="rsub">.*?</p>',page,re.S)
    controls = ['<div class="mk-railbtns">']
    for key, label, points in (("prev","이전 릴스 목록","15 4 7 12 15 20"),("next","다음 릴스 목록","9 4 17 12 9 20")):
        controls.append(f'<button type="button" id="mk-{key}" aria-label="{label}" aria-controls="mk-rail"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><polyline points="{points}"/></svg></button>')
    controls.append("</div>")
    page = page[:rsub.start()] + '<p class="rsub">사용 장면을 보고 상품과 조건을 확인하세요.</p>' + "".join(controls) + page[rsub.end():]
    page = page.replace('<ul class="rail"', '<ul id="mk-rail" class="rail"',1)
    css = (folder/"market-layout.css").read_text(encoding="utf8")
    js = (folder/"market-layout.js").read_text(encoding="utf8")
    page = (configure_stats(apply_brand(remove_remote_fonts(page)))
            .replace("</style>", shop_css + "\n" + css + "\n</style>", 1)
            .replace("</body>", "<script>\n" + shop_js + "\n" + js + "\n</script>\n</body>", 1))
    return page
