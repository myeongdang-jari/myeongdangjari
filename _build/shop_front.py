"""도깨비 시장 — 첫 화면을 '전문 쇼핑몰' 형태로 세우는 모듈.

2026-12-10 대표님 지시「구글 api 사용해주고, 우리 깃 사이트로 전문적인 쇼핑몰로 만들어줘」에 따라
표지(매거진 커버) 자리에 상거래형 히어로와 카테고리 탭·상품 그리드를 세운다.

원칙
- 상품 데이터·제휴 링크·상세(#p=)·장(#s-…)·토스 띠(#s-toss)·공정위 고지는 건드리지 않는다.
  이 모듈은 '첫 화면의 옷'만 새로 짓고, 기존 섹션은 그 아래에 그대로 둔다.
- 문구 규칙: 가격 숫자·최저가·써 본 척·효과 장담·이모지 없이. 실측한 상품평 수만 쓴다.
- 클릭·유입 추적: 링크에 utm_* 를 읽어 기기에 남기고(gtag 가 있으면 이벤트도 보낸다),
  쇼핑몰 카드 클릭을 상품 id·탭과 함께 기록한다. 제휴 링크 자체는 변형하지 않는다.
"""

from html import escape

# 탭 정의 — (키, 이름, 한 줄 설명, 상품 id 목록, 더 볼 곳)
# id 순서가 화면 순서다. 없는 id는 조용히 건너뛴다.
TABS = [
    {
        "key": "deal",
        "label": "오늘의 특가",
        "desc": "이번 주에 새로 담은 물건부터, 상품평이 두껍게 쌓인 것까지 지금 눈에 들어오는 순서로 놓았습니다.",
        "ids": [
            "bm-gulgang-muscle-mug",
            "bm-bulgom-insoles-260", "bm-littlecloud-bath-chair",
            "bm-mini-wireless-humidifier-oa-hm048", "bm-comet-folding-bath-tub",
            "bm-speedi-handwarmer-powerbank", "bm-stanley-mini-bottle-236",
            "bm-unimax-bath-heater-upt-b3205w", "bm-minix-shift-kimchi-39l",
            "bm-taesa-3layer-bubble-10m", "bm-comet-quilted-thermal-curtain",
            "bm-cetaphil-cream-550", "bm-airboss-stroller-cover",
            "bm-inblis-detergent-20l", "bm-annex-kids-gloves",
            "bm-orivo-fold-dishrack", "bm-yunohana-bath-powder-400g-4",
        ],
        "more": ("#s-best", "베스트 후기 4가지 더 보기"),
    },
    {
        "key": "winter",
        "label": "사우나·방한템",
        "desc": "집 안에서 땀 빼는 사우나·족욕부터 출퇴근길 방한까지, 겨울에 몸을 데우는 쪽으로 모았습니다.",
        "ids": [
            "bm-bulgom-insoles-260",
            "bm-comet-folding-bath-tub",
            "bm-home-sauna", "bm-foot-spa", "bm-unimax-bath-heater-upt-b3205w",
            "bm-bathroom-heater", "bm-leg-warmer", "bm-touch-gloves",
            "bm-heated-boots", "bm-heating-vest", "bm-balaclava",
            "bm-water-heating-mat", "bm-wearable-blanket", "bm-comet-quilted-thermal-curtain",
        ],
        "more": ("#s-window", "단열·방한 6가지부터 장별로 보기"),
    },
    {
        "key": "home",
        "label": "주방·살림",
        "desc": "설거지·청소·수납처럼 매일 손이 가는 일을 덜어 주는 것들만 골랐습니다.",
        "ids": [
            "bm-littlecloud-bath-chair",
            "bm-thermal-pot", "bm-veg-spinner", "bm-silicone-container-s",
            "bm-orivo-fold-dishrack", "bm-electric-grill", "bm-fishbread-maker",
            "bm-sink-splash", "bm-filter-shower", "bm-shower-rod-shelf",
            "bm-homstar-pink", "bm-food-waste-bin", "bm-minix-shift-kimchi-39l",
        ],
        "more": ("#s-chores", "욕실·살림 52가지 장별로 보기"),
    },
    {
        "key": "toss",
        "label": "토스 하루특가",
        "desc": "토스 하루특가와 BEST에서 고른 먹거리·살림입니다. 평점·후기 수는 상품 페이지에서 확인한 값이고, 가격·조건은 토스쇼핑에서 확인해 주세요.",
        "ids": [],  # 토스 상품은 TOSS_ITEMS 에서 따로 채운다
        "more": ("#s-toss", "토스 하루특가 크게 보기"),
    },
    {
        "key": "digital",
        "label": "추천 디지털 툴",
        "desc": "집 안 가전부터 출퇴근 가방에 넣는 기기까지, 화면과 버튼이 붙은 물건들입니다.",
        "ids": [
            "bm-mini-wireless-humidifier-oa-hm048",
            "bm-led-thermo-clock", "bm-slim-power-strip", "bm-dyson-airwrap",
            "bm-drone", "bm-premiere-projector", "bm-neck-massager",
            "bm-gift-massage-gun", "bm-gift-qcy", "bm-gift-toothbrush",
            "bm-powerbank-30000", "bm-lantern-powerbank", "bm-dehumidifier-12l",
        ],
        "more": ("#s-wow", "남편 위시 6가지 장별로 보기"),
    },
]

# 이번 주에 새로 담은 상품 — 카드에 '신상' 표시를 붙인다(2026-12-14 등록분 포함).
NEW_IDS = {
    "bm-gulgang-muscle-mug",
    "bm-bulgom-insoles-260", "bm-littlecloud-bath-chair",
}

SHOP_DISC = ("카드의 링크는 쿠팡 파트너스·토스쇼핑 쉐어링크 활동의 일환으로, "
             "이에 따른 일정액의 수수료를 제공받습니다. 가격과 배송 조건은 판매처에서 확인해 주세요.")

CSS = r"""
/* ===== 쇼핑몰 첫 화면 (shop_front.py) ===== */
.shop-hero{max-width:var(--w);margin:clamp(14px,2vw,24px) auto 0;padding:0 var(--pad)}
.shero{position:relative;display:grid;grid-template-columns:minmax(0,1.14fr) minmax(0,.86fr);
  background:linear-gradient(118deg,#1F4634 0%,#2C5A43 52%,#376B4F 100%);
  border:1px solid #244838;border-radius:20px;overflow:hidden;isolation:isolate;
  box-shadow:0 14px 34px #1b33261f}
.shero:before{content:"";position:absolute;inset:0;z-index:0;opacity:.5;
  background:radial-gradient(520px 260px at 88% 8%, rgba(224,188,110,.30), transparent 68%),
             radial-gradient(420px 240px at 4% 96%, rgba(255,255,255,.10), transparent 70%)}
.shero-copy{position:relative;z-index:2;padding:clamp(24px,3.4vw,46px) 0 clamp(24px,3.2vw,44px) clamp(22px,3.6vw,54px)}
.sribbon{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;
  background:#f7efd9d9;color:#3c2f14;font-size:11.5px;font-weight:700;letter-spacing:.03em}
.sribbon b{color:#8A6420;font-weight:800}
.shero h1{font-family:var(--serif);color:#FFFDF6;letter-spacing:-.045em;line-height:1.16;
  font-size:clamp(27px,3.5vw,44px);margin:14px 0 0;font-weight:700}
.shero h1 em{font-style:normal;color:#F0D79B}
.slead{color:#E7E3D6;font-size:clamp(13px,1.25vw,15px);line-height:1.75;margin:13px 0 0;max-width:44em}
.scta{display:flex;flex-wrap:wrap;gap:9px;margin-top:20px}
.scta a{display:inline-flex;align-items:center;justify-content:center;gap:7px;height:46px;
  padding:0 22px;border-radius:12px;font-size:14px;font-weight:700;letter-spacing:-.01em;
  transition:transform .16s ease,background .16s ease,color .16s ease}
.scta .p{background:#F0D79B;color:#2B2410;box-shadow:0 6px 16px #00000024}
.scta .p:hover{background:#F7E3B4;transform:translateY(-1px)}
.scta .s{border:1px solid #f7efd980;color:#F7F3E6}
.scta .s:hover{background:#ffffff14}
.sbadges{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:16px;padding:0;list-style:none;
  color:#D8DFD3;font-size:11.5px;letter-spacing:.01em}
.sbadges li{display:inline-flex;align-items:center;gap:6px}
.sbadges li:before{content:"";width:5px;height:5px;border-radius:50%;background:#DCBB74}
.sstage{position:relative;z-index:1;display:flex;align-items:flex-end;justify-content:center;padding:10px 10px 0}
.sstage img{width:min(100%,400px);height:auto;aspect-ratio:1;object-fit:contain;
  filter:drop-shadow(0 12px 20px #0e231a45);animation:dkFloat 5.2s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){.sstage img{animation:none}}

/* 쇼핑 본문 */
.shop{max-width:var(--w);margin:clamp(24px,3vw,40px) auto 0;padding:0 var(--pad)}
.shop-head{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap}
.shop-head .sk{font-size:11.5px;font-weight:700;letter-spacing:.14em;color:var(--gold);text-transform:uppercase}
.shop-head h2{font-family:var(--serif);font-size:clamp(23px,2.9vw,32px);letter-spacing:-.035em;color:var(--ink);margin:5px 0 0}
.shop-head p.shsub{font-size:13px;color:var(--sub);margin:0;max-width:38em;line-height:1.7}
.stabs{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;padding:12px 0 10px;margin-top:8px;
  position:sticky;top:calc(var(--hh) + var(--tabh));z-index:35;
  background:#FAF7F0;
  -webkit-backdrop-filter:saturate(140%) blur(10px);backdrop-filter:saturate(140%) blur(10px);
  border-bottom:1px solid transparent;scroll-snap-type:x proximity}
.stabs::-webkit-scrollbar{display:none}
.stabs.stuck{border-bottom-color:var(--line)}
.stab{flex:0 0 auto;display:inline-flex;align-items:center;gap:7px;height:42px;padding:0 16px;
  border-radius:999px;border:1px solid var(--line-2);background:#fff;color:var(--body);
  font-family:inherit;font-size:13.5px;font-weight:700;letter-spacing:-.01em;white-space:nowrap;
  cursor:pointer;scroll-snap-align:start;transition:background .16s,border-color .16s,color .16s,box-shadow .16s}
.stab:hover{border-color:#c8bda3}
.stab .n{font-size:11px;font-weight:600;color:var(--sub);font-variant-numeric:tabular-nums}
.stab[aria-selected="true"]{background:var(--forest);border-color:var(--forest);color:#FFFDF7;
  box-shadow:0 6px 16px #2c5a4330}
.stab[aria-selected="true"] .n{color:#D9E6DA}
.stab:focus-visible{outline:3px solid #a86508;outline-offset:2px}

.spanel[hidden]{display:none}
.spanel-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:6px 0 0}
.spanel-head h3{font-size:15px;font-weight:700;color:var(--ink);letter-spacing:-.01em;margin:0}
.spanel-head p{font-size:12.5px;color:var(--sub);margin:0;line-height:1.6}
.sgrid{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
  gap:clamp(10px,1.5vw,18px);margin:14px 0 0;padding:0}
.sc{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);
  border-radius:14px;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.sc:hover{transform:translateY(-2px);box-shadow:0 12px 26px #2b251a14;border-color:var(--line-2)}
.scph{position:relative;display:block;aspect-ratio:1/1;background:var(--img-bg);overflow:hidden}
.scph img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .35s ease}
.sc:hover .scph img{transform:scale(1.03)}
.scflag{position:absolute;left:8px;top:8px;display:inline-flex;gap:5px}
.scflag span{display:inline-flex;align-items:center;height:22px;padding:0 8px;border-radius:6px;
  font-size:10.5px;font-weight:800;letter-spacing:.02em;background:#2C5A43;color:#FFFDF7;
  box-shadow:0 2px 6px #0000001f}
.scflag .new{background:#8A6420}
.scflag .reel{background:#1F2A37}
.scb{display:flex;flex-direction:column;gap:6px;padding:11px 12px 13px;flex:1}
.sck{font-size:11px;font-weight:700;color:var(--gold);letter-spacing:.02em;margin:0}
.scn{font-size:13.5px;line-height:1.45;font-weight:600;color:var(--ink);letter-spacing:-.012em;margin:0;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.9em}
.scn a:hover{text-decoration:underline;text-underline-offset:2px}
.sch{font-size:12px;line-height:1.55;color:var(--sub);margin:0;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.7em}
.screv{font-size:11px;font-weight:700;color:#7A6A45;margin:0;font-variant-numeric:tabular-nums}
.screv b{color:var(--ink)}
.scact{display:flex;gap:6px;margin-top:auto;padding-top:4px}
.sbuy{flex:1;display:inline-flex;align-items:center;justify-content:center;gap:5px;min-height:40px;
  border-radius:10px;background:var(--forest);color:#FFFDF7;font-size:12.5px;font-weight:700;
  letter-spacing:-.01em;transition:background .16s}
.sbuy:hover{background:var(--forest-2)}
.sbuy i{font-style:normal;font-size:11px;opacity:.8}
.sdet{flex:0 0 auto;min-width:44px;min-height:40px;border-radius:10px;border:1px solid var(--line-2);
  background:#FCFAF4;color:var(--body);font-family:inherit;font-size:11.5px;font-weight:700;cursor:pointer;
  transition:background .16s,border-color .16s}
.sdet:hover{background:#F3EEE1;border-color:#c9be9f}
.sc.toss .sbuy{background:#0B63D6}
.sc.toss .sbuy:hover{background:#0a55ba}
.sc.toss .sck{color:#0B63D6}
.smore{display:flex;justify-content:center;margin:18px 0 0}
.smore a{display:inline-flex;align-items:center;gap:8px;height:44px;padding:0 20px;border-radius:999px;
  border:1px solid var(--line-2);background:#fff;color:var(--body);font-size:13px;font-weight:700}
.smore a:hover{border-color:#c8bda3;background:#FCFAF4}
.sdisc{font-size:11.5px;color:var(--sub);line-height:1.7;margin:16px 0 0}
.sempty{padding:26px 0;color:var(--sub);font-size:13px}

/* 하단 서비스 줄 — 편집일기·바로가기·공유 */
.shop-hero .mk-under{flex-wrap:wrap;gap:0 20px;padding:5px 2px;align-items:center}
.shop-hero .mk-under summary,.shop-hero .mk-under a{font-size:12.5px;padding:11px 0;color:#334f3d}
.shop-hero .mk-under summary:hover,.shop-hero .mk-under a:hover{color:var(--forest)}
.shop-hero .mk-under details[open]{flex:1 1 100%}
.shop-hero .mk-under details p{font-size:12.5px;line-height:1.7;color:var(--sub);margin:0 0 8px}
.shop-hero .mk-under .mv-button{display:inline-flex;align-items:center;gap:6px;height:36px;min-height:36px;
  margin-left:auto;padding:0 14px;border-radius:999px;border:1px solid var(--line-2);background:#fff;
  color:var(--forest);font-family:inherit;font-size:12.5px;font-weight:700;cursor:pointer}
.shop-hero .mk-under .mv-button:hover{background:#F4EEE1;border-color:#c8bda3}
.shop-hero .mk-under .mv-button svg{width:16px;height:16px}
.shop-hero .mk-under .mv-status{flex-basis:100%;font-size:12px;color:var(--forest)}

@media (max-width:1020px){
  .sgrid{grid-template-columns:repeat(3,minmax(0,1fr))}
  .shero{grid-template-columns:minmax(0,1.2fr) minmax(0,.8fr)}
}
@media (max-width:720px){
  .shop-hero{margin-top:10px}
  .shero{display:grid;grid-template-columns:minmax(0,1fr) 88px;align-items:start;
    border-radius:16px;padding-bottom:6px}
  .shero-copy{padding:14px 2px 8px 14px}
  .sribbon{font-size:10.5px;padding:5px 11px}
  .shero h1{font-size:clamp(23px,6.2vw,28px);margin-top:10px;line-height:1.22}
  .slead{font-size:12.5px;line-height:1.6;margin-top:8px;display:-webkit-box;-webkit-line-clamp:2;
    -webkit-box-orient:vertical;overflow:hidden}
  .scta{margin-top:14px;gap:7px}
  .scta a{height:44px;padding:0 14px;font-size:13px;flex:1 1 auto}
  .sbadges{font-size:10.5px;margin-top:10px;gap:4px 10px;padding-bottom:2px}
  .sbadges li:last-child{display:none}
  .sstage{align-self:start;justify-self:end;width:auto;padding:12px 6px 0 0;margin:0}
  .sstage img{width:84px;animation:none}
  .shop{margin-top:16px}
  .shop-head h2{font-size:21px;margin-top:3px}
  .shop-head p.shsub{font-size:12px;line-height:1.6;display:-webkit-box;-webkit-line-clamp:2;
    -webkit-box-orient:vertical;overflow:hidden}
  .stabs{top:calc(var(--hh) + 41px);padding:10px 0 8px;margin-top:2px}
  .stab{height:40px;padding:0 14px;font-size:13px}
  .sgrid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
  .sc{border-radius:12px}
  .scb{padding:10px 10px 11px;gap:5px}
  .scn{font-size:12.5px;line-height:1.4;min-height:2.8em}
  .sch{font-size:11.5px;line-height:1.5;min-height:2.6em}
  .sbuy{min-height:42px;font-size:12px}
  .sdet{min-width:40px;min-height:42px}
  .shop-head h2{font-size:22px}
  .shop-head p.shsub{font-size:12.5px}
}
@media (max-width:360px){ .sgrid{grid-template-columns:1fr} }
"""

JS = r"""
(function () {
  'use strict';
  var tabs = [].slice.call(document.querySelectorAll('.stab[data-shop]'));
  var panels = [].slice.call(document.querySelectorAll('.spanel'));
  var bar = document.querySelector('.stabs');
  if (!tabs.length) return;

  /* ---------- 유입 표시(utm_*) — SNS 링크에서 온 갈래를 기기에 남긴다 ---------- */
  var KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'];
  var UTM = {};
  (function () {
    var q = null;
    try { q = new URLSearchParams(location.search); } catch (e) {}
    if (q) KEYS.forEach(function (k) { var v = q.get(k); if (v) UTM[k] = v; });
    var rec = null;
    try { rec = JSON.parse(localStorage.getItem('dk-utm-v1') || 'null'); } catch (e) {}
    if (UTM.utm_source) {
      UTM.t = Date.now();
      try { localStorage.setItem('dk-utm-v1', JSON.stringify(UTM)); } catch (e) {}
    } else if (rec && rec.t && Date.now() - rec.t < 30 * 864e5) {
      UTM = rec;
    }
  })();

  function gtag(name, params) {
    try { if (typeof window.gtag === 'function') window.gtag('event', name, params); } catch (e) {}
  }
  function log(kind, value) {
    try {
      var s = JSON.parse(localStorage.getItem('dk-shop-v1') || '[]');
      s.push({ t: Date.now(), k: kind, v: value, src: UTM.utm_source || '', camp: UTM.utm_campaign || '' });
      localStorage.setItem('dk-shop-v1', JSON.stringify(s.slice(-80)));
    } catch (e) {}
  }

  function show(key, focus) {
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-shop') === key;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      if (on && focus) t.focus();
    });
    panels.forEach(function (p) { p.hidden = p.id !== 'sp-' + key; });
    gtag('shop_tab', { tab: key, utm_source: UTM.utm_source || '' });
    log('tab', key);
  }

  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { show(t.getAttribute('data-shop'), false); });
    t.addEventListener('keydown', function (e) {
      var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      var next = tabs[(i + d + tabs.length) % tabs.length];
      show(next.getAttribute('data-shop'), true);
    });
  });

  /* 첫 탭만 열어 둔다(마크업 기본값과 어긋나도 맞춘다) */
  var active = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || tabs[0];
  show(active.getAttribute('data-shop'), false);

  /* ?tab=winter 처럼 들어오면 그 탭을 열어 준다 — 홍보 링크용 */
  (function () {
    var want = null;
    try { want = new URLSearchParams(location.search).get('tab'); } catch (e) {}
    if (!want) return;
    var hit = tabs.filter(function (t) { return t.getAttribute('data-shop') === want; })[0];
    if (hit) show(want, false);
  })();

  /* ---------- 쇼핑몰 카드 클릭 기록 · 전체 상품 탭으로 넘기기 ---------- */
  document.addEventListener('click', function (e) {
    var node = e.target;
    while (node && node !== document) {
      if (node.classList && node.classList.contains('sbuy')) {
        var pid = node.getAttribute('data-pid') || '';
        var tab = node.getAttribute('data-ct') || '';
        log('click', tab + ':' + pid);
        gtag('shop_click', {
          item_id: pid, shop_tab: tab,
          utm_source: UTM.utm_source || '', utm_campaign: UTM.utm_campaign || ''
        });
        return;
      }
      if (node.hasAttribute && node.hasAttribute('data-goall')) {
        e.preventDefault();
        var allTab = document.getElementById('tab-b');
        if (allTab) allTab.click();
        return;
      }
      node = node.parentNode;
    }
  }, true);

  /* ---------- 탭 바가 붙었을 때 아래 선 ---------- */
  if (bar && 'IntersectionObserver' in window) {
    var sentinel = document.createElement('div');
    sentinel.setAttribute('aria-hidden', 'true');
    sentinel.style.cssText = 'height:1px;margin-bottom:-1px';
    bar.parentNode.insertBefore(sentinel, bar);
    new IntersectionObserver(function (rows) {
      bar.classList.toggle('stuck', !rows[0].isIntersecting);
    }, { rootMargin: '-1px 0px 0px 0px' }).observe(sentinel);
  }

  /* 대표 확인용 — 콘솔에서 window.dkShop() 이 기기에 쌓인 탭·클릭 기록을 돌려준다 */
  window.dkShop = function () {
    var rows = [];
    try { rows = JSON.parse(localStorage.getItem('dk-shop-v1') || '[]'); } catch (e) {}
    var out = { utm: UTM, events: rows.length, byTab: {}, bySource: {} };
    rows.forEach(function (r) {
      if (r.k === 'click') {
        var tab = String(r.v || '').split(':')[0];
        out.byTab[tab] = (out.byTab[tab] || 0) + 1;
        if (r.src) out.bySource[r.src] = (out.bySource[r.src] || 0) + 1;
      }
    });
    return out;
  };
})();
"""


def _review_count(details, best_notes, pid):
    """카드에 붙일 상품평 수 — 상세 스펙이나 베스트 메모에 실측값이 있을 때만."""
    note = best_notes.get(pid) if best_notes else None
    if note and note.get("reviews"):
        return note["reviews"]
    d = (details or {}).get(pid)
    if not d:
        return ""
    for row in d.get("specs", []):
        if len(row) == 2 and row[0] in ("후기 수", "상품평", "후기"):
            return str(row[1]).replace("개", "").strip()
    return ""


def _card(p, label, tab_key, details, best_notes, is_new):
    pid = escape(p["id"], quote=True)
    title = escape(p["title"])
    hook = escape(p.get("hook", ""))
    img = escape(p["imgs"][0] if p.get("imgs") else "", quote=True)
    link = escape(p["link"], quote=True)
    flags = []
    if is_new:
        flags.append('<span class="new">신상</span>')
    if p.get("video"):
        flags.append('<span class="reel">릴스</span>')
    if tab_key == "toss":
        flags.append('<span class="toss">토스</span>')
    flag_html = f'<span class="scflag">{"".join(flags)}</span>' if flags else ""
    rev = _review_count(details, best_notes, p["id"])
    rev_html = f'<p class="screv">상품평 <b>{escape(rev)}</b>개</p>' if rev else ""
    cta = "토스에서 보기" if tab_key == "toss" else "쿠팡에서 보기"
    det = ('<button class="sdet" type="button" data-p="%s" aria-label="%s 상세 보기">상세</button>'
           % (pid, title)) if p["id"] in (details or {}) else ""
    return (
        '        <li class="sc%s">\n'
        '          <a class="scph" href="#p=%s" tabindex="-1" aria-hidden="true">'
        '<img src="%s" alt="" width="492" height="492" loading="lazy">%s</a>\n'
        '          <div class="scb">\n'
        '            <p class="sck">%s</p>\n'
        '            <h4 class="scn"><a href="#p=%s">%s</a></h4>\n'
        '            <p class="sch">%s</p>\n'
        '            %s\n'
        '            <div class="scact">\n'
        '              <a class="sbuy" href="%s" target="_blank" rel="sponsored noopener noreferrer" '
        'data-pid="%s" data-ct="%s">%s<i aria-hidden="true">&#8599;</i></a>\n'
        '              %s\n'
        '            </div>\n'
        '          </div>\n'
        '        </li>\n'
    ) % (" toss" if tab_key == "toss" else "", pid, img, flag_html, escape(label), pid, title, hook,
         rev_html, link, pid, tab_key, cta, det)


def _toss_as_product(it):
    """토스 상품을 카드가 읽는 모양으로."""
    return {
        "id": it["id"], "title": it["name"], "hook": it["desc"],
        "imgs": [it["img"]], "link": it["url"], "s": "toss", "video": "",
    }


def render(data, labels, toss_items, details, best_notes, newest_ids=None):
    """(hero_html, shop_html, css, js) — build_bridge.apply_layout 이 끼워 넣는다."""
    by_id = {p["id"]: p for p in data}
    for it in toss_items or []:
        by_id.setdefault(it["id"], _toss_as_product(it))
    newest = set(newest_ids or NEW_IDS)

    hero = f'''<section class="mk-cover shop-hero" id="s-shop-top" aria-labelledby="mk-title">
  <div class="shero">
    <div class="shero-copy">
      <p class="sribbon">2026년 12월 · <b>겨울 편집숍</b></p>
      <h1 id="mk-title">리뷰로 고른 겨울 살림,<br><em>한 번에 담는 {len(data)}가지</em></h1>
      <p class="slead">상품평과 조건을 직접 확인하고 고른 겨울 살림만 담았습니다.
        오늘 필요한 것부터 골라 보세요.</p>
      <div class="scta">
        <a class="p" href="#s-deals">오늘의 특가 보기</a>
        <a class="s" href="#tab-b" data-goall>전체 상품 {len(data)}</a>
      </div>
      <ul class="sbadges">
        <li>상품평 실측</li><li>판매처 조건 확인</li><li>쿠팡 파트너스 고지</li><li>10개 장 · {len(data)}가지</li>
      </ul>
    </div>
    <figure class="sstage"><img src="https://myeongdang-jari.github.io/myeongdangjari/assets/brand/dokkaebi-santa-3d.webp"
      width="480" height="480" alt="도깨비방망이를 든 산타 도깨비" loading="eager" fetchpriority="high"></figure>
  </div>
  <div class="mk-under">
    <details><summary>이번 호 편집일기</summary>
      <p>저녁 설거지를 마치고 애들을 재운 뒤, 불을 끄기 전에 휴대폰으로 하나씩 담아 둔 물건입니다.
      사진은 판매 중인 상품 사진이고, 일기는 꾸며 쓴 이야기예요.</p>
    </details>
    <a href="#s-life">생활 혜택 4가지</a><a href="#s-toss">토스 하루특가 {len(toss_items or [])}가지</a>
    <a href="https://myeongdangjari.com" target="_blank" rel="noopener noreferrer">명당자리 바로가기</a>
  </div>
</section>
'''

    buttons, panels = [], []
    for i, tab in enumerate(TABS):
        if tab["key"] == "toss":
            items = [by_id[it["id"]] for it in (toss_items or []) if it.get("id") in by_id]
            label = "토스 하루특가"
        else:
            items = [by_id[pid] for pid in tab["ids"] if pid in by_id]
            label = tab["label"]
        on = "true" if i == 0 else "false"
        buttons.append(
            f'      <button class="stab" type="button" role="tab" data-shop="{tab["key"]}" '
            f'id="st-{tab["key"]}" aria-controls="sp-{tab["key"]}" aria-selected="{on}" '
            f'tabindex="{0 if i == 0 else -1}">{escape(tab["label"])} <span class="n">{len(items)}</span></button>\n')
        cards = "".join(
            _card(p, "토스 하루특가" if p["s"] == "toss" else labels.get(p["s"], p["s"]),
                  tab["key"], details, best_notes, p["id"] in newest)
            for p in items)
        more_href, more_txt = tab["more"]
        hidden = "" if i == 0 else " hidden"
        panels.append(
            f'    <div class="spanel" id="sp-{tab["key"]}" role="tabpanel" aria-labelledby="st-{tab["key"]}"{hidden}>\n'
            f'      <div class="spanel-head"><h3>{escape(tab["label"])} · {len(items)}가지</h3>'
            f'<p>{escape(tab["desc"])}</p></div>\n'
            f'      <ul class="sgrid">\n{cards}      </ul>\n'
            f'      <p class="smore"><a href="{more_href}">{escape(more_txt)} <span aria-hidden="true">&#8594;</span></a></p>\n'
            f'    </div>\n')

    shop = f'''<section class="shop" id="s-deals" aria-labelledby="h-deals">
  <div class="shop-head">
    <div>
      <p class="sk">Shop</p>
      <h2 id="h-deals">오늘은 무엇을 담으시겠어요</h2>
    </div>
    <p class="shsub">탭을 눌러 갈래별로 골라 보세요. 카드를 누르면 상세가, 버튼을 누르면 판매처가 열립니다.
      사진과 설명은 판매처 표기를 그대로 옮겼습니다.</p>
  </div>
  <div class="stabs" role="tablist" aria-label="쇼핑 갈래">
{''.join(buttons)}  </div>
{''.join(panels)}  <p class="sdisc">{SHOP_DISC}</p>
</section>
'''
    return hero, shop, CSS, JS
