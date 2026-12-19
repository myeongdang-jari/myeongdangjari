#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""쿠팡 브릿지 index.html 빌더 (에디토리얼 셀렉트숍 리디자인 v2)

상품 데이터는 index.html 안의 <script type="application/json" id="d"> 배열 하나가 원본이다.
상품을 추가·수정한 뒤 이 스크립트를 실행하면 카드·번호·태그·검색색인이 모두 그 데이터로
다시 만들어진다. 카드 마크업을 손으로 고치지 말고 이 파일을 고친다.

    python3 tools/build_bridge.py

v2 변경점
- 히어로를 짧게 압축(텍스트 + 사진 1장)해 첫 화면에서 검색·주제 칩·첫 상품이 보이게 함
- 상품 카드를 흰 배경·1px 보더·12px 라운딩·hover elevation + 하단 다크 그린 CTA 버튼으로 재구성
- 탐색 바를 불투명 아이보리 + blur로 정돈(뒤 카드 글자 비침 제거)
- ■ 문자 로고를 창틀 모티프 SVG 심볼로 교체, 차례는 컴팩트 인덱스 바(점프 칩)로 축약
- 상세 모달의 여백·버튼 대비 상향

v2.1 변경점
- `video`(릴스)가 붙은 상품을 히어로 바로 아래 「릴스 띠」(`#s-reels`)로 모아 최상단에 배치.
  띠의 카드는 상세 모달(`#p=...`)로 이어지고, 상품은 자기 장에도 그대로 남는다(총 개수·딥링크 불변).
  띠는 `.chapter`가 아니라서 장 수(8개 장)와 장 앵커에는 영향이 없다.
- 띠의 커버는 `img/reels/{릴스 파일명}.jpg`(영상 2초 지점을 480×560으로 잘라 만든 것)이고,
  커버가 없으면 상품 사진을 쓴다. 릴스 순서는 아래 REEL_ORDER가 정한다.
"""
import hashlib
import html
import json
import pathlib
import re

from market_layout import apply_layout

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"

# 상세페이지 데이터(2026-12-09, 클로드 API 생성 + 실측 대조). id -> {kicker, headline, ...}
# 카드의 「상세 보기」와 상세 모달의 스펙·고르는 기준·장단점·비교표가 이 파일에서 나온다.
DETAILS_PATH = ROOT / "data" / "details.json"
DETAILS = json.loads(DETAILS_PATH.read_text(encoding="utf-8")) if DETAILS_PATH.exists() else {}

# 사이트 FAQ(2026-12-14, 클로드 API 생성). JSON-LD FAQPage 로만 쓰고 화면 문구는 건드리지 않는다.
FAQ_PATH = ROOT / "data" / "faq.json"
FAQ = json.loads(FAQ_PATH.read_text(encoding="utf-8")).get("faq", []) if FAQ_PATH.exists() else []

FTC = ("이 페이지의 쿠팡 상품 링크는 쿠팡 파트너스 활동의 일환으로, "
       "이에 따른 일정액의 수수료를 제공받습니다.")

# 장(章) 메타데이터. 순서가 화면 순서다.
SECTIONS = [
    {
        "slug": "window",
        "no": "01",
        "label": "단열·방한",
        "eyebrow": "1화 · 월요일 아침",
        "title": "커튼이 혼자 흔들렸다",
        "diary": "아침에 애들 방 문을 열었는데 커튼이 혼자 흔들리고 있었어. 창문은 분명히 닫혀 있었는데. "
                 "손을 대 보니 창틀 틈으로 찬 바람이 솔솔 들어와. 보일러를 더 올리기 전에 틈부터 막기로 하고, "
                 "창틀이랑 현관에 붙일 것들을 찾아 뒀어.",
    },
    {
        "slug": "street",
        "no": "02",
        "label": "차량·외출",
        "eyebrow": "2화 · 화요일 등원길",
        "title": "장갑을 껴도 손끝이 시리다",
        "diary": "애들 등원시키고 돌아오면 손이 꽁꽁 얼어 있어. 차 앞유리에는 성에가 하얗게 앉았고, 시동을 걸면 "
                 "안쪽에는 김이 서려. 아침마다 조금씩 늦는 이유가 이거였어. 주머니랑 차에 하나씩 넣어 둘 "
                 "것들을 찾아 뒀어.",
    },
    {
        "slug": "bed",
        "no": "03",
        "label": "난방·이불",
        "eyebrow": "3화 · 수요일 밤",
        "title": "보일러 틀까 말까",
        "diary": "보일러 틀까 말까로 남편이랑 또 실랑이했어. 가스비 고지서가 무서운 건 둘 다 똑같거든. "
                 "그래서 방 전체 말고 이불 속이랑 앉은 자리부터 데우기로 했어. 난방을 켜면 공기가 마르니까 "
                 "가습기도 같이 봐 뒀어.",
    },
    {
        "slug": "soup",
        "no": "04",
        "label": "간식·어묵",
        "eyebrow": "4화 · 목요일 저녁",
        "title": "결국 오늘도 어묵탕",
        "diary": "추운 날 저녁 메뉴가 고민되면 결국 어묵탕이야. 애들도 국물을 좋아해서 냄비가 금방 비어. "
                 "밥 먹고 나면 꼭 간식을 찾으니까, 냉동실에 넣어 둘 호빵이랑 붕어빵도 같이 찾아 뒀어.",
    },
    {
        "slug": "xmas",
        "no": "05",
        "label": "크리스마스",
        "eyebrow": "5화 · 금요일 오후",
        "title": "엄마, 크리스마스 언제 와?",
        "diary": "애들이 크리스마스 언제 오냐고 매일 물어봐. 거실에 큰 트리를 놓으면 둘째가 장식을 다 뜯어 놓을 "
                 "게 뻔해. 그래서 올해는 책상 위에 올려 두는 작은 것들로 찾아 뒀어.",
    },
    {
        "slug": "chores",
        "no": "06",
        "label": "욕실·살림",
        "eyebrow": "6화 · 토요일 낮",
        "title": "미뤄 둔 살림이 한꺼번에",
        "diary": "추우니까 설거지도 욕실 청소도 자꾸 미루게 돼. 주말에 몰아서 하려고 보니 줄눈에 곰팡이가 "
                 "올라와 있었어. 손이 덜 가게 거들어 줄 살림 물건들을 찾아 뒀어.",
    },
    {
        "slug": "wow",
        "no": "07",
        "label": "남편 위시",
        "eyebrow": "7화 · 일요일 밤",
        "title": "남편의 장바구니",
        "diary": "애들을 재우고 나니 남편이 휴대폰을 내밀어. 캠핑 갈 때 쓴다는 팬히터, 가방에 들어간다는 드론, "
                 "거실 벽을 화면으로 쓴다는 프로젝터. 살 건 아니라는데 눈은 진심이야. 구경은 같이 했어.",
    },
    {
        "slug": "resilience",
        "no": "08",
        "label": "재난·비상",
        "eyebrow": "8화 · 비상 대비",
        "title": "뉴스가 무서운 밤에",
        "diary": "애들을 재우고 뉴스를 보다가 남편이 『우리도 뭐라도 사 둘까』 하더라. 큰일이야 있겠냐고 웃으면서도, "
                 "정전되면 집이 깜깜해지고 물이 끊기면 애들 씻길 것도 없으니까. 그날 밤에 조용히 찾아본 것들이야. "
                 "사 두면 몇 해씩 그대로 있는 것들이라, 한 번 갖춰 두면 마음이 놓이는 쪽이야.",
    },
    {
        "slug": "made-in-korea",
        "no": "09",
        "label": "국내 생산",
        "eyebrow": "9화 · 국내 생산",
        "title": "만든 곳이 국내라고 적힌 것들",
        "diary": "밤에 장바구니를 훑다가 문득 원산지 표시를 하나씩 열어 봤어. 그동안은 어디서 만들었는지도 모른 채 담아 둔 게 "
                 "태반이더라. 그래서 만든 곳이 국내로 찍힌 것들만 따로 모아 봤어. 1화에서 고른 문풍지처럼 처음부터 국산이었던 "
                 "물건도 있고, 이번에 새로 찾은 행주·칫솔·양말처럼 매일 손이 가는 것들도 있어. 비싼 것 말고, 사 두면 오래 "
                 "쓰는 것부터.",
    },
    {
        "slug": "gift-xmas",
        "no": "10",
        "label": "크리스마스 선물",
        "eyebrow": "10화 · 선물 고르는 밤",
        "title": "누구에게, 무엇을 줄까",
        "diary": "12월이 되면 애들보다 내가 먼저 선물 목록을 만져. 고등학생 조카, 대학생 사촌, 회사 다니는 동서, "
                 "올해 쉰 살이 된 언니까지. 한 사람씩 떠올리다 보니 나이와 성별로 묶어 두면 훨씬 빨라지더라. "
                 "값이 얼마 안 하는 작은 것부터 제법 나가는 것까지, 선물로 건넸을 때 부담 없고 받는 사람이 바로 쓸 만한 것들로 "
                 "열 가지를 골라 봤어. 가격보다 중요한 건 그 사람이 요즘 어디에 시간을 쓰는지야.",
    },
]

# 휴대폰에서 쿠팡 앱으로 넘어갈 때, 앱이 '고객님을 위한 상품' 목록을 먼저 보여 주는 경우가 있다.
# 쿠팡 파트너스 링크는 앱 딥링크(coupang://mlp → mlsdp, redirect=landing)로 열리며 이 화면은
# 링크 발급 쪽에서 바꿀 수 있는 옵션이 없다(2026-12-01 파트너스 콘솔·단축 URL 실측).
# 그래서 모바일에서만 짧은 안내를 띄워 한 번 더 눌러야 하는 단계를 미리 알려 준다.
MOBILE_TIP = ("휴대폰에서는 쿠팡 앱이 열리며 '고객님을 위한 상품' 목록이 먼저 보일 수 있어요. "
              "그때 <b>'선택한 상품'</b> 표시가 붙은 카드를 한 번 더 눌러 주세요.")

HERO_IMAGES = ["fleece-blanket.jpg", "music-box.jpg", "hoppang.jpg"]
IMG_BASE = "https://myeongdang-jari.github.io/myeongdangjari/img/products/"
BRAND_BASE = "https://myeongdang-jari.github.io/myeongdangjari/assets/brand/"

# 검색엔진(구글·네이버) 기본 신호 — canonical·OG·JSON-LD 가 같은 주소를 가리킨다.
# 사이트 주소는 GitHub Pages 프로젝트 주소이고, robots.txt·sitemap.xml 도 이 아래에 있다.
SITE = "https://myeongdang-jari.github.io/myeongdangjari/"
OG_IMAGE = BRAND_BASE + "og-dokkaebi-1200x630.jpg"
KEYWORDS = ("명당 밤도깨비 시장, 낮도깨비 시장, 도깨비 시장, 크리스마스 선물 추천, "
            "생활 꿀템, 살림 아이템 추천, 주방 살림, 방한 용품, 국내 생산 물건, 추천템")

# 검색엔진 소유 확인 — 구글 Search Console 은 grutree.ri@gmail.com 계정의
# 「https://myeongdang-jari.github.io/myeongdangjari/」(URL 접두어) 속성으로 2026-12-01 등록했다.
# 같은 토큰의 확인용 HTML 파일(google23d46fab98d02e38.html)을 레포 루트에 둔다.
# 네이버 서치어드바이저에서 사이트 등록 뒤 받은 토큰을 아래에 넣으면 메타태그가 자동으로 붙는다.
GOOGLE_SITE_VERIFICATION = "uxYPnlP6lyX91K2KfQuOkB156s3J38ZvKCdAgmtIw5E"
NAVER_SITE_VERIFICATION = ""

# 릴스 띠에 세울 상품 순서(왼쪽부터). 여기 없는 video 상품은 데이터 순서대로 뒤에 붙는다.
REEL_ORDER = [
    "bm-gulgang-muscle-mug",
    "bm-thermal-pot",
    "bm-veg-spinner",
    "bm-silicone-container-s",
    "bm-bathroom-shelf-set",
    "bm-heattech-marunfive",
    "bm-winter-slipper-balcance",
    "bm-mop-sheet-cheongso",
    "bm-homstar-pink",
    "bm-home-sauna",
    "bm-weatherstrip",
    "bm-bubble-wrap",
    "bm-door-curtain",
    "bm-drone",
    "bm-humidifier",
    "bm-partition-heater",
    "bm-premiere-projector",
    "bm-shower-rod-shelf",
    "g1113004226",
    "g1113004403",
    "g1113004411",
    "g1113010939",
    "bm-pure-sunday-dishcloth",
    "bm-medien-toothbrush",
    "bm-sock-maker-49",
]
REEL_COVER_DIR = ROOT / "img" / "reels"

# 생활 큐레이션 띠 — 사는 것 말고 새는 돈을 줄이는 제휴 4가지.
# 링크·코드는 레페리오 파트너 콘솔에서 발급받은 것(2026-12-01).
# 화면에는 소비자가 얻는 혜택만 적고, 파트너가 받는 정산 수수료 금액은 절대 쓰지 않는다.
LIFE_ITEMS = [
    {
        "no": "01", "tag": "구독", "name": "피클플러스",
        "desc": "OTT·음악 구독을 여럿이 나눠 쓰는 공동구매 서비스입니다. 매달 나가는 구독료를 줄이는 쪽.",
        "benefit": "추천 코드를 넣으면 첫 구독 혜택이 붙습니다",
        # 공식 사이트는 2026-12-01 https://pickle.plus 200 확인. 레페리오는 코드만 발급해
        # 별도 추적 링크가 없으므로 공식 주소 + 코드로 안내한다.
        "url": "https://pickle.plus", "cta": "피클플러스 바로가기", "code": "VMIS9ZN9",
        "img": "img/life/life-pickleplus.jpg",
    },
    {
        "no": "02", "tag": "사무실", "name": "패스트파이브",
        "desc": "자리가 필요한 날 쓰는 공유오피스. 계약 전에 지점을 둘러보는 무료 투어부터 해 볼 수 있습니다.",
        "benefit": "공유오피스 무료 투어 신청",
        "url": "https://referio.puzl.co.kr/go/2dAXMD", "cta": "투어 신청하기",
        "img": "img/life/life-fastfive.jpg",
    },
    {
        "no": "03", "tag": "차", "name": "타운카",
        "desc": "안 타는 날의 내 차를 이웃에게 빌려주는 이웃 간 차량공유 서비스입니다.",
        "benefit": "차주로 등록하면 15만원 상당 혜택",
        "url": "https://referio.puzl.co.kr/go/i3VtfQ", "cta": "차주로 등록하기", "code": "9WIE2EW3",
        "img": "img/life/life-towncar.jpg",
    },
    {
        "no": "04", "tag": "매장", "name": "한화비전 키퍼",
        "desc": "매장에 다는 CCTV·보안. 사장님이라면 견적부터 무료 상담으로 받아 볼 수 있습니다.",
        "benefit": "매장 보안 무료 상담",
        "url": "https://referio.puzl.co.kr/go/3AUDPD", "cta": "무료 상담 신청하기",
        "img": "img/life/life-hanwha.jpg",
    },
]

# 첫 화면(탭 1)에 세우는 「요즘 잘 나가는」 쿠팡 링크 카드 4장.
# 상품 정보(제목·사진·링크)는 아래 상품 데이터에서 그대로 가져오고, 여기에는 2026-12-01
# 쿠팡 상품 페이지에서 직접 읽은 상품평 수와 ‘베스트순’ 상단 후기만 적는다. 지어낸 후기 금지.
BEST_IDS = ["bm-toilet-paper", "bm-frozen-hotteok", "bm-water-heating-mat", "bm-pipe-heat-cable"]
BEST_NOTES = {
    "bm-toilet-paper": {
        "reviews": "270,420",
        "review": "“먼지 날림 적고 도톰해 온 가족이 쓰기 좋은 화장지”",
        "point": "촉감 ‘정말 부드러워요’ 73%",
    },
    "bm-frozen-hotteok": {
        "reviews": "14,035",
        "review": "“꿀이 흐르는 쫀득한 꿀호떡”",
        "point": "맛 ‘맛있어요’ 74%",
    },
    "bm-water-heating-mat": {
        "reviews": "11,069",
        "review": "“소음 적고 피부 간지러움 없어 대만족”",
        "point": "온열 ‘후끈후끈해요’ 49%",
    },
    "bm-pipe-heat-cable": {
        "reviews": "1,146",
        "review": "“센서형 자동 작동, 동파 예방에 든든해요”",
        "point": "1,000명 이상 만족",
    },
}
LIFE_DISC = ("이 페이지의 추천 링크·코드를 통해 가입하거나 이용하면 일정 수수료를 제공받습니다. "
             "혜택과 조건은 각 서비스 안내를 확인해 주세요.")

# 토스 하루특가 — 쿠팡 상품과 겹치지 않는 토스쇼핑 특가·BEST 15종.
# 링크는 토스쇼핑 쉐어링크 콘솔(sharelink.toss.im/home)의 「링크 발급」으로 상품별 발급.
# 01~05는 2026-12-09 발급분, 06~15는 2026-12-14 발급분, 16~22는 2026-12-15 발급분(302 목적지 상품 ID 대조 완료).
# 16~22는 2026-12-15, 23~29는 2026-12-16, 30~35는 2026-12-18, 36~44는 2026-12-19 발급분(302 대조). # 36~44는 12-19 홈 화면 하루특가 9건(베베앙 물티슈·고기중독 통삼겹살·소소락 떡국떡·오프라이스 한촌 설렁탕·가락시장521 오징어·베라 무해력 키친타월·맛생각 된장찌개·헬로바이오 효소·센티베르 비듬샴푸)을 그대로 담았다.
# 평점·후기 수는 확인한 날(12-09/12-14/12-15/12-16/12-18/12-19) 홈 화면에서 본 값이고, 가격 숫자는 쓰지 않는다(브릿지 규칙).
TOSS_DISC = ("✱ 이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, "
             "이에 따른 일정액의 수수료를 제공받습니다.")
TOSS_ITEMS = [
    {
        "id": "toss-sparkle-water", "no": "01", "tag": "생수",
        "checked": "2026-12-09",
        "name": "스파클 생수, 무라벨, 500ml 60병",
        "desc": "라벨을 뗀 500ml 생수 60병 묶음입니다.",
        "benefit": "아이 물통에 채우거나 국물 낼 때 자주 트는 크기",
        "rate": "4.9", "reviews": "29,820",
        "url": "https://toss.shopping/_m/3b73GQf",
        "img": "img/toss/toss-sparkle-water.jpg",
    },
    {
        "id": "toss-guwonran-egg", "no": "02", "tag": "계란",
        "checked": "2026-12-09",
        "name": "맛꾼 구운란, 대란, 30구",
        "desc": "껍질을 깨지 않고 바로 먹는 구운 계란 30구입니다.",
        "benefit": "아침에 하나씩 집어 먹기 좋은 한 판",
        "rate": "4.7", "reviews": "19,796",
        "url": "https://toss.shopping/_m/TMZOxnJc",
        "img": "img/toss/toss-guwonran-egg.jpg",
    },
    {
        "id": "toss-pepsi-zero", "no": "03", "tag": "음료",
        "checked": "2026-12-09",
        "name": "롯데칠성 펩시 제로슈거 라임, 245ml 30개",
        "desc": "한 캔에 245ml인 업소용 크기 30개 묶음입니다.",
        "benefit": "냉장고에 넣어 두고 하나씩 꺼내 마시는 캔",
        "rate": "4.8", "reviews": "6,929",
        "url": "https://toss.shopping/_m/bddfiRrl",
        "img": "img/toss/toss-pepsi-zero-245.jpg",
    },
    {
        "id": "toss-gyangchun-kim", "no": "04", "tag": "김",
        "checked": "2026-12-09",
        "name": "3대째 달인 광천김, 4g 40봉",
        "desc": "한 봉에 4g씩, 40봉으로 나뉜 조미김입니다.",
        "benefit": "도시락이나 주먹밥에 한 봉씩 뜯어 쓰는 크기",
        "rate": "4.8", "reviews": "4,822",
        "url": "https://toss.shopping/_m/lywMRQpb",
        "img": "img/toss/toss-gyangchun-kim.jpg",
    },
    {
        "id": "toss-haeru-oat", "no": "05", "tag": "보리음료",
        "checked": "2026-12-09",
        "name": "풀무원 하루귀리 무라벨, 500ml 20개",
        "desc": "귀리로 만든 500ml 보리 음료 20병입니다.",
        "benefit": "아이 간식이나 식사 대신으로 냉장고에 두는 병",
        "rate": "4.7", "reviews": "1,410",
        "url": "https://toss.shopping/_m/z3nE9bK2",
        "img": "img/toss/toss-haeru-oat.jpg",
    },
    {
        "id": "toss-sandeulnaeeum-eggs-60", "no": "06", "tag": "달걀",
        "checked": "2026-12-14",
        "name": "산들내음 산림방사 유정란, 난각번호 1번, 60구",
        "desc": "달걀 60개가 한 박스에 들어 있는 대용량 구성입니다.",
        "benefit": "계란을 자주 쓰는 집에서 넉넉히 두고 쓰기 좋은 양",
        "rate": "4.5", "reviews": "4,138",
        "url": "https://toss.shopping/_m/1QiEZ0ig",
        "img": "img/toss/toss-sandeulnaeeum-eggs-60.jpg",
    },
    {
        "id": "toss-gogung-sesame-oil", "no": "07", "tag": "참기름",
        "checked": "2026-12-14",
        "name": "고궁 통참깨 참기름, 350ml 2개",
        "desc": "병 하나에 350ml가 담겼고, 두 병이 한 구성입니다.",
        "benefit": "무침과 비빔밥에 쓰다가 한 병 남겨 두기 좋은 양",
        "rate": "4.5", "reviews": "1,863",
        "url": "https://toss.shopping/_m/1JtY2n4f",
        "img": "img/toss/toss-gogung-sesame-oil.jpg",
    },
    {
        "id": "toss-jeju-gamgyul-10kg", "no": "08", "tag": "감귤",
        "checked": "2026-12-14",
        "name": "오늘다팜 제주 햇 극조생 효돈감귤, 중대과, 10kg",
        "desc": "중대과 크기 감귤을 10kg 한 단위로 묶은 구성입니다.",
        "benefit": "식구들이 간식으로 나눠 먹기 좋은 넉넉한 양",
        "rate": "4.0", "reviews": "2,078",
        "url": "https://toss.shopping/_m/7HdTr7gg",
        "img": "img/toss/toss-jeju-gamgyul-10kg.jpg",
    },
    {
        "id": "toss-mlekobita-milk-1l", "no": "09", "tag": "우유",
        "checked": "2026-12-14",
        "name": "믈레코비타 아이러브밀크 3.5% 우유, 1L 12개",
        "desc": "1L짜리 우유가 12개, 모두 합쳐 12L 구성입니다.",
        "benefit": "아침 식사나 음료로 자주 마시는 집의 냉장고용",
        "rate": "4.8", "reviews": "2,061",
        "url": "https://toss.shopping/_m/1ZDdXn4z",
        "img": "img/toss/toss-mlekobita-milk-1l.jpg",
    },
    {
        "id": "toss-sariwon-bulgogi-500", "no": "10", "tag": "불고기",
        "checked": "2026-12-14",
        "name": "사리원 소불고기, 500g 2팩",
        "desc": "500g씩 담긴 2팩으로, 합쳐서 1kg 구성입니다.",
        "benefit": "한 팩씩 나눠 두 번의 식사로 차리기 좋은 양",
        "rate": "4.4", "reviews": "5,205",
        "url": "https://toss.shopping/_m/b2TMxy6",
        "img": "img/toss/toss-sariwon-bulgogi-500.jpg",
    },
    {
        "id": "toss-victoria-sparkling-500", "no": "11", "tag": "탄산수",
        "checked": "2026-12-14",
        "name": "더 빅토리아, 플레인, 500ml 20개",
        "desc": "플레인 맛 500ml 병 20개가 한 구성입니다.",
        "benefit": "식탁 옆이나 냉장고에 두고 꺼내 마시기 좋은 병",
        "rate": "4.8", "reviews": "5,152",
        "url": "https://toss.shopping/_m/LKpJIlMd",
        "img": "img/toss/toss-victoria-sparkling-500.jpg",
    },
    {
        "id": "toss-momslab-capsule-detergent", "no": "12", "tag": "세탁",
        "checked": "2026-12-14",
        "name": "맘스럽 아토워시 프렌치 라벤더 캡슐세제, 8g 200개입",
        "desc": "한 알 8g짜리 캡슐이 파우치 한 개에 200개 들어 있습니다.",
        "benefit": "빨래할 때마다 한 알씩 넣어 쓰는 크기",
        "rate": "4.7", "reviews": "28,948",
        "url": "https://toss.shopping/_m/7WQ7c3K1",
        "img": "img/toss/toss-momslab-capsule-detergent.jpg",
    },
    {
        "id": "toss-bluna-wipes-100", "no": "13", "tag": "물티슈",
        "checked": "2026-12-14",
        "name": "블루나 본 물티슈 퓨어 캡형, 100매 10팩",
        "desc": "한 팩에 100매, 10팩이 한 박스로 묶여 있습니다.",
        "benefit": "집 곳곳에 한 팩씩 두고 번갈아 꺼내 쓰기 좋은 양",
        "rate": "4.3", "reviews": "4,288",
        "url": "https://toss.shopping/_m/5q3Tau3f",
        "img": "img/toss/toss-bluna-wipes-100.jpg",
    },
    {
        "id": "toss-merhent-car-deodorizer", "no": "14", "tag": "차량용",
        "checked": "2026-12-14",
        "name": "메르헨트 차량용 고체탈취제, 프레쉬 린넨, 250g 2개",
        "desc": "개당 250g, 고체 형태로 2개가 한 묶음입니다.",
        "benefit": "차 안 냄새가 신경 쓰일 때 하나씩 나눠 두는 구성",
        "rate": "4.6", "reviews": "1,623",
        "url": "https://toss.shopping/_m/pMCi8d0f",
        "img": "img/toss/toss-merhent-car-deodorizer.jpg",
    },
    {
        "id": "toss-raomet-patch-legend", "no": "15", "tag": "패치",
        "checked": "2026-12-14",
        "name": "라오메뜨 전설의패치 레전드, 준대형, 40매",
        "desc": "준대형 크기 패치 40장이 한 개 단위로 들어 있습니다.",
        "benefit": "한 번 사 두고 여러 번 나눠 붙여 쓰기 좋은 장수",
        "rate": "4.4", "reviews": "13,362",
        "url": "https://toss.shopping/_m/ZRlM6tOd",
        "img": "img/toss/toss-raomet-patch-legend.jpg",
    },
    {
        "id": "toss-heomandu-mandu-set", "no": "16", "tag": "만두",
        "checked": "2026-12-15",
        "name": "허만두 잎새만두, 알찬고기 1.4kg + 알찬김치 1.4kg, 1세트",
        "desc": "고기 만두와 김치 만두를 1.4kg씩 한 봉에 담아 묶은 세트입니다.",
        "benefit": "맛이 다른 두 봉을 번갈아 꺼내 먹기 좋은 구성",
        "rate": "4.4", "reviews": "10,153",
        "url": "https://toss.shopping/_m/TLTzOW2y",
        "img": "img/toss/toss-heomandu-mandu-set.jpg",
    },
    {
        "id": "toss-hollys-americano-mini", "no": "17", "tag": "커피",
        "checked": "2026-12-15",
        "name": "할리스 시그니처 아메리카노 미니, 마일드, 0.9g 100개입 2개",
        "desc": "한 봉에 0.9g씩 든 미니 스틱 커피가 100개입 두 상자로 옵니다.",
        "benefit": "물만 부으면 되는 아메리카노를 한동안 쌓아 두는 양",
        "rate": "4.8", "reviews": "8,643",
        "url": "https://toss.shopping/_m/BAZwjUA6",
        "img": "img/toss/toss-hollys-americano-mini.jpg",
    },
    {
        "id": "toss-chungwoo-chocopie-chaltteok", "no": "18", "tag": "간식",
        "checked": "2026-12-15",
        "name": "청우 초코파이 찰떡, 860g 1박스",
        "desc": "찰떡을 넣은 초코파이가 860g 한 박스에 들어 있습니다.",
        "benefit": "아이 간식이나 출출할 때 하나씩 꺼내 먹는 크기",
        "rate": "4.6", "reviews": "5,518",
        "url": "https://toss.shopping/_m/xSKidYE6",
        "img": "img/toss/toss-chungwoo-chocopie-chaltteok.jpg",
    },
    {
        "id": "toss-jeonghwa-gamgyul-10kg", "no": "19", "tag": "감귤",
        "checked": "2026-12-15",
        "name": "정화네농원 효돈농장 극조생 감귤, 중대과, 10kg",
        "desc": "제주 효돈농장에서 나온 극조생 감귤을 중대과로 10kg 담았습니다.",
        "benefit": "식구들이 간식으로 집어 먹기 좋은 한 상자",
        "rate": "4.2", "reviews": "1,798",
        "url": "https://toss.shopping/_m/Zca8MjYc",
        "img": "img/toss/toss-jeonghwa-gamgyul-10kg.jpg",
    },
    {
        "id": "toss-kkuliguma-chickpea", "no": "20", "tag": "견과",
        "checked": "2026-12-15",
        "name": "꿀이구마 맛병아리콩, 20g 20개입 2개",
        "desc": "20g씩 소분된 병아리콩이 20개입 두 봉으로 옵니다.",
        "benefit": "가방에 한 봉 넣어 두고 출출할 때 집어 먹는 크기",
        "rate": "4.8", "reviews": "1,260",
        "url": "https://toss.shopping/_m/xVcPFflp",
        "img": "img/toss/toss-kkuliguma-chickpea.jpg",
    },
    {
        "id": "toss-ozland-tofu-snack", "no": "21", "tag": "과자",
        "checked": "2026-12-15",
        "name": "오즈랜드 두부과자, 40g 12개",
        "desc": "40g씩 낱봉에 든 두부과자가 12개 한 묶음입니다.",
        "benefit": "하나씩 뜯어 아이 간식으로 나눠 주기 좋은 양",
        "rate": "4.5", "reviews": "2,762",
        "url": "https://toss.shopping/_m/ZBUE9FH1",
        "img": "img/toss/toss-ozland-tofu-snack.jpg",
    },
    {
        "id": "toss-anseong-goshihikari-rice-10kg", "no": "22", "tag": "쌀",
        "checked": "2026-12-15",
        "name": "안성마춤농협 고시히카리쌀, 특등급, 10kg",
        "desc": "특등급 고시히카리쌀을 10kg 한 포대로 담았습니다.",
        "benefit": "쌀을 자주 사러 나가지 않고 두고 쓰기 좋은 포대",
        "rate": "4.7", "reviews": "1,845",
        "url": "https://toss.shopping/_m/jpSuqiX7",
        "img": "img/toss/toss-anseong-goshihikari-rice-10kg.jpg",
    },
    {
        "id": "toss-hanip-samgyeopsal-500g-4", "no": "23", "tag": "삼겹살",
        "checked": "2026-12-16",
        "name": "한입 삼겹살, 500g, 4개",
        "desc": "한입 크기로 나온 삼겹살을 500g씩 4개로 담았습니다.",
        "benefit": "한 번에 쓸 양을 500g씩 나눠 두기 좋은 구성",
        "rate": "4.4", "reviews": "7,607",
        "url": "https://toss.shopping/_m/tuZafvya",
        "img": "img/toss/toss-hanip-samgyeopsal-500g-4.jpg",
    },
    {
        "id": "toss-vera-4zero-classic-30roll-2", "no": "24", "tag": "화장지",
        "checked": "2026-12-16",
        "name": "베라 무해력 4ZERO 클래식, 3겹, 30롤, 25m, 2팩",
        "desc": "3겹 30롤 두 팩으로 묶인 화장지입니다.",
        "benefit": "롤 하나가 25m라 화장지 다 쓸 때까지 버티는 양",
        "rate": "4.7", "reviews": "12,827",
        "url": "https://toss.shopping/_m/fwRMS6Og",
        "img": "img/toss/toss-vera-4zero-classic-30roll-2.jpg",
    },
    {
        "id": "toss-hueplus-eye-massager-cordzero-el1", "no": "25", "tag": "눈마사지기",
        "checked": "2026-12-16",
        "name": "휴플러스 무선 온열 눈 마사지기, CORDZERO-EL1, 화이트, 1개",
        "desc": "무선으로 쓰는 온열 눈 마사지기입니다.",
        "benefit": "선 없이 쓰는 안경형이라 앉아서도 누워서도 씁니다",
        "rate": "4.6", "reviews": "1,548",
        "url": "https://toss.shopping/_m/hSPKuz1f",
        "img": "img/toss/toss-hueplus-eye-massager-cordzero-el1.jpg",
    },
    {
        "id": "toss-sosorak-dakgangjeong-set", "no": "26", "tag": "닭강정",
        "checked": "2026-12-16",
        "name": "소소락 순살 닭강정, 양념 500g 1개 + 마늘간장 500g 1개, 1세트",
        "desc": "순살 닭강정 두 가지 맛을 500g씩 묶은 세트입니다.",
        "benefit": "맛 두 가지를 한 번에 두고 골라 먹는 구성",
        "rate": "4.6", "reviews": "992",
        "url": "https://toss.shopping/_m/LJuOvizm",
        "img": "img/toss/toss-sosorak-dakgangjeong-set.jpg",
    },
    {
        "id": "toss-hollys-decaf-americano-450ml-24", "no": "27", "tag": "커피",
        "checked": "2026-12-16",
        "name": "할리스 디카페인 아메리카노, 450ml, 24개",
        "desc": "카페인을 뺀 아메리카노 450ml를 24개 담았습니다.",
        "benefit": "큰 병에 담긴 디카페인 커피를 한 박스로 두는 구성",
        "rate": "4.8", "reviews": "593",
        "url": "https://toss.shopping/_m/ttf1vLi6",
        "img": "img/toss/toss-hollys-decaf-americano-450ml-24.jpg",
    },
    {
        "id": "toss-benebedding-heating-blanket-ss", "no": "28", "tag": "차렵이불",
        "checked": "2026-12-16",
        "name": "베네베딩 극세사 발열 리버서블 차렵이불, 다크그레이, SS, 1개",
        "desc": "극세사 발열 차렵이불 한 장입니다. 앞뒤로 쓸 수 있는 리버서블형입니다.",
        "benefit": "겨울에 이불 한 장을 더할 때 고르는 SS 크기",
        "rate": "4.6", "reviews": "529",
        "url": "https://toss.shopping/_m/7DpZsuMx",
        "img": "img/toss/toss-benebedding-heating-blanket-ss.jpg",
    },
    {
        "id": "toss-jayedak-chicken-breast-30pack", "no": "29", "tag": "닭가슴살",
        "checked": "2026-12-16",
        "name": "제이닭 통 닭가슴살 3종, 100g, 30팩",
        "desc": "닭가슴살 세 가지 맛을 100g씩 30팩으로 담았습니다.",
        "benefit": "한 끼에 한 팩씩 뜯어 쓰는 소분 구성",
        "rate": "4.8", "reviews": "788",
        "url": "https://toss.shopping/_m/N863e1ym",
        "img": "img/toss/toss-jayedak-chicken-breast-30pack.jpg",
    },

    {
        "id": "toss-chefchoice-tteokgalbi-2kg", "no": "30", "tag": "떡갈비",
        "checked": "2026-12-18",
        "name": "셰프초이스 육즙가득 도톰도톰 떡갈비, 2kg, 1개",
        "desc": "도톰한 떡갈비가 2kg 한 개 단위로 담겨 있습니다.",
        "benefit": "한 봉을 냉동실에 두고 필요할 때 꺼내 굽는 양",
        "rate": "4.8", "reviews": "8,019",
        "url": "https://toss.shopping/_m/nRJzNGuu",
        "img": "img/toss/toss-chefchoice-tteokgalbi-2kg.jpg",
    },
    {
        "id": "toss-nongshim-shinramyun-120g-20", "no": "31", "tag": "라면",
        "checked": "2026-12-18",
        "name": "농심 신라면, 120g, 20개",
        "desc": "매운맛으로 익숙한 신라면 120g이 20개 묶음입니다.",
        "benefit": "한 묶음 사 두고 필요할 때 하나씩 끓이는 구성",
        "rate": "4.8", "reviews": "16,305",
        "url": "https://toss.shopping/_m/9SFb1XPl",
        "img": "img/toss/toss-nongshim-shinramyun-120g-20.jpg",
    },
    {
        "id": "toss-merhent-cleansing-foam-230ml-4", "no": "32", "tag": "클렌징폼",
        "checked": "2026-12-18",
        "name": "메르헨트 마이크로 미셀라 딥 클렌징폼, 230ml, 4개",
        "desc": "230ml 클렌징폼 네 개가 한 묶음으로 옵니다.",
        "benefit": "세면대에 두고 한 통 다 쓰기 전에 여분을 챙겨 두는 양",
        "rate": "4.6", "reviews": "2,405",
        "url": "https://toss.shopping/_m/5WExuXN1",
        "img": "img/toss/toss-merhent-cleansing-foam-230ml-4.jpg",
    },
    {
        "id": "toss-oegatjip-galbitang-650g-4", "no": "33", "tag": "갈비탕",
        "checked": "2026-12-18",
        "name": "외갓집 소갈비탕, 650g, 4팩",
        "desc": "소갈비탕 650g이 네 팩으로 담겨 있습니다.",
        "benefit": "한 팩씩 데워 저녁 국물 메뉴로 내기 좋은 구성",
        "rate": "4.4", "reviews": "4,553",
        "url": "https://toss.shopping/_m/Zkrq7B1x",
        "img": "img/toss/toss-oegatjip-galbitang-650g-4.jpg",
    },
    {
        "id": "toss-sum-wipes-63gsm-70x10", "no": "34", "tag": "물티슈",
        "checked": "2026-12-18",
        "name": "숨 시그니처 물티슈, 63gsm, 70매, 10팩",
        "desc": "63gsm 물티슈 70매가 10팩으로 옵니다.",
        "benefit": "집 곳곳에 한 팩씩 놓고 닦아 쓰기 좋은 양",
        "rate": "4.7", "reviews": "5,436",
        "url": "https://toss.shopping/_m/5Yodoyko",
        "img": "img/toss/toss-sum-wipes-63gsm-70x10.jpg",
    },
    {
        "id": "toss-matkkun-quail-egg-jangjorim-1kg-2", "no": "35", "tag": "반찬",
        "checked": "2026-12-18",
        "name": "맛꾼 메추리알 장조림, 1kg, 2개",
        "desc": "메추리알 장조림이 1kg씩 두 통으로 옵니다.",
        "benefit": "밥상에 한 접시 덜어 내고 남은 건 냉장고에 두는 반찬",
        "rate": "4.6", "reviews": "16,805",
        "url": "https://toss.shopping/_m/BDSql50s",
        "img": "img/toss/toss-matkkun-quail-egg-jangjorim-1kg-2.jpg",
    },

    {
        "id": "toss-bebebang-signature-wipes-100x10", "no": "36", "tag": "물티슈",
        "checked": "2026-12-19",
        "name": "베베앙 시그니처 물티슈 캡형, 100매, 10팩",
        "desc": "뚜껑이 달린 캡형 물티슈 100매가 열 팩으로 옵니다.",
        "benefit": "집과 차에 한 팩씩 나눠 두고 닦아 쓰기 좋은 양",
        "rate": "4.8", "reviews": "20,208",
        "url": "https://toss.shopping/_m/9smA1d0x",
        "img": "img/toss/toss-bebebang-signature-wipes-100x10.jpg",
    },
    {
        "id": "toss-gogijungdok-samgyeopsal-2kg", "no": "37", "tag": "삼겹살",
        "checked": "2026-12-19",
        "name": "고기중독 통삼겹살, 2kg, 1개",
        "desc": "통삼겹살 2kg이 한 덩어리로 옵니다.",
        "benefit": "구워 먹거나 수육으로 삶아 나눠 먹기 좋은 한 덩이",
        "rate": "4.4", "reviews": "4,281",
        "url": "https://toss.shopping/_m/LqQkotLl",
        "img": "img/toss/toss-gogijungdok-samgyeopsal-2kg.jpg",
    },
    {
        "id": "toss-sosorak-tteokguk-tteok-1kg-3", "no": "38", "tag": "떡국떡",
        "checked": "2026-12-19",
        "name": "소소락 우리쌀 일반미 쌀떡국떡, 1kg, 3개",
        "desc": "우리쌀로 만든 쌀떡국떡 1kg이 세 봉으로 옵니다.",
        "benefit": "냉동실에 한 봉씩 두고 떡국이나 떡볶이에 꺼내 쓰는 양",
        "rate": "4.5", "reviews": "6,428",
        "url": "https://toss.shopping/_m/nYTQUxvu",
        "img": "img/toss/toss-sosorak-tteokguk-tteok-1kg-3.jpg",
    },
    {
        "id": "toss-offprice-hanchon-seolleongtang-500x5", "no": "39", "tag": "설렁탕",
        "checked": "2026-12-19",
        "name": "오프라이스 한촌 사골 양지고기 설렁탕, 500g, 5개",
        "desc": "사골 국물에 양지고기를 담은 설렁탕이 500g씩 다섯 팩으로 옵니다.",
        "benefit": "한 팩씩 데워 밥 말아 먹기 좋은 저녁 국물",
        "rate": "4.6", "reviews": "7,002",
        "url": "https://toss.shopping/_m/LO1vHox",
        "img": "img/toss/toss-offprice-hanchon-seolleongtang-500x5.jpg",
    },
    {
        "id": "toss-garak521-grilled-squid-200g", "no": "40", "tag": "오징어",
        "checked": "2026-12-19",
        "name": "가락시장521 전기구이 몸통 오징어, 200g, 1개",
        "desc": "전기로 구운 몸통 오징어 200g이 한 봉으로 옵니다.",
        "benefit": "간식으로 꺼내 먹거나 밥반찬으로 두기 좋은 구이 오징어",
        "rate": "4.5", "reviews": "3,826",
        "url": "https://toss.shopping/_m/53bxFoh9",
        "img": "img/toss/toss-garak521-grilled-squid-200g.jpg",
    },
    {
        "id": "toss-vera-4zero-kitchen-towel-100x9", "no": "41", "tag": "키친타월",
        "checked": "2026-12-19",
        "name": "베라 무해력 4ZERO 뽑아쓰는 키친타월, 3겹, 100매, 9팩",
        "desc": "3겹 뽑아쓰는 키친타월 100매가 아홉 팩으로 옵니다.",
        "benefit": "주방에 한 팩 두고 다 쓰면 갈아 끼우는 양",
        "rate": "4.7", "reviews": "1,629",
        "url": "https://toss.shopping/_m/NQXC2lwk",
        "img": "img/toss/toss-vera-4zero-kitchen-towel-100x9.jpg",
    },
    {
        "id": "toss-mat-saenggak-doenjang-jjigae-600x5", "no": "42", "tag": "된장찌개",
        "checked": "2026-12-19",
        "name": "맛생각 시골 전통 된장찌개, 600g, 5개",
        "desc": "시골 전통 방식으로 만든 된장찌개가 600g씩 다섯 팩으로 옵니다.",
        "benefit": "냄비에 한 팩 부어 끓이기 좋은 한 끼 국물",
        "rate": "4.7", "reviews": "9,481",
        "url": "https://toss.shopping/_m/bNB4Ingt",
        "img": "img/toss/toss-mat-saenggak-doenjang-jjigae-600x5.jpg",
    },
    {
        "id": "toss-hellobio-premium-enzyme-kamut-30x12", "no": "43", "tag": "효소",
        "checked": "2026-12-19",
        "name": "헬로바이오 프리미엄 효소 with 카무트 브랜드 밀, 3g, 30포, 12박스",
        "desc": "3g짜리 효소 포가 30포씩 열두 상자로 옵니다.",
        "benefit": "한 포씩 챙겨 먹는 한 상자 분량",
        "rate": "4.5", "reviews": "767",
        "url": "https://toss.shopping/_m/DELo6Wh4",
        "img": "img/toss/toss-hellobio-premium-enzyme-kamut-30x12.jpg",
    },
    {
        "id": "toss-sentiber-dandruff-shampoo-1000ml-2", "no": "44", "tag": "샴푸",
        "checked": "2026-12-19",
        "name": "센티베르 탈모증상완화 비듬샴푸, 약산성, 두피 쿨링, 정수리냄새, 1000ml, 1+1 구성, 총 2개",
        "desc": "약산성 비듬샴푸 1000ml가 1+1 구성으로 두 개 옵니다.",
        "benefit": "욕실에 한 병 두고 오래 쓰는 큰 용량",
        "rate": "4.6", "reviews": "733",
        "url": "https://toss.shopping/_m/5efU1nwp",
        "img": "img/toss/toss-sentiber-dandruff-shampoo-1000ml-2.jpg",
    },
]

# 창틀 네 칸 모티프 — 헤더·푸터 로고 심볼
MARK = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">'
        '<rect x="2.1" y="2.1" width="15.8" height="15.8" rx="3" stroke="currentColor" stroke-width="1.4"/>'
        '<path d="M10 2.1v15.8M2.1 10h15.8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'
        '</svg>')

# 히어로 «뚝딱 도깨비» — 3D 산타 도깨비(assets/brand/dokkaebi-santa-3d.webp, 480×480 투명 WebP).
# .dkimg가 둥실 뜨고(dkFloat), 방망이 끝에서 반짝이(.sp)가 톡 터지며, 말풍선(.dksay)이 "뚝딱!" 하고 뜬다.
# 사진을 그대로 얹으면 크림 배경 사각형이 보이므로 배경을 투명하게 따서 배너 위에 세웠다.
# 움직임은 CSS @keyframes(build_bridge.py 상단 스타일), prefers-reduced-motion에서는 전부 멈춘다.
DOKKAEBI = ('<img class="dkimg" src="' + BRAND_BASE + 'dokkaebi-santa-3d.webp" '
            'alt="" width="480" height="480" decoding="async" aria-hidden="true">'
            '<span class="sp sp1" aria-hidden="true"></span>'
            '<span class="sp sp2" aria-hidden="true"></span>'
            '<span class="sp sp3" aria-hidden="true"></span>')

HEAD = """<!DOCTYPE html>
<html lang="ko">
<!-- 이 파일은 tools/build_bridge.py 가 만든다. 상품을 추가·수정할 때는 파일 아래쪽
     상품 데이터 배열(script id="d" 의 JSON)에 항목을 넣고 `python3 tools/build_bridge.py` 를
     실행한다. 카드·번호·태그·검색색인이 모두 그 데이터로 다시 만들어진다. -->
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{keywords}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="명당자리">
{verification}
<link rel="canonical" href="{site}">
<link rel="icon" type="image/png" sizes="32x32" href="{brand}favicon-32.png">
<link rel="icon" type="image/png" sizes="180x180" href="{brand}favicon-180.png">
<link rel="icon" type="image/png" sizes="192x192" href="{brand}favicon-192.png">
<link rel="icon" type="image/png" sizes="512x512" href="{brand}favicon-512.png">
<link rel="apple-touch-icon" href="{brand}apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="명당 밤도깨비 시장">
<meta property="og:locale" content="ko_KR">
<meta property="og:url" content="{site}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimg}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="명당 밤도깨비 시장 — 뚝딱 도깨비와 크리스마스 선물·생활 꿀템">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{ogimg}">
<meta name="theme-color" content="#FAF7F0">
{jsonld}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;500;700&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<style>
:root{
  /* 명당 도깨비 시장 — 환한 크림 종이 + 먹빛 글자 + 딥그린·황동 포인트 */
  --paper:#FAF7F0; --paper-2:#F4EEE1; --card:#FFFFFF; --img-bg:#EFE8DA;
  --ink:#1E1E1C; --body:#3E3C36; --sub:#736E63;
  --forest:#2C5A43; --forest-2:#3C7658;
  --gold:#8A6420; --gold-2:#B8862F;
  --line:#E8E1D3; --line-2:#DCD2BE;
  --on-gold:#FFFDF7;
  --serif:"Noto Serif KR","Nanum Myeongjo",AppleMyungjo,Batang,"Times New Roman",serif;
  --sans:Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;
  --w:1180px; --pad:clamp(16px,4.6vw,32px); --hh:56px; --tabh:44px;
  --ease:cubic-bezier(.2,.65,.25,1);
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{background:
  radial-gradient(1200px 520px at 50% -6%, rgba(184,134,47,.08), transparent 62%),
  radial-gradient(900px 460px at 92% 6%, rgba(74,122,96,.075), transparent 60%),
  var(--paper);
  color:var(--body);font-family:var(--sans);line-height:1.65;
  -webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:anywhere}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%;height:auto}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
:focus-visible{outline:2px solid var(--forest);outline-offset:3px}
::selection{background:rgba(184,134,47,.24);color:var(--ink)}
.sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:-9999px;top:0;z-index:99;background:var(--forest);color:var(--on-gold);padding:10px 16px;font-size:13px}
.skip:focus{left:8px;top:8px}

/* 상단 공정위 고지 */
.ftc{background:#EFE7D6;color:#6F6455;font-size:10.5px;line-height:1.5;letter-spacing:.01em;
  text-align:center;padding:7px var(--pad);word-break:keep-all;border-bottom:1px solid var(--line)}

/* 헤더 */
.site{position:sticky;top:0;z-index:40;background:rgba(250,247,240,.93);
  backdrop-filter:saturate(150%) blur(14px);-webkit-backdrop-filter:saturate(150%) blur(14px);
  border-bottom:1px solid var(--line)}
.site .in{max-width:var(--w);margin:0 auto;padding:0 var(--pad);height:var(--hh);
  display:flex;align-items:center;gap:14px}
.brand{display:inline-flex;align-items:center;gap:9px;color:var(--ink);white-space:nowrap}
.brand .mk{display:inline-flex;align-items:center;justify-content:center;color:var(--forest);flex:none}
.brand .bt{font-family:var(--serif);font-size:18px;font-weight:700;letter-spacing:-.025em}
.site .right{margin-left:auto;display:flex;align-items:center;gap:14px;font-size:11px;
  color:var(--sub);letter-spacing:.05em;white-space:nowrap}
.site .right b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
.site .right .sep{width:1px;height:11px;background:var(--line-2);display:inline-block}
@media(max-width:600px){.site .right .vol{display:none}.brand .bt{font-size:16.5px}}

/* 탭 — 첫 화면은 히어로·릴스·혜택만. 102종 전체는 둘째 탭으로 접어 둔다 */
.tabs{position:sticky;top:var(--hh);z-index:36;background:rgba(250,247,240,.95);
  backdrop-filter:saturate(150%) blur(12px);-webkit-backdrop-filter:saturate(150%) blur(12px);
  border-bottom:1px solid var(--line)}
.tabs .tin{max-width:var(--w);margin:0 auto;padding:0 var(--pad);display:flex;align-items:stretch;gap:2px}
.tab{position:relative;display:inline-flex;align-items:center;gap:7px;height:var(--tabh);padding:0 13px;
  font-size:12.5px;font-weight:600;letter-spacing:-.01em;color:var(--sub);white-space:nowrap;
  transition:color .15s}
.tab:hover{color:var(--ink)}
.tab[aria-selected=true]{color:var(--ink)}
.tab[aria-selected=true]::after{content:"";position:absolute;left:8px;right:8px;bottom:0;height:2px;
  border-radius:2px;background:var(--forest)}
.tab .tn{font-size:9.5px;font-weight:700;color:var(--gold);font-variant-numeric:tabular-nums;
  padding:1px 6px;border-radius:99px;background:rgba(184,134,47,.12)}
.pane[hidden]{display:none}
/* 모바일에서만 보이는 쿠팡 앱 안내 */
.mtip{display:none}
@media(max-width:640px){
  .mtip{display:block;margin:0;padding:9px var(--pad);font-size:11.5px;line-height:1.6;color:#5A5446;
    background:#FFF9EC;border-bottom:1px solid #E8E1D3;word-break:keep-all}
  .mtip b{color:#1E1E1C;font-weight:700}
}
.trust{font-size:12.5px;line-height:1.7;color:#55524A;margin-top:9px;max-width:35em}
.trust::before{content:"";display:inline-block;width:5px;height:5px;border-radius:50%;
  background:var(--gold-2);margin-right:7px;vertical-align:2px}
@media(max-width:640px){
  :root{--tabh:42px}
  .tab{padding:0 10px;font-size:12px;gap:5px}
  .trust{font-size:12px;line-height:1.65;margin-top:8px}
}

/* 히어로 (압축) */
.hero{max-width:var(--w);margin:0 auto;padding:clamp(16px,2.1vw,26px) var(--pad) 0}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.16fr) minmax(0,.84fr);
  gap:clamp(20px,3vw,40px);align-items:center}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:11px;font-weight:600;
  letter-spacing:.18em;color:var(--gold);text-transform:uppercase}
.eyebrow::before{content:"";width:16px;height:1px;background:var(--line-2);flex:none}
.hero h1{font-family:var(--serif);font-weight:700;font-size:clamp(25px,3.1vw,40px);line-height:1.18;
  letter-spacing:-.035em;color:var(--ink);margin-top:8px}
.stand{font-size:13.5px;line-height:1.72;color:var(--body);margin-top:9px;max-width:35em}
.hero-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-top:11px;
  font-size:11.5px;color:var(--sub);letter-spacing:.03em}
.hero-meta b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
.hero-meta .d{width:3px;height:3px;background:var(--line-2);border-radius:50%}
.disc{font-size:10.5px;color:var(--sub);line-height:1.6;margin-top:8px;letter-spacing:.01em}
.hero-life{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.hero-life a{display:inline-flex;align-items:center;gap:7px;flex-wrap:wrap;padding:6px 13px 6px 11px;
  border:1px solid rgba(184,134,47,.42);border-radius:99px;background:rgba(184,134,47,.08);
  font-size:11.5px;color:var(--gold);letter-spacing:.01em;
  transition:background .15s,border-color .15s}
.hero-life a:hover{background:rgba(184,134,47,.17);border-color:var(--gold-2)}
.hero-life a span{color:var(--ink);font-weight:600}
.hero-life a i{font-style:normal;font-size:11px;opacity:.8}
.hero-life a.mdjp{background:#FFFFFF;border-color:var(--line-2);color:var(--body)}
.hero-life a.mdjp:hover{border-color:var(--gold-2);color:var(--ink);background:#FFFDF7}
.hero-life a.mdjp b{color:var(--gold);font-weight:700}
.hero-media{display:grid;grid-template-columns:1fr;gap:8px}
.hero-media figure{margin:0;min-width:0}
.hero-media img{width:100%;object-fit:cover;background:var(--img-bg);border:1px solid var(--line)}
.hero-media .hm-main img{aspect-ratio:16/9;max-height:208px;border-radius:12px}
.hero-media .hm-thumb{display:none}
.hero-media figcaption{grid-column:1/-1;font-size:10px;color:var(--sub);letter-spacing:.02em;margin-top:2px}
@media(max-width:860px){
  .hero-grid{grid-template-columns:1fr;gap:16px}
  .hero h1{margin-top:7px}
  .stand{font-size:13px;line-height:1.7;margin-top:8px}
  .hero-meta{margin-top:10px;font-size:11px}
  .disc{margin-top:6px}
  .hero-media{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
  .hero-media .hm-main{grid-column:auto;grid-row:auto;display:block}
  .hero-media .hm-thumb{display:block}
  .hero-media .hm-main img,.hero-media .hm-thumb img{aspect-ratio:1;border-radius:9px}
  .hero-media figcaption{display:none}
}
/* 폰에서는 히어로 사진을 접어 검색·카드가 첫 화면에 들어오게 한다 */
@media(max-width:640px){
  .hero{padding-top:14px}
  .hero-media{display:none}
  .hero-meta{display:none}
  .stand{font-size:12.8px;line-height:1.68}
  .hero-life{margin-top:9px}
  .hero-life a{font-size:11px;padding:5px 11px 5px 9px;gap:6px}  .chapter{padding-top:18px}
  .chead{gap:10px;margin-bottom:13px}
  .diary{display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
  .chapter + .chapter{padding-top:22px;margin-top:26px}
}

/* 차례 — 컴팩트 인덱스 바 */
.toc{max-width:var(--w);margin:clamp(14px,1.8vw,20px) auto 0;padding:0 var(--pad)}
.toc h2{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.toc ol{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 clamp(12px,2vw,26px);
  border-top:1px solid var(--line)}
.toc a{display:flex;align-items:center;gap:9px;padding:6px 2px;border-bottom:1px solid var(--line);
  min-width:0;font-size:12.5px;transition:color .15s}
.toc a:hover .t{color:var(--forest);text-decoration:underline;text-underline-offset:3px}
.toc .n{font-family:var(--serif);font-size:11px;font-weight:500;letter-spacing:.08em;color:var(--gold);
  flex:none;font-variant-numeric:tabular-nums}
.toc .t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
  color:var(--ink);font-weight:500;letter-spacing:-.01em}
.toc .t em{display:none}
.toc .c{font-size:10.5px;color:var(--sub);flex:none;font-variant-numeric:tabular-nums}
@media(max-width:860px){
  .toc{margin-top:14px}
  .toc ol{display:flex;gap:6px;border-top:0;overflow-x:auto;scrollbar-width:none;-ms-overflow-style:none;
    margin:0 calc(var(--pad) * -1);padding:0 var(--pad)}
  .toc ol::-webkit-scrollbar{display:none}
  .toc a{border:1px solid var(--line-2);border-radius:99px;padding:0 11px;height:30px;flex:none;gap:6px}
  .toc a:hover{border-color:var(--forest)}
  .toc .t{display:none}
  .toc .c{padding-left:5px;border-left:1px solid var(--line-2);line-height:1}
}

/* 릴스 띠 — 히어로 바로 아래, 영상으로 본 상품을 맨 앞에 */
.reels{max-width:var(--w);margin:clamp(18px,2.6vw,30px) auto 0;padding:0 var(--pad)}
.reels[hidden]{display:none}
.rtop{border-top:1px solid var(--line-2);padding-top:12px}
.rtop .rh{display:flex;align-items:flex-end;justify-content:space-between;gap:14px 24px}
.rtop h2{font-family:var(--serif);font-weight:700;font-size:clamp(19px,2.2vw,26px);line-height:1.3;
  letter-spacing:-.03em;color:var(--ink);margin-top:7px}
.rtop .rsub{font-size:12.5px;line-height:1.65;color:var(--sub);max-width:24em;text-align:right;flex:none}
.rail{list-style:none;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));
  gap:clamp(10px,1.4vw,16px);margin-top:clamp(12px,1.7vw,18px)}
.rail li{min-width:0}
.rl{display:block;min-width:0}
.rlph{position:relative;display:block;aspect-ratio:480/560;border-radius:10px;overflow:hidden;
  background:#E7DFCF;border:1px solid var(--line)}
.rlph img{width:100%;height:100%;object-fit:cover;transition:transform .5s var(--ease)}
.rl:hover .rlph img{transform:scale(1.035)}
.rl .play{position:absolute;left:50%;top:50%;width:36px;height:36px;margin:-18px 0 0 -18px;
  display:flex;align-items:center;justify-content:center;border-radius:50%;
  background:rgba(255,253,247,.92);color:var(--forest);box-shadow:0 2px 10px rgba(70,54,24,.3)}
.rl .play::before{content:"";width:0;height:0;border-left:9px solid currentColor;
  border-top:6px solid transparent;border-bottom:6px solid transparent;margin-left:3px}
.rlmeta{display:block;margin-top:8px;font-size:10px;letter-spacing:.07em;color:var(--sub);
  font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rlmeta b{color:var(--gold);font-weight:700}
.rlt{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:3px;
  font-size:12px;font-weight:600;line-height:1.45;letter-spacing:-.015em;color:var(--ink)}
.rl:hover .rlt{text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--line-2)}
.rl.flash .rlph{box-shadow:0 0 0 2px var(--forest)}
@media(max-width:900px){
  .rtop .rh{display:block}
  .rtop .rsub{text-align:left;margin-top:6px;max-width:34em}
  .rail{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;
    -ms-overflow-style:none;margin:12px calc(var(--pad) * -1) 0;padding:0 var(--pad) 2px}
  .rail::-webkit-scrollbar{display:none}
  .rail li{flex:0 0 150px;scroll-snap-align:start}
}
@media(max-width:640px){
  .reels{margin-top:14px}
  .rtop{padding-top:10px}
  .rtop h2{font-size:clamp(18px,5.2vw,22px);margin-top:6px}
  .rtop .rsub{font-size:11.8px;line-height:1.6}
  .rail li{flex:0 0 142px}
  .rlph{border-radius:9px}
  .rl .play{width:32px;height:32px;margin:-16px 0 0 -16px}
  .rlmeta{margin-top:7px;font-size:9.5px}
  .rlt{font-size:11.5px}
}

/* 생활 큐레이션 — 밝은 크림 패널. 사는 것 말고 새는 돈을 줄이는 제휴 4가지 */
.life{max-width:var(--w);margin:clamp(18px,2.4vw,28px) auto 0;padding:0 var(--pad);
  scroll-margin-top:calc(var(--hh) + var(--tabh) + 14px)}
.life[hidden]{display:none}
.life .lin{background:#F3EDDD;color:#241F17;border-radius:16px;border:1px solid #E3D8BF;
  padding:clamp(16px,2.2vw,24px) clamp(14px,2.2vw,24px) clamp(12px,1.8vw,16px);
  box-shadow:0 18px 40px -34px rgba(80,64,30,.45)}
.lhead{display:flex;align-items:flex-end;justify-content:space-between;gap:12px 26px}
.leyebrow{display:inline-flex;align-items:center;gap:8px;font-size:10px;font-weight:700;
  letter-spacing:.18em;color:#A97F34}
.leyebrow::before{content:"";width:16px;height:1px;background:#D8C7A4;flex:none}
.lhead h2{font-family:var(--serif);font-weight:700;font-size:clamp(18px,2.1vw,24px);line-height:1.35;
  letter-spacing:-.03em;color:#221D15;margin-top:6px}
.lsub{font-size:12px;line-height:1.65;color:#6F6555;max-width:27em;text-align:right;flex:none}
.lgrid{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
  gap:clamp(8px,1.1vw,12px);margin-top:clamp(12px,1.7vw,16px)}
.lc{display:flex;flex-direction:column;min-width:0;background:#FFFCF4;
  border:1px solid #E6DBC4;border-radius:12px;padding:12px 12px 11px}
.lph{display:block;aspect-ratio:16/10;border-radius:9px;overflow:hidden;background:#E7DDC9;
  margin:-2px 0 11px;border:1px solid rgba(36,31,23,.06)}
.lph img{width:100%;height:100%;object-fit:cover;transition:transform .5s var(--ease)}
.lc:hover .lph img{transform:scale(1.035)}
.lm{display:flex;align-items:center;gap:7px;font-size:9.5px;letter-spacing:.1em;color:#A9803C;
  font-weight:700;font-variant-numeric:tabular-nums}
.lm .lt{padding:2px 7px;border-radius:99px;background:#F1E8D6;color:#7A6537;font-weight:600;letter-spacing:.04em}
.lc h3{font-family:var(--serif);font-size:16px;font-weight:700;letter-spacing:-.02em;color:#1F1A12;margin-top:8px}
.ld{font-size:11.5px;line-height:1.6;color:#6E6555;margin-top:5px;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.lb{display:flex;align-items:flex-start;gap:6px;margin-top:9px;font-size:11px;line-height:1.45;
  font-weight:600;color:#46613C}
.lb::before{content:"";width:5px;height:5px;border-radius:50%;background:#7C9868;flex:none;margin-top:5px}
.lact{margin-top:auto;padding-top:10px}
.lgo{display:flex;align-items:center;justify-content:center;gap:6px;height:34px;border-radius:8px;
  background:#2C5A43;color:#FFFDF7;font-size:11.5px;font-weight:600;letter-spacing:.01em;
  transition:background .16s}
.lgo:hover{background:#3C7658}
.lgo i{font-style:normal;font-size:10px;opacity:.75}
.lcopy{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;height:34px;
  margin-top:6px;padding:0 4px 0 10px;border-radius:8px;background:#2C5A43;color:#FFFDF7;
  font-size:10px;letter-spacing:.06em;transition:background .16s}
.lcopy:first-child{margin-top:0}
.lcopy:hover{background:#3C7658}
.lcopy code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;letter-spacing:.08em}
.lcopy .lct{padding:3px 7px;border-radius:6px;background:rgba(251,246,234,.14);font-size:9.5px}
.ldisc{margin:0 0 13px;font-size:10px;line-height:1.6;color:#6F6553;letter-spacing:.01em}
@media(max-width:900px){.lgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:860px){.lhead{display:block}.lsub{text-align:left;margin-top:6px;max-width:34em}}
@media(max-width:640px){
  .life{margin-top:14px}
  .life .lin{border-radius:14px;padding:14px 12px 10px}
  .lhead h2{font-size:clamp(17px,4.9vw,20px);margin-top:5px}
  .lsub{font-size:11.3px;line-height:1.6}
  .lgrid{gap:8px;margin-top:11px}
  .lc{padding:10px 10px 9px;border-radius:11px}
  .lph{margin:-1px 0 8px;border-radius:8px}
  .lc h3{font-size:14.5px;margin-top:7px}
  .ld{font-size:11px}
  .lb{font-size:10px;margin-top:8px}
  .lact{padding-top:9px}
  .lgo,.lcopy{height:32px;font-size:11px}
  .lcopy code{font-size:10.5px}
  .ldisc{font-size:9.6px;margin-bottom:11px}
}

/* 토스 하루특가 — 생활 큐레이션 패널을 그대로 쓰고 색·격자만 토스 블루 계열로 바꾼다 */
.toss .lin{background:#F1F6FC;border-color:#D7E3F3;box-shadow:0 18px 40px -34px rgba(30,70,120,.40)}
.toss .leyebrow{color:#2E6BC4}
.toss .leyebrow::before{background:#BFD3EC}
.toss .lhead h2{color:#1E2A38}
.toss .lsub{color:#5B6B7C}
.toss .ldisc{color:#5F6E7E}
.toss .lgrid{grid-template-columns:repeat(5,minmax(0,1fr))}
.toss .lc{background:#FFFFFF;border-color:#DFE8F3}
.toss .lm{color:#2E6BC4}
.toss .lm .lt{background:#E6EFFA;color:#2A5E9E}
.toss .lc h3{font-size:14.5px;line-height:1.45;letter-spacing:-.01em}
.toss .lph{aspect-ratio:1/1;background:#FFFFFF;border-color:rgba(33,43,54,.07)}
.toss .lph img{object-fit:contain}
.toss .lc:hover .lph img{transform:scale(1.02)}
.toss .lb{color:#2E5F97}
.toss .lb::before{background:#5B93D8}
.toss .lgo{background:#3182F6}
.toss .lgo:hover{background:#1B64DA}
.trate{display:flex;align-items:center;gap:6px;margin-top:8px;font-size:10.5px;color:#6B7A8B;
  font-variant-numeric:tabular-nums}
.trate b{color:#1F2A37;font-weight:700}
.trate .d{width:3px;height:3px;border-radius:50%;background:#C4CFDB;flex:none}
.tnote{margin:11px 0 0;font-size:10px;line-height:1.6;color:#6F7C8A}
@media(max-width:1120px){.toss .lgrid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:900px){.toss .lgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){
  .toss .lin{border-radius:14px;padding:14px 12px 10px}
  .toss .lc h3{font-size:13.5px}
  .trate{font-size:10px}
  .tnote{font-size:9.6px}
}

/* 요즘 잘 나가는 쿠팡 베스트 — 첫 화면에서 바로 상품 페이지로 나가는 링크 카드 4장 */
.best{max-width:var(--w);margin:clamp(18px,2.6vw,30px) auto 0;padding:0 var(--pad);
  scroll-margin-top:calc(var(--hh) + var(--tabh) + 14px)}
.best[hidden]{display:none}
.bhead{display:flex;align-items:flex-end;justify-content:space-between;gap:12px 24px;
  border-top:1px solid var(--line-2);padding-top:12px}
.beyebrow{display:inline-flex;align-items:center;gap:8px;font-size:10.5px;font-weight:700;
  letter-spacing:.16em;color:var(--gold)}
.beyebrow::before{content:"";width:16px;height:1px;background:var(--line-2);flex:none}
.bhead h2{font-family:var(--serif);font-weight:700;font-size:clamp(18px,2.2vw,25px);line-height:1.32;
  letter-spacing:-.03em;color:var(--ink);margin-top:7px}
.bsub{font-size:12px;line-height:1.65;color:var(--sub);max-width:26em;text-align:right;flex:none}
.bgrid{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
  gap:clamp(8px,1.2vw,14px);margin-top:clamp(12px,1.7vw,16px)}
.bc{min-width:0;display:flex}
.bca{display:flex;flex-direction:column;flex:1;background:var(--card);border:1px solid var(--line);
  border-radius:12px;overflow:hidden;box-shadow:0 10px 24px -24px rgba(70,54,24,.55);
  transition:transform .2s var(--ease),border-color .2s var(--ease),box-shadow .2s var(--ease)}
.bca:hover{transform:translateY(-2px);border-color:#CFC4AB;box-shadow:0 18px 32px -24px rgba(70,54,24,.6)}
.bimg{position:relative;display:block;aspect-ratio:16/11;background:var(--img-bg);overflow:hidden}
.bimg img{width:100%;height:100%;object-fit:cover;transition:transform .45s var(--ease)}
.bca:hover .bimg img{transform:scale(1.03)}
.brank{position:absolute;left:8px;top:8px;padding:2px 7px;border-radius:99px;
  background:rgba(30,30,28,.78);border:1px solid rgba(255,253,247,.4);color:#F7E4BE;
  font-size:9.5px;font-weight:700;letter-spacing:.1em;font-variant-numeric:tabular-nums}
.bbody{display:flex;flex-direction:column;flex:1;min-width:0;padding:10px 11px 11px}
.bname{font-size:12.5px;font-weight:600;line-height:1.45;letter-spacing:-.015em;color:var(--ink);
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.brev{margin-top:6px;font-size:11px;line-height:1.55;color:#56534A;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.brev b{color:var(--gold);font-weight:700;letter-spacing:.02em;margin-right:5px}
.bmeta{display:flex;align-items:center;flex-wrap:wrap;gap:3px 7px;margin-top:7px;margin-bottom:8px;font-size:10px;
  color:var(--sub);letter-spacing:.01em}
.bmeta b{color:var(--body);font-weight:600;font-variant-numeric:tabular-nums}
.bmeta .d{width:2px;height:2px;border-radius:50%;background:var(--line-2);flex:none}
.bgo{margin-top:auto;display:flex;align-items:center;justify-content:space-between;gap:6px;
  padding-top:9px;margin-bottom:0;border-top:1px solid var(--line);
  font-size:11px;font-weight:600;color:var(--forest)}
.bgo i{font-style:normal;font-size:10px;opacity:.8}
.bnote{margin-top:10px;font-size:9.8px;line-height:1.6;color:var(--sub);letter-spacing:.01em}
@media(max-width:900px){
  .bhead{display:block}
  .bsub{text-align:left;margin-top:6px;max-width:34em}
}
@media(max-width:640px){
  .best{margin-top:16px}
  .bhead{padding-top:10px}
  .bhead h2{font-size:clamp(17px,4.9vw,20px);margin-top:6px}
  .bsub{font-size:11.3px;line-height:1.6}
  .bgrid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:11px}
  .bimg{aspect-ratio:16/12}
  .bbody{padding:8px 9px 9px}
  .bname{font-size:11.8px}
  .brev{font-size:10.3px;margin-top:5px}
  .bmeta{font-size:9.5px;margin-top:6px}
  .bgo{font-size:10.5px;padding-top:7px}
  .bnote{font-size:9.2px}
}

/* 명당자리 바로가기 — 살림 장바구니는 여기서, 이사 갈 자리는 명당자리에서 */
.mdj{max-width:var(--w);margin:clamp(16px,2.2vw,24px) auto 0;padding:0 var(--pad)}
.mdja{display:flex;align-items:center;gap:12px;padding:11px 14px;border-radius:14px;
  border:1px solid rgba(184,134,47,.32);
  background:linear-gradient(100deg,rgba(184,134,47,.12),rgba(184,134,47,.04) 62%,rgba(255,255,255,.65));
  transition:border-color .15s,background .15s}
.mdja:hover{border-color:var(--gold-2);background:linear-gradient(100deg,rgba(184,134,47,.19),rgba(184,134,47,.07))}
.mdjlogo{width:46px;height:46px;border-radius:11px;flex:none;background:#FFFFFF;
  border:1px solid var(--line);box-shadow:0 6px 14px -10px rgba(70,54,24,.5)}
.mdjt{display:flex;flex-direction:column;gap:2px;min-width:0}
.mdjt b{font-family:var(--serif);font-size:14.5px;font-weight:700;letter-spacing:-.02em;color:var(--ink)}
.mdjt span{font-size:11.5px;line-height:1.5;color:var(--body);letter-spacing:-.005em}
.mdjgo{margin-left:auto;display:inline-flex;align-items:center;gap:6px;flex:none;
  font-size:11.5px;font-weight:600;color:var(--forest);white-space:nowrap}
.mdjgo i{font-style:normal;font-size:10px;opacity:.8}
@media(max-width:640px){
  .mdj{margin-top:14px}
  .mdja{gap:10px;padding:10px 11px;border-radius:12px}
  .mdjlogo{width:40px;height:40px;border-radius:9px}
  .mdjt b{font-size:13.5px}
  .mdjt span{font-size:10.6px}
  .mdjgo{font-size:10.5px;gap:4px}
}

/* 첫 화면 맨 아래 — 전체 상품 탭으로 넘기는 버튼 */
.moreall{max-width:var(--w);margin:clamp(18px,2.4vw,26px) auto 0;padding:0 var(--pad)}
.moreall button{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;height:52px;
  border:1px solid var(--line-2);border-radius:12px;background:#FFFFFF;
  font-size:13.5px;font-weight:600;color:var(--ink);letter-spacing:-.01em;
  transition:background .15s,border-color .15s}
.moreall button:hover{background:#FFFCF2;border-color:var(--gold-2)}
.moreall .ar{font-style:normal;color:var(--forest);font-size:12px}
.moreall small{display:block;margin-top:8px;text-align:center;font-size:10.5px;color:var(--sub)}
@media(max-width:640px){.moreall button{height:46px;font-size:12.5px;border-radius:10px}.moreall small{font-size:9.6px}}

/* 탐색 바 — 스크롤 시 뒤 글자가 비치지 않게 종이색으로 불투명하게 깐다(blur는 보조) */
.tools{position:sticky;top:calc(var(--hh) + var(--tabh));z-index:30;background:var(--paper);
  backdrop-filter:saturate(150%) blur(8px);-webkit-backdrop-filter:saturate(150%) blur(8px);
  border-bottom:1px solid var(--line);margin-top:clamp(12px,1.7vw,18px);
  box-shadow:0 16px 20px -24px rgba(70,54,24,.45)}
.tools .in{max-width:var(--w);margin:0 auto;padding:10px var(--pad) 9px;display:flex;flex-direction:column;gap:8px}
.searchrow{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.search{position:relative;flex:1;min-width:0;max-width:520px}
.search .ic{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:var(--sub);pointer-events:none}
.search input{width:100%;height:40px;padding:0 44px 0 40px;background:#FFFFFF;color:var(--ink);
  border:1px solid var(--line-2);border-radius:10px;font:inherit;font-size:13.5px;letter-spacing:-.01em;
  appearance:none;-webkit-appearance:none;transition:border-color .15s,box-shadow .15s}
.search input::-webkit-search-cancel-button{display:none}
.search input::placeholder{color:#9A9285}
.search input:focus{outline:none;border-color:var(--forest);box-shadow:0 0 0 3px rgba(44,90,67,.14)}
.search .clr{position:absolute;right:8px;top:50%;transform:translateY(-50%);width:26px;height:26px;
  display:none;align-items:center;justify-content:center;border-radius:50%;color:var(--sub)}
.search .clr:hover{background:var(--paper);color:var(--ink)}
.search.has .clr{display:flex}
.rs{margin-left:auto;font-size:11.5px;color:var(--sub);letter-spacing:.03em;white-space:nowrap}
.rs b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
.chips{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;-ms-overflow-style:none;
  margin:0 calc(var(--pad) * -1);padding:1px var(--pad) 2px}
.chips::-webkit-scrollbar{display:none}
.chip{flex:none;display:inline-flex;align-items:center;gap:5px;height:31px;padding:0 12px;
  border:1px solid var(--line-2);border-radius:99px;font-size:12px;color:var(--body);
  background:#FFFFFF;white-space:nowrap;
  transition:background .15s,color .15s,border-color .15s}
.chip:hover{border-color:var(--gold-2);color:var(--ink);background:#F6F1E5}
.chip[aria-pressed=true]{background:var(--forest);border-color:var(--forest);color:var(--on-gold)}
.chip .cn{font-size:10px;opacity:.6;font-variant-numeric:tabular-nums}
@media(max-width:640px){.searchrow{gap:8px}.search{max-width:none}.rs{font-size:11px;letter-spacing:0}}

/* 장 */
.chapters{max-width:var(--w);margin:0 auto;padding:0 var(--pad)}
.chapter{padding:clamp(20px,2.6vw,30px) 0 0;scroll-margin-top:calc(var(--hh) + var(--tabh) + 106px)}
.chapter[hidden]{display:none}
.chapter + .chapter{border-top:1px solid var(--line);margin-top:clamp(30px,4vw,48px);padding-top:clamp(26px,3.4vw,40px)}
.chead{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.84fr);
  gap:clamp(16px,3vw,44px);align-items:start;margin-bottom:clamp(14px,2vw,22px)}
.chline{display:flex;align-items:center;gap:10px}
.chn{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;flex:none;
  border:1px solid var(--line-2);border-radius:8px;font-family:var(--serif);font-size:13px;font-weight:500;
  letter-spacing:.02em;color:var(--gold);font-variant-numeric:tabular-nums}
.chlabel{font-size:10.5px;letter-spacing:.14em;color:var(--sub);font-weight:600}
.chead h2{font-family:var(--serif);font-weight:700;font-size:clamp(21px,2.5vw,31px);line-height:1.3;
  letter-spacing:-.028em;color:var(--ink);margin-top:10px}
.diary{font-family:var(--serif);font-size:14px;line-height:1.9;color:#5A574E;
  border-left:1px solid var(--line-2);padding-left:clamp(12px,1.8vw,18px)}
.chcount{display:inline-block;margin-top:9px;font-size:10.5px;letter-spacing:.1em;color:var(--sub);
  font-variant-numeric:tabular-nums}

/* 카드 그리드 */
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:24px 20px}
.card{display:flex;flex-direction:column;min-width:0;background:var(--card);
  border:1px solid var(--line);border-radius:12px;padding:8px;
  box-shadow:0 10px 24px -25px rgba(70,54,24,.5);
  transition:box-shadow .22s var(--ease),transform .22s var(--ease),border-color .22s var(--ease)}
.card[hidden]{display:none!important}
.card:hover{transform:translateY(-2px);border-color:#CFC4AB;
  box-shadow:0 20px 34px -26px rgba(70,54,24,.55),0 2px 6px -4px rgba(70,54,24,.22)}
.card .ph{display:block;background:var(--img-bg);border-radius:9px;overflow:hidden;aspect-ratio:1}
.card .ph img{width:100%;height:100%;object-fit:cover;transition:transform .45s var(--ease)}
.card:hover .ph img{transform:scale(1.03)}
.cbody{display:flex;flex-direction:column;flex:1;padding:11px 4px 3px}
.card .meta{display:flex;align-items:center;gap:8px;font-size:10px;letter-spacing:.07em;color:var(--sub)}
.card .no{color:var(--gold);font-weight:700;letter-spacing:.1em;font-variant-numeric:tabular-nums;white-space:nowrap}
.card .tag{padding-left:8px;border-left:1px solid var(--line-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .tag.reel{display:inline-flex;align-items:center;gap:4px;margin-left:2px;padding:2px 7px;border:0;
  border-radius:99px;background:var(--forest);color:var(--on-gold);font-weight:600;letter-spacing:.02em}
.card .tag.reel::before{content:"";width:0;height:0;border-left:4px solid currentColor;
  border-top:3px solid transparent;border-bottom:3px solid transparent}
.card .name{font-size:13.5px;font-weight:600;line-height:1.45;letter-spacing:-.015em;color:var(--ink);
  margin-top:7px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
  min-height:calc(2 * 1.45em)}
.card .name a:hover{text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--line-2)}
.card .why{font-size:12px;line-height:1.55;color:var(--sub);margin-top:4px;margin-bottom:11px;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card .buy{margin-top:auto;display:flex;align-items:center;justify-content:center;gap:7px;
  height:38px;border-radius:8px;background:var(--forest);color:var(--on-gold);
  font-size:12.5px;font-weight:600;letter-spacing:.01em;
  transition:background .18s,box-shadow .18s}
.card .buy:hover{background:var(--forest-2);box-shadow:0 8px 16px -10px rgba(0,0,0,.6)}
.card .buy .ar{font-size:10px;opacity:.7}
.card.flash .ph{box-shadow:0 0 0 2px var(--forest)}
@media(max-width:1024px){.grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:22px 18px}}
@media(max-width:860px){
  .grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 14px}
  .chead{grid-template-columns:1fr;gap:12px;align-items:start}
  .diary{font-size:13px;line-height:1.8}
  .chead h2{font-size:clamp(19px,4.6vw,24px);margin-top:9px}
  .chn{width:28px;height:28px;font-size:12px;border-radius:7px}
  .chcount{margin-top:7px}
}
@media(max-width:640px){
  .grid{gap:18px 12px}
  .card{padding:6px;border-radius:11px}
  .card .ph{border-radius:8px}
  .cbody{padding:9px 2px 1px}
  .card .name{font-size:12.8px;-webkit-line-clamp:3;min-height:calc(3 * 1.45em)}
  .card .why{font-size:11.5px;margin-bottom:9px}
  .card .buy{height:35px;font-size:11.5px;gap:5px;border-radius:7px}
}

/* 빈 결과 */
.empty{display:none;padding:64px 0 40px;text-align:center}
.empty.on{display:block}
.empty p{font-family:var(--serif);font-size:17px;color:var(--ink)}
.empty small{display:block;margin-top:8px;font-size:12.5px;color:var(--sub)}
.empty button{margin-top:18px;border:1px solid var(--forest);color:var(--forest);padding:10px 20px;
  border-radius:99px;font-size:12.5px}
.empty button:hover{background:var(--forest);color:var(--on-gold)}

/* 푸터 */
.foot{background:#F2ECE0;color:#5F5B51;margin-top:clamp(48px,6vw,76px);padding:clamp(34px,4.4vw,52px) var(--pad);
  border-top:1px solid var(--line)}
.foot .in{max-width:var(--w);margin:0 auto;display:grid;grid-template-columns:minmax(0,1fr) auto;
  gap:20px 40px;align-items:end}
.foot .fb{display:inline-flex;align-items:center;gap:9px;font-family:var(--serif);font-size:20px;
  font-weight:700;letter-spacing:-.02em;color:var(--ink)}
.foot .fb .mk{display:inline-flex;color:var(--forest)}
.foot p{font-size:10.5px;line-height:1.85;color:#6B6659;margin-top:11px;max-width:56em}
.foot .sig{font-size:10px;letter-spacing:.14em;color:#8A8478;text-align:right;line-height:1.9}
@media(max-width:700px){.foot .in{grid-template-columns:1fr}.foot .sig{text-align:left}}

/* 상세 */
.dv{position:fixed;inset:0;z-index:60;background:var(--paper);overflow-y:auto;
  -webkit-overflow-scrolling:touch;overscroll-behavior:contain}
.dv[hidden]{display:none!important}
.dvi{max-width:820px;margin:0 auto;min-height:100%;display:flex;flex-direction:column;padding:0 var(--pad)}
.dtop{position:sticky;top:0;z-index:3;display:flex;align-items:center;gap:12px;height:56px;
  margin:0 calc(var(--pad) * -1);padding:0 calc(var(--pad) - 6px);
  background:rgba(250,247,240,.96);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
  border-bottom:1px solid var(--line)}
.dtop button{width:40px;height:40px;display:flex;align-items:center;justify-content:center;
  border-radius:50%;color:var(--ink);transition:background .15s}
.dtop button:hover{background:#F2ECE0}
.dtop .lb{font-size:11px;letter-spacing:.08em;color:var(--sub);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dtop .lb b{color:var(--ink);font-weight:600}
.dbody{padding:clamp(14px,2.4vw,22px) 0 86px;flex:1}
/* 릴스 플레이어 */
.reelbox{margin:0 0 14px;background:#E7DFCF;border:1px solid var(--line);border-radius:14px;overflow:hidden}
.reelbox[hidden]{display:none}
.reelbox video{display:block;width:100%;max-height:min(62vh,560px);background:#E7DFCF}
.reelmeta{display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:8px 12px;font-size:11px;color:#5F5B51;background:#F6F0E3}
.reelmeta b{font-weight:600;color:#1E1E1C;letter-spacing:.04em}
.reelmeta a{color:#3E3C36;border-bottom:1px solid rgba(30,30,28,.25);padding-bottom:1px}
.gal{display:flex;overflow-x:auto;gap:8px;scroll-snap-type:x mandatory;scrollbar-width:none;
  background:var(--img-bg);border:1px solid var(--line);border-radius:14px;
  justify-content:center;align-items:center;max-height:min(46vh,400px)}
.gal::-webkit-scrollbar{display:none}
.gal img{flex:none;width:auto;height:auto;max-width:100%;max-height:min(46vh,400px);
  object-fit:contain;scroll-snap-align:center;margin:0 auto}
.ds{display:inline-flex;align-items:center;gap:6px;margin-top:20px;padding:4px 10px;border-radius:99px;
  background:#F3EEE1;border:1px solid var(--line-2);font-size:10.5px;letter-spacing:.1em;
  color:var(--forest);font-weight:600;transition:background .15s}
.ds:hover{background:#EAE2D2}
.dbody h1{font-family:var(--serif);font-weight:700;font-size:clamp(20px,2.8vw,28px);line-height:1.38;
  letter-spacing:-.025em;color:var(--ink);margin-top:12px}
.lead{font-size:14.5px;line-height:1.8;color:var(--body);margin-top:10px}
.reason{margin-top:24px;background:var(--paper-2);border:1px solid var(--line);border-radius:12px;
  padding:2px 16px 6px}
.reason h2,.dbody h2{font-size:10.5px;letter-spacing:.16em;color:var(--sub);font-weight:600;margin:16px 0 2px}
.dbody ul{list-style:none}
.dbody li{position:relative;padding:11px 0 11px 15px;font-size:13.5px;line-height:1.8;color:var(--body);
  border-bottom:1px solid var(--line)}
.dbody li:last-child{border-bottom:0}
.dbody li::before{content:"";position:absolute;left:1px;top:20px;width:4px;height:4px;border-radius:50%;
  background:var(--forest-2)}
.note{font-size:11px;line-height:1.8;color:var(--sub);margin-top:22px;padding:14px 16px;
  background:#F4EEE1;border-radius:10px}
.rel{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px 12px;margin-top:10px}
.rc{min-width:0;display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;
  padding:6px;transition:box-shadow .2s var(--ease),transform .2s var(--ease)}
.rc:hover{transform:translateY(-2px);box-shadow:0 12px 24px -16px rgba(0,0,0,.7)}
.rc img{aspect-ratio:1;object-fit:cover;background:var(--img-bg);border-radius:7px}
.rc span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
  font-size:11px;line-height:1.45;color:var(--body);margin-top:6px;padding:0 2px}
.rc:hover span{color:var(--forest)}
.morelink{display:inline-block;margin-top:16px;font-size:11.5px;letter-spacing:.02em;color:var(--gold);
  border-bottom:1px solid rgba(138,100,32,.3);padding-bottom:2px}
.morelink:hover{border-color:var(--gold);color:var(--gold)}
.cta{position:sticky;bottom:0;display:flex;gap:9px;margin:0 calc(var(--pad) * -1);
  padding:11px var(--pad) calc(11px + env(safe-area-inset-bottom));
  background:rgba(255,253,247,.97);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
  border-top:1px solid var(--line)}
.btn{flex:1;display:flex;align-items:center;justify-content:center;gap:7px;height:52px;border-radius:10px;
  font-size:14.5px;font-weight:600;letter-spacing:.01em;color:var(--on-gold);background:var(--forest);
  box-shadow:0 12px 22px -14px rgba(0,0,0,.8);transition:background .16s,box-shadow .16s}
.btn:hover{background:var(--forest-2)}
.btn .ar{font-size:12px;opacity:.75}
.btn.nv{background:#03c75a;color:#06301c;box-shadow:0 10px 20px -14px rgba(3,199,90,.8)}
.btn.nv:hover{background:#02b351}
/* 밝은 종이 위 사진 — 라운드 + 은은한 보더로 뜨지 않게 */
.card .ph{border:1px solid rgba(70,54,24,.07)}
.rlph{border-color:rgba(70,54,24,.09)}
.hero-media img{border-color:rgba(70,54,24,.1)}

/* ── 뚝딱 도깨비 — 히어로 배너 안에서 방망이를 휘두르는 캐릭터 ─────────────── */
.dkb{display:flex;align-items:center;gap:13px;margin-top:13px;padding:7px 15px 7px 6px;
  border:1px dashed #DCC79B;border-radius:15px;
  background:linear-gradient(102deg,#FFF9EC 0%,#FDF5E6 55%,#F9F0DC 100%)}
.dkc{position:relative;flex:none;width:96px;height:96px}
.dkimg{display:block;width:100%;height:100%;object-fit:contain;transform-origin:50% 88%;
  animation:dkFloat 3.4s ease-in-out infinite;filter:drop-shadow(0 2px 3px rgba(110,74,40,.16))}
.dksay{position:absolute;right:-9px;top:0;padding:2px 8px 3px;border-radius:99px;
  background:#B8402F;color:#FFF6E8;font-size:10.5px;font-weight:800;letter-spacing:.02em;
  box-shadow:0 6px 12px -8px rgba(120,40,30,.75);
  transform-origin:50% 100%;animation:dkSay 2.6s ease-out infinite}
.dksay::after{content:"";position:absolute;left:8px;bottom:-2.5px;width:6px;height:6px;
  background:#B8402F;transform:rotate(45deg)}
.dkbt{min-width:0}
.dkbk{display:inline-flex;align-items:center;gap:6px;font-size:9.5px;font-weight:700;
  letter-spacing:.13em;color:var(--gold)}
.dkbk::before{content:"";width:14px;height:1px;background:#D8C7A4;flex:none}
.dkbd{margin-top:2px;font-size:11.8px;line-height:1.62;color:#4E483C;letter-spacing:-.005em}
.dkbd b{color:#1E1E1C;font-weight:700;font-variant-numeric:tabular-nums}
.dkbd em{font-style:normal;font-weight:700;color:#A9382B}
/* 방망이 끝에서 톡 터지는 반짝이 — 별 모양은 clip-path로 그린다 */
.sp{position:absolute;left:6%;top:6%;width:13px;height:13px;background:#E8B44A;
  clip-path:polygon(50% 0,61% 39%,100% 50%,61% 61%,50% 100%,39% 61%,0 50%,39% 39%);
  opacity:0;pointer-events:none;animation:dkSpark 2.6s ease-out infinite}
.sp2{left:29%;top:1%;width:9px;height:9px;background:#8FB6C9;animation-delay:.9s}
.sp3{left:-1%;top:33%;width:9px;height:9px;animation-delay:1.8s}
@keyframes dkFloat{0%,100%{transform:translateY(1.5px) rotate(-1.4deg)}
  50%{transform:translateY(-4.5px) rotate(1.4deg)}}
@keyframes dkSpark{0%,40%{opacity:0;transform:scale(.35)}47%{opacity:1;transform:scale(1.12)}
  60%{opacity:.85;transform:scale(.95)}76%,100%{opacity:0;transform:scale(.4)}}
@keyframes dkSay{0%,34%{opacity:0;transform:scale(.72) translateY(3px)}
  44%{opacity:1;transform:scale(1.06) translateY(0)}50%{transform:scale(1)}
  70%{opacity:1}86%,100%{opacity:0;transform:scale(.94) translateY(-2px)}}
@media(max-width:640px){
  .dkb{gap:8px;padding:6px 11px 6px 4px;border-radius:13px;margin-top:11px}
  .dkc{width:80px;height:80px}
  .dkbk{font-size:9px;letter-spacing:.11em}
  .dkbd{font-size:11px;line-height:1.58}
  .dksay{font-size:9.5px;padding:2px 6px 2.5px}
}
@media(max-width:600px){.brand .bt{font-size:15.5px;letter-spacing:-.03em}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;transform:none!important}
  .dkimg,.sp,.dksay{animation:none!important}
  .dksay{opacity:1}.sp{opacity:.8}}
</style>
</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<div class="ftc">{ftc}</div>
<header class="site">
  <div class="in">
    <a class="brand" href="./"><span class="mk">{mark}</span><span class="bt" data-day="명당 낮도깨비 시장" data-night="명당 밤도깨비 시장">명당 밤도깨비 시장</span></a>
    <div class="right">
      <span class="vol">2026년 12월 · {nsec}개 장</span>
      <span class="sep vol"></span>
      <span>이번 호 <b data-count>{count}</b>가지</span>
    </div>
  </div>
</header>
"""


def esc(s):
    return html.escape(s, quote=True)


def card_html(p, no, label):
    pid = esc(p["id"])
    img = esc(p["imgs"][0])
    title = esc(p["title"])
    hook = esc(p.get("hook", ""))
    return (
        '      <article class="card" data-id="{pid}" data-cat="{cat}">\n'
        '        <a class="ph" href="#p={purl}" tabindex="-1" aria-hidden="true">'
        '<img src="{img}" alt="" loading="lazy" width="492" height="492"></a>\n'
        '        <div class="cbody">\n'
        '          <p class="meta"><span class="no">No. {no}</span>'
        '<span class="tag">{label}</span>{reel}</p>\n'
        '          <h3 class="name"><a href="#p={purl}">{title}</a></h3>\n'
        '          <p class="why">{hook}</p>\n'
        '          <a class="buy" href="{link}" target="_blank" rel="noopener noreferrer sponsored">'
        '<span class="bl">쿠팡에서 보기</span><span class="ar" aria-hidden="true">&#8599;</span></a>\n'
        '{det}'
        '        </div>\n'
        '      </article>\n'
    ).format(pid=pid, cat=esc(p["s"]), purl=esc(p["id"]), img=img, no=f"{no:02d}",
             label=esc(label), title=title, hook=hook, link=esc(p["link"]),
             det=('<button class="detb" type="button" data-p="%s"><span class="dt">상세 보기</span>'
                  '<span class="sb">스펙 · 장단점</span></button>\n' % pid) if p["id"] in DETAILS else '',
             reel='<span class="tag reel">릴스</span>' if p.get("video") else '')


def reel_cover(p):
    """릴스 커버 경로. img/reels/{릴스 파일명}.jpg 가 있으면 그것, 없으면 상품 사진."""
    stem = pathlib.Path(p.get("video", "")).stem
    if stem.startswith("reel-"):
        stem = stem[len("reel-"):]
    if stem and (REEL_COVER_DIR / f"{stem}.jpg").exists():
        return f"img/reels/{stem}.jpg"
    return (p.get("imgs") or [""])[0]


def reel_card_html(p, idx, label):
    return (
        '    <li><a class="rl" data-dk-id="{pid}" href="#p={pid}">\n'
        '      <span class="rlph"><img src="{img}" alt="" width="480" height="560" loading="lazy">'
        '<span class="play" aria-hidden="true"></span></span>\n'
        '      <span class="rlmeta"><b>릴스 {idx:02d}</b> &middot; {label}</span>\n'
        '      <span class="rlt">{title}</span>\n'
        '    </a></li>\n'
    ).format(pid=esc(p["id"]), img=esc(reel_cover(p)), idx=idx, label=esc(label),
             title=esc(p["title"]))


def life_section():
    """히어로·릴스 띠 아래에 서는 「생활 큐레이션」 크림 패널. 상품 데이터·장 구성과 무관하게 그린다."""
    out = [f'''<section class="life" id="s-life" aria-labelledby="h-life">
  <div class="lin">
    <div class="lhead">
      <div>
        <p class="leyebrow">생활 큐레이션 &middot; 4</p>
        <h2 id="h-life">구독료부터 매장 보안까지, 오늘 챙길 네 가지</h2>
      </div>
      <p class="lsub">리뷰와 조건을 직접 따져 보고 걸었습니다. 사는 것 말고 새는 돈을 줄이는 쪽으로 골랐으니 믿고 보셔도 괜찮아요.</p>
    </div>
    <p class="ldisc">{LIFE_DISC}</p>
    <ul class="lgrid">
''']
    for it in LIFE_ITEMS:
        out.append(f'      <li class="lc">\n')
        if it.get("img"):
            out.append(f'        <span class="lph"><img src="{esc(it["img"])}" alt="" width="1200" height="750" loading="lazy"></span>\n')
        out.append(f'        <p class="lm">{it["no"]}<span class="lt">{esc(it["tag"])}</span></p>\n')
        out.append(f'        <h3>{esc(it["name"])}</h3>\n')
        out.append(f'        <p class="ld">{esc(it["desc"])}</p>\n')
        out.append(f'        <p class="lb">{esc(it["benefit"])}</p>\n')
        out.append('        <div class="lact">\n')
        if it.get("url"):
            out.append(f'          <a class="lgo" href="{esc(it["url"])}" target="_blank" '
                       f'rel="noopener noreferrer sponsored">{esc(it["cta"])}'
                       f'<i aria-hidden="true">&#8599;</i></a>\n')
        if it.get("code"):
            out.append(f'          <button class="lcopy" type="button" data-copy="{esc(it["code"])}" '
                       f'aria-label="추천 코드 {esc(it["code"])} 복사"><code>{esc(it["code"])}</code>'
                       f'<span class="lct">복사</span></button>\n')
        out.append('        </div>\n      </li>\n')
    out.append('    </ul>\n  </div>\n</section>\n\n')
    return "".join(out)


def toss_section():
    """「토스 하루특가」 띠 — 생활 큐레이션과 같은 크림 패널 계열에 토스 블루 CTA를 쓴다.
    쿠팡 상품 데이터·장 구성과 무관하게 그린다(매일 10:00 쿠팡 확장에도 덮어쓰이지 않음)."""
    out = [f'''<section class="life toss" id="s-toss" aria-labelledby="h-toss">
  <div class="lin">
    <div class="lhead">
      <div>
        <p class="leyebrow">토스 하루특가 &middot; {len(TOSS_ITEMS)}</p>
        <h2 id="h-toss">먹거리부터 살림까지, 오늘의 하루특가</h2>
      </div>
      <p class="lsub">토스 하루특가와 BEST에서 골라 담았습니다. 평점과 후기 수는 각 상품 페이지에서 확인한 값입니다.</p>
    </div>
    <p class="ldisc">{TOSS_DISC}</p>
    <ul class="lgrid">
''']
    for it in TOSS_ITEMS:
        det = (f'          <button class="detb detl" type="button" data-p="{esc(it["id"])}">'
               f'<span class="dt">상세 보기</span><span class="sb">스펙 · 장단점</span></button>'
               if it.get("id") in DETAILS else '')
        out.append(f'''      <li class="lc">
        <span class="lph"><img src="{esc(it["img"])}" alt="" width="640" height="640" loading="lazy"></span>
        <p class="lm">{it["no"]}<span class="lt">{esc(it["tag"])}</span></p>
        <h3>{esc(it["name"])}</h3>
        <p class="ld">{esc(it["desc"])}</p>
        <p class="lb">{esc(it["benefit"])}</p>
        <p class="trate"><b>{esc(it["rate"])}</b><span class="d"></span>후기 {esc(it["reviews"])}</p>
        <div class="lact">
          <a class="lgo" href="{esc(it["url"])}" target="_blank" rel="noopener noreferrer sponsored">토스에서 보기<i aria-hidden="true">&#8599;</i></a>
          {det}
        </div>
      </li>
''')
    out.append(f'''    </ul>
    <p class="tnote">평점과 후기 수는 2026-12-09, 12-14, 12-15, 12-16, 12-18, 12-19에 상품 페이지에서 확인한 값이며, 이후 달라질 수 있습니다. 링크를 누르면 토스쇼핑 앱이나 웹으로 이어집니다.</p>
  </div>
</section>

''')
    return "".join(out)


def best_section(data):
    """탭 1에 서는 「요즘 잘 나가는」 4장. 상품 정보는 데이터에서, 상품평·후기는 실측 메모에서."""
    by_id = {p["id"]: p for p in data}
    out = ['''<section class="best" id="s-best" aria-labelledby="h-best">
  <div class="bhead">
    <div>
      <p class="beyebrow">오늘의 횡재칸 &middot; 4</p>
      <h2 id="h-best">먼저 집는 사람이 임자, 리뷰 검증 베스트 4</h2>
    </div>
    <p class="bsub">상품평이 가장 많이 쌓인 네 가지입니다. 리뷰와 조건을 직접 따져 보고 골랐으니 믿고 집어 드세요.</p>
  </div>
  <ul class="bgrid">
''']
    for i, pid in enumerate(BEST_IDS, 1):
        p = by_id.get(pid)
        note = BEST_NOTES.get(pid)
        if not p or not note:
            continue
        meta = f'<b>상품평 {esc(note["reviews"])}</b>'
        if note.get("point"):
            meta += f'<span class="d"></span><span>{esc(note["point"])}</span>'
        out.append(f'''    <li class="bc">
      <a class="bca" data-dk-id="{esc(pid)}" data-review-date="2026-12-01" href="{esc(p["link"])}" target="_blank" rel="noopener noreferrer sponsored">
        <span class="bimg"><img src="{esc(p["imgs"][0])}" alt="" width="492" height="492" loading="lazy"><span class="brank">{i:02d}</span></span>
        <span class="bbody">
          <span class="bname">{esc(p["title"])}</span>
          <span class="brev"><b>베스트 후기</b>{esc(note["review"])}</span>
          <span class="bmeta">{meta}</span>
          <span class="bgo">쿠팡에서 보기 <i aria-hidden="true">&#8599;</i></span>
        </span>
      </a>
    </li>
''')
    out.append('  </ul>\n  <p class="bnote">상품평 수는 2026-12-01 쿠팡 상품 페이지에서 확인한 값이고, 후기는 그 페이지의 ‘베스트순’ 상단 후기를 짧게 줄인 것입니다.</p>\n</section>\n\n')
    return "".join(out)


def mdj_banner():
    """탭 1 맨 아래에 서는 「명당자리」 바로가기. 로고는 myeongdangjari.com/assets/logo.svg(2026-12-01 수집)."""
    return '''<aside class="mdj" aria-label="명당자리 바로가기">
  <a class="mdja" href="https://myeongdangjari.com" target="_blank" rel="noopener">
    <img class="mdjlogo" src="assets/brand/logo.svg" alt="" width="46" height="46" loading="lazy">
    <span class="mdjt"><b>명당자리</b><span>이사 전 우리 집 터 &middot; 동네 무료 확인</span></span>
    <span class="mdjgo">무료로 확인하기 <i aria-hidden="true">&#8599;</i></span>
  </a>
</aside>

'''


def geo_jsonld(data, details, faq, site=SITE):
    """GEO용 구조화 데이터 — ItemList(전체 상품) + Product(상세 있는 상품) + FAQPage.

    2026-12-14 대표님 지시: 챗GPT·메타 AI 같은 외부 비서와 검색엔진이 이미지가 아니라
    텍스트로 읽고 추천할 수 있게 JSON-LD 를 붙인다. offers(가격)는 확인할 수 없으므로 넣지 않는다.
    """
    def absurl(u):
        if not u:
            return u
        if u.startswith(("http://", "https://")):
            return u
        return site.rstrip("/") + "/" + u.lstrip("/")

    def first_img(item):
        imgs = item.get("imgs") or []
        return imgs[0] if imgs else None

    def block(obj):
        s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        s = s.replace("<", "\\u003c")
        return '<script type="application/ld+json">' + s + "</script>"

    elements = []
    for i, it in enumerate(data, 1):
        el = {"@type": "ListItem", "position": i,
              "name": it.get("title", ""), "url": absurl(it.get("link", ""))}
        img = first_img(it)
        if img:
            el["image"] = img
        elements.append(el)
    item_list = {"@context": "https://schema.org", "@type": "ItemList", "name": "도깨비 시장",
                 "numberOfItems": len(elements), "itemListElement": elements}

    products = []
    for it in data:
        pid = it.get("id")
        d = details.get(pid) or details.get(str(pid))
        if not d:
            continue
        p = {"@type": "Product", "name": it.get("title", ""),
             "url": absurl(it.get("link", "")),}
        brand = next((spec[1] for spec in (d.get("specs") or [])
                      if len(spec) >= 2 and spec[0] == "브랜드" and spec[1]), None)
        if brand:
            p["brand"] = {"@type": "Brand", "name": str(brand)}
        if d.get("summary"):
            p["description"] = d["summary"]
        img = first_img(it)
        if img:
            p["image"] = img
        props = []
        for spec in d.get("specs") or []:
            if len(spec) >= 2 and spec[0] and spec[1] not in (None, ""):
                props.append({"@type": "PropertyValue", "name": str(spec[0]), "value": str(spec[1])})
        if props:
            p["additionalProperty"] = props
        products.append(p)
    product_graph = {"@context": "https://schema.org", "@graph": products}

    faq_page = {"@context": "https://schema.org", "@type": "FAQPage",
                "mainEntity": [{"@type": "Question", "name": f.get("q", ""),
                                "acceptedAnswer": {"@type": "Answer", "text": f.get("a", "")}}
                               for f in faq]}

    return "\n".join([block(item_list), block(product_graph), block(faq_page)])


def build():
    src = INDEX.read_text(encoding="utf-8")
    m = re.search(r'\n<script type="application/json" id="d">(\[.*?)</script>', src, re.S)
    if not m:
        raise SystemExit("index.html 안에서 상품 JSON(#d)을 찾지 못했습니다.")
    data = json.loads(m.group(1))

    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1).strip()
    desc = re.search(r'<meta name="description" content="(.*?)"', src).group(1).strip()
    ogimg = re.search(r'<meta property="og:image" content="(.*?)"', src).group(1).strip()

    # 제목·설명의 품목 수는 데이터에서 다시 센다 — 상품을 넣고 빌드하면 숫자가 저절로 맞는다
    # (2026-12-14: 132가지로 멈춰 있던 title·description·og·twitter·JSON-LD 를 142가지로 정정).
    title = re.sub(r"\d+가지", "%d가지" % len(data), title)
    desc = re.sub(r"\d+가지", "%d가지" % len(data), desc)

    labels = {s["slug"]: s["label"] for s in SECTIONS}
    counts = {s["slug"]: 0 for s in SECTIONS}
    for p in data:
        counts[p["s"]] = counts.get(p["s"], 0) + 1

    # 상품 번호는 장 순서 → 데이터 순서로 한 번만 매긴다. 장 카드와 상세 머리말이 같은 번호를 쓴다.
    numbered = []
    seq = 0
    for s in SECTIONS:
        for p in data:
            if p["s"] == s["slug"]:
                seq += 1
                numbered.append((seq, s, p))

    # 릴스 띠에 세울 상품 — REEL_ORDER 순서, 그 밖의 video 상품은 데이터 순서대로 뒤에
    reels = [p for p in data if p.get("video")]
    reels.sort(key=lambda p: (REEL_ORDER.index(p["id"]) if p["id"] in REEL_ORDER else len(REEL_ORDER),
                              data.index(p)))

    jsonld = geo_jsonld(data, DETAILS, FAQ) + "\n" + ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "명당 밤도깨비 시장",
        "alternateName": ["명당 낮도깨비 시장", "도깨비 시장"],
        "url": SITE,
        "description": desc,
        "inLanguage": "ko-KR",
        "publisher": {"@type": "Organization", "name": "명당자리",
                      "url": "https://myeongdangjari.com"},
    }, ensure_ascii=False, separators=(",", ":")) + "</script>")

    verification = ""
    if GOOGLE_SITE_VERIFICATION:
        verification += ('<meta name="google-site-verification" content="%s">\n'
                         % GOOGLE_SITE_VERIFICATION)
    if NAVER_SITE_VERIFICATION:
        verification += ('<meta name="naver-site-verification" content="%s">\n'
                         % NAVER_SITE_VERIFICATION)

    head = (HEAD.replace("{title}", esc(title)).replace("{desc}", esc(desc))
            .replace("{keywords}", KEYWORDS).replace("{site}", SITE)
            .replace("{brand}", BRAND_BASE).replace("{jsonld}", jsonld)
            .replace("{verification}", verification)
            .replace("{ogimg}", esc(ogimg)).replace("{ftc}", FTC)
            .replace("{mark}", MARK).replace("{nsec}", str(len(SECTIONS)))
            .replace("{count}", str(len(data))))
    out = [head]

    # 탭 — 첫 화면(릴스·혜택)과 전체 상품(102종)을 나눈다. 아래 JS가 해시검색·해시 이동에 따라
    # 둘째 탭을 알아서 열어 주므로, 기존 #s-… 링크와 검색동작은 그대로 살아 있다.
    out.append(f"""<nav class="tabs" aria-label="화면 고르기">
  <div class="tin" role="tablist">
    <button class="tab" id="tab-a" type="button" role="tab" aria-selected="true" aria-controls="pane-a">쇼핑몰 홈</button>
    <button class="tab" id="tab-b" type="button" role="tab" aria-selected="false" aria-controls="pane-b">전체 상품 <span class="tn">{len(data)}</span></button>
  </div>
</nav>
<p class="mtip">{MOBILE_TIP}</p>
<main id="main">
<div class="pane" id="pane-a" role="tabpanel" aria-labelledby="tab-a" tabindex="-1">
""")

    # 히어로 — 텍스트 + 대표 사진 1장(모바일은 3장 한 줄)
    a, b, c = HERO_IMAGES
    out.append(f"""<section class="hero">
  <div class="hero-grid">
    <div class="hero-copy">
      <p class="eyebrow" data-day="오늘 하루, 믿고 골라 담는 살림 &middot; 생활 큐레이션" data-night="잠들기 전, 믿고 둘러보는 살림 &middot; 생활 큐레이션">잠들기 전, 믿고 둘러보는 살림 &middot; 생활 큐레이션</p>
      <h1 data-day="해 뜨면 하나씩, 골라 두는 것들" data-night="불 끄기 전, 하나씩 골라 둔 것들">불 끄기 전, 하나씩 골라 둔 것들</h1>
      <p class="stand">저녁 설거지를 마치고 애들을 재운 뒤, 불을 끄기 전에 휴대폰으로 하나씩 담아 둔
        물건 {len(data)}가지입니다. 사는 것 말고도 새는 돈까지, 오늘 필요한 것만 골라 보세요.</p>
      <p class="trust">리뷰와 조건을 직접 따져 보고, 실제로 쓸 만한 것만 골라 걸었습니다. 믿고 둘러보셔도 괜찮아요.</p>
      <div class="hero-meta">
        <span>{len(SECTIONS)}개 장</span><span class="d"></span>
        <span>물건 <b data-count>{len(data)}</b>가지</span><span class="d"></span>
        <span>2026년 12월</span>
      </div>
      <div class="hero-life">
        <a href="#s-life"><span>구독료&middot;사무실&middot;차&middot;매장</span>
          오늘 챙길 생활 혜택 4가지 <i aria-hidden="true">&#8594;</i></a>
        <a class="mdjp" href="https://myeongdangjari.com" target="_blank" rel="noopener"><b>명당자리</b> 이사 갈 자리 무료 확인 <i aria-hidden="true">&#8599;</i></a>
      </div>
      <aside class="dkb">
        <div class="dkc">
          <span class="dksay" aria-hidden="true">뚝딱!</span>
          {DOKKAEBI}
        </div>
        <div class="dkbt">
          <p class="dkbk">도깨비 방망이 &middot; 12월</p>
          <p class="dkbd">크리스마스까지 쓸 살림 <b>{len(data)}가지</b>를 한자리에 모았어요.
            마음에 드는 것만 <em>뚝딱</em> 집어 가세요.</p>
        </div>
      </aside>
      <p class="disc">일기는 꾸며 쓴 이야기예요. 사진은 판매 중인 상품 사진이에요.</p>
    </div>
    <div class="hero-media">
      <figure class="hm-main"><img src="{IMG_BASE}{a}" alt="" width="492" height="492" loading="eager" fetchpriority="high"></figure>
      <figure class="hm-thumb"><img src="{IMG_BASE}{b}" alt="" width="492" height="492" loading="lazy"></figure>
      <figure class="hm-thumb"><img src="{IMG_BASE}{c}" alt="" width="492" height="492" loading="lazy"></figure>
      <figcaption>이번 호에 실린 물건들 &mdash; 사진은 판매 중인 상품 사진입니다.</figcaption>
    </div>
  </div>
</section>
""")

    # 릴스 띠 — 히어로 바로 아래. video 필드가 있는 상품만 세운다.
    if reels:
        out.append(f"""
<section class="reels" id="s-reels" aria-labelledby="h-reels">
  <div class="rtop">
    <div class="rh">
      <div>
        <p class="eyebrow">릴스 &middot; {len(reels)}편</p>
        <h2 id="h-reels">릴스로 먼저 본 {len(reels)}가지</h2>
      </div>
      <p class="rsub">영상으로 소개한 물건을 맨 앞에 모았습니다. 누르면 영상부터 다시 보고,
        쿠팡에서 값과 배송 조건을 확인할 수 있어요.</p>
    </div>
  </div>
  <ul class="rail" style="grid-template-columns:repeat({min(len(reels), 7)},minmax(0,1fr))">
""")
        for i, p in enumerate(reels, 1):
            out.append(reel_card_html(p, i, labels.get(p["s"], p.get("st", ""))))
        out.append("  </ul>\n</section>\n\n")

    # 생활 큐레이션 — 사는 것 말고 새는 돈. 아래 차례·장·상품 구성은 그대로 둔다.
    out.append(life_section())

    # 요즘 잘 나가는 쿠팡 베스트 4장 — 첫 화면에서 바로 상품 페이지로 나가는 길
    out.append(best_section(data))

    # 토스 하루특가 5종 — 쿠팡과 겹치지 않는 먹거리. 쿠팡 확장 루틴과 분리된 고정 띠
    out.append(toss_section())

    # 이사 갈 자리는 명당자리에서 — 로고 달린 바로가기 배너
    out.append(mdj_banner())

    # 첫 화면 맨 아래 — 전체 상품 탭으로 넘기는 버튼 하나
    out.append(f"""<div class="moreall">
  <button type="button" id="goall">전체 상품 {len(data)}종 구경하기 <i class="ar" aria-hidden="true">&#8594;</i></button>
  <small>{len(SECTIONS)}개 장에 걸친 {len(data)}가지를 장면별로 모아 두었습니다.</small>
</div>
</div>
<!-- /pane-a -->

<div class="pane" id="pane-b" role="tabpanel" aria-labelledby="tab-b" tabindex="-1" hidden>
""")

    out.append("""<section class="toc" aria-labelledby="toc-h">
  <h2 id="toc-h">차례</h2>
  <ol>
""")
    for s in SECTIONS:
        out.append(
            f'    <li><a href="#s-{s["slug"]}"><span class="n">{s["no"]}</span>'
            f'<span class="t"><em>{esc(s["eyebrow"].split(" · ")[1])}</em>{esc(s["title"])}</span>'
            f'<span class="c">{counts.get(s["slug"], 0)}</span></a></li>\n'
        )
    out.append("  </ol>\n</section>\n\n")

    # 탐색 바
    out.append(f"""<div class="tools">
  <div class="in">
    <div class="searchrow">
      <div class="search" id="sb">
        <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle cx="11" cy="11" r="7" stroke="currentColor" stroke-width="1.7"/>
          <path d="M16.5 16.5 21 21" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
        <label class="sr" for="q">상품명이나 설명으로 찾기</label>
        <input id="q" type="search" placeholder="상품명이나 설명으로 찾기" autocomplete="off" spellcheck="false">
        <button class="clr" id="qc" type="button" aria-label="검색어 지우기">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        </button>
      </div>
      <p class="rs" id="rs" aria-live="polite"></p>
    </div>
    <div class="chips" role="group" aria-label="주제로 고르기">
      <button class="chip" type="button" data-cat="all" aria-pressed="true">전체 <span class="cn">{len(data)}</span></button>
""")
    for s in SECTIONS:
        out.append(
            f'      <button class="chip" type="button" data-cat="{s["slug"]}" aria-pressed="false">'
            f'{esc(s["label"])} <span class="cn">{counts.get(s["slug"], 0)}</span></button>\n'
        )
    out.append("    </div>\n  </div>\n</div>\n\n<div class=\"chapters\">\n")

    # 장 + 카드
    for s in SECTIONS:
        items = [(num, p) for num, ss, p in numbered if ss["slug"] == s["slug"]]
        out.append(f"""  <section class="chapter" id="s-{s["slug"]}" data-cat="{s["slug"]}" aria-labelledby="h-{s["slug"]}">
    <div class="chead">
      <div class="chleft">
        <p class="chline"><span class="chn">{s["no"]}</span><span class="chlabel">{esc(s["eyebrow"].split(" · ")[1])}</span></p>
        <h2 id="h-{s["slug"]}">{esc(s["title"])}</h2>
      </div>
      <div class="chright">
        <p class="diary">{esc(s["diary"])}</p>
        <span class="chcount">물건 {len(items)}가지</span>
      </div>
    </div>
    <div class="grid">
""")
        for num, p in items:
            out.append(card_html(p, num, labels[s["slug"]]))
        out.append("    </div>\n  </section>\n\n")

    out.append("""  <div class="empty" id="empty">
    <p>찾는 물건이 없어요</p>
    <small>다른 낱말로 찾아보시거나, 전체를 눌러 처음으로 돌아가세요.</small>
    <button type="button" id="reset">전체 보기</button>
  </div>
</div>
</div>
<!-- /pane-b -->
</main>
""")

    out.append(f"""<footer class="foot">
  <div class="in">
    <div>
      <span class="fb"><span class="mk">{MARK}</span><span data-day="명당 낮도깨비 시장" data-night="명당 밤도깨비 시장">명당 밤도깨비 시장</span></span>
      <p>{FTC}<br>{LIFE_DISC}<br>{TOSS_DISC}<br>가격과 배송 조건은 판매처에서 바뀔 수 있어요.</p>
    </div>
    <div class="sig">잠들기 전 구경하는 알짜 온라인 시장<br>VOL. 11 &middot; 2026</div>
  </div>
</footer>

<div class="dv" id="dv" hidden role="dialog" aria-modal="true" aria-labelledby="dt">
  <div class="dvi">
    <div class="dtop">
      <button id="bk" aria-label="뒤로">
        <svg width="21" height="21" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M15 5l-7 7 7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </button>
      <span class="lb"><span data-day="명당 낮도깨비 시장" data-night="명당 밤도깨비 시장">명당 밤도깨비 시장</span> &middot; <b id="dno"></b></span>
    </div>
    <div class="dbody">
      <div class="reelbox" id="dw" hidden>
        <video id="dwv" controls playsinline preload="metadata"></video>
        <div class="reelmeta"><b>릴스로 보기</b><a id="dwl" href="#" target="_blank" rel="noopener">영상만 열기</a></div>
      </div>
      <div class="gal" id="gal"></div>
      <a class="ds" id="ds"></a>
      <h1 id="dt"></h1>
      <p class="lead" id="dh"></p>
      <div class="reason" id="pw"><h2>이런 물건이에요</h2><ul id="dp"></ul></div>
      <div class="dx" id="dx" hidden></div>
      <p class="note"><span id="dnoteL">가격과 배송 조건은 쿠팡 상품 페이지에서 확인해 주세요.</span> 판매처에서 바뀔 수 있어요.<br>{FTC}</p>
      <div id="rw"><h2>같은 장에서 찾아 둔 물건</h2><div class="rel" id="rel"></div><p id="rmore"></p></div>
    </div>
    <div class="cta" id="cta" data-cp="쿠팡에서 보기" data-nv="네이버에서 보기"></div>
  </div>
</div>
""")

    out.append('<script type="application/json" id="d">'
               + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
               + "</script>\n")

    # 상세페이지 데이터(스펙·고르는 기준·장단점·비교)와 토스 상품 — 상세 모달이 이걸 읽는다.
    toss_js = [{
        "id": it["id"], "no": it["no"], "toss": True, "s": "toss",
        "title": it["name"], "hook": it["desc"],
        "pts": [it["benefit"],
                f'평점 {it["rate"]} · 후기 {it["reviews"]}개 ({it.get("checked", "2026-12-14")} 상품 페이지 확인)'],
        "imgs": [it["img"]], "link": it["url"], "naver": "",
    } for it in TOSS_ITEMS if it.get("id")]
    out.append('<script type="application/json" id="dd">'
               + json.dumps(DETAILS, ensure_ascii=False, separators=(",", ":"))
               + "</script>\n")
    out.append('<script type="application/json" id="toss">'
               + json.dumps(toss_js, ensure_ascii=False, separators=(",", ":"))
               + "</script>\n")

    out.append("""<script>
(function(){
  "use strict";
  var D = JSON.parse(document.getElementById('d').textContent);
  var LABEL = {};
""")
    for s in SECTIONS:
        out.append(f'  LABEL["{s["slug"]}"] = {json.dumps(s["label"], ensure_ascii=False)};\n')
    out.append("""  LABEL['toss'] = '토스 하루특가';
  var DD = JSON.parse(document.getElementById('dd').textContent);
  var TOSS = JSON.parse(document.getElementById('toss').textContent);
  var TM = {}; TOSS.forEach(function(t){ TM[t.id] = t; });
  var M = {}, I = {};
  D.forEach(function(p, i){ M[p.id] = p; I[p.id] = i + 1; });

  /* ---------- 낮도깨비 / 밤도깨비 — 한국 시간으로 06~19는 낮, 20~05는 밤 ---------- */
  var hourKST = (new Date().getUTCHours() + 9) % 24;
  var isNight = (hourKST >= 20 || hourKST < 6);
  var brandName = isNight ? '명당 밤도깨비 시장' : '명당 낮도깨비 시장';
  Array.prototype.forEach.call(document.querySelectorAll('[data-day][data-night]'), function(n){
    var t = n.getAttribute(isNight ? 'data-night' : 'data-day');
    if(t) n.textContent = t;
  });
  document.title = brandName + ' — 리뷰로 고른 겨울 살림, 한 번에';

  function $(id){ return document.getElementById(id); }
  function el(tag, cls, txt){ var n = document.createElement(tag); if(cls) n.className = cls; if(txt != null) n.textContent = txt; return n; }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function pad(n){ return (n < 10 ? '0' : '') + n; }

  /* ---------- 탭 — 첫 화면(릴스·혜택) ↔ 전체 상품 ---------- */
  var tabA = $('tab-a'), tabB = $('tab-b'), paneA = $('pane-a'), paneB = $('pane-b');
  function barH(){
    var s = document.querySelector('.site'), t = document.querySelector('.tabs');
    return (s ? s.offsetHeight : 0) + (t ? t.offsetHeight : 0);
  }
  function toTab(which, quiet){
    var isB = which === 'b';
    tabA.setAttribute('aria-selected', String(!isB));
    tabB.setAttribute('aria-selected', String(isB));
    paneA.hidden = isB;
    paneB.hidden = !isB;
    if(!quiet){
      var y = isB ? (paneB.getBoundingClientRect().top + window.scrollY - barH() - 8) : 0;
      window.scrollTo({top: Math.max(0, y), behavior: 'smooth'});
    }
  }
  tabA.addEventListener('click', function(){ toTab('a'); });
  tabB.addEventListener('click', function(){ toTab('b'); });
  var goAll = $('goall');
  if(goAll) goAll.addEventListener('click', function(){ toTab('b'); });

  /* 해시(#s-…)로 들어오면 그 장이 있는 탭을 먼저 연다 — 생황·릴스·베스트는 1번, 나머지 장은 2번 */
  function tabForHash(h){
    if(!h || h.indexOf('#s-') !== 0) return null;
    return (h === '#s-reels' || h === '#s-life' || h === '#s-best' || h === '#s-toss' || h === '#s-deals' || h === '#s-shop-top') ? 'a' : 'b';
  }
  function revealHash(){
    var h = location.hash, want = tabForHash(h);
    if(!h || !want) return;
    if(paneA.hidden || paneB.hidden) toTab(want, true);
    var el = document.getElementById(h.slice(1));
    if(!el) return;
    var jump = function(){ if(!el.hidden) el.scrollIntoView({block: 'start'}); };
    requestAnimationFrame(function(){ requestAnimationFrame(jump); });
    setTimeout(jump, 320);
  }

  /* ---------- 카드 만들기 (JSON에만 있고 화면에 없는 상품 보충) ---------- */
  function makeCard(p){
    var id = encodeURIComponent(p.id), no = pad(I[p.id] || 0), lab = LABEL[p.s] || '';
    var a = document.createElement('article');
    a.className = 'card'; a.dataset.id = p.id; a.dataset.cat = p.s;
    a.innerHTML =
      '<a class="ph" href="#p=' + id + '" tabindex="-1" aria-hidden="true">' +
        '<img src="' + esc((p.imgs || [])[0] || '') + '" alt="" loading="lazy" width="492" height="492"></a>' +
      '<div class="cbody">' +
        '<p class="meta"><span class="no">No. ' + no + '</span><span class="tag">' + esc(lab) + '</span>' +
          (p.video ? '<span class="tag reel">릴스</span>' : '') + '</p>' +
        '<h3 class="name"><a href="#p=' + id + '">' + esc(p.title) + '</a></h3>' +
        '<p class="why">' + esc(p.hook || '') + '</p>' +
        '<a class="buy" href="' + esc(p.link || '') + '" target="_blank" rel="noopener noreferrer sponsored">' +
          '<span class="bl">쿠팡에서 보기</span><span class="ar" aria-hidden="true">&#8599;</span></a>' +
      '</div>';
    return a;
  }
  function renumber(){
    Array.prototype.forEach.call(document.querySelectorAll('.chapter'), function(sec){
      Array.prototype.forEach.call(sec.querySelectorAll('.card'), function(c){
        var n = c.querySelector('.no'); if(n) n.textContent = 'No. ' + pad(++SEQ);
      });
    });
  }
  var SEQ = 0;
  var grids = {};
  Array.prototype.forEach.call(document.querySelectorAll('.chapter'), function(sec){
    grids[sec.dataset.cat] = sec.querySelector('.grid');
  });
  var have = {};
  Array.prototype.forEach.call(document.querySelectorAll('.card[data-id]'), function(c){ have[c.dataset.id] = 1; });
  D.forEach(function(p){
    if(have[p.id] || !grids[p.s]) return;
    grids[p.s].appendChild(makeCard(p));
  });
  renumber();

  /* ---------- 검색·필터 ---------- */
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var text = {};
  cards.forEach(function(c){
    var p = M[c.dataset.id] || {};
    text[c.dataset.id] = ((p.title || '') + ' ' + (p.hook || '') + ' ' + ((p.pts || []).join(' ')) +
      (p.video ? ' 릴스 영상' : '')).toLowerCase().replace(/\s+/g, ' ');
  });
  var chapters = Array.prototype.slice.call(document.querySelectorAll('.chapter'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var input = $('q'), box = $('sb'), rs = $('rs'), empty = $('empty');
  var cat = 'all', q = '';

  function apply(anchor){
    var band = $('s-reels');
    if(band) band.hidden = !!(q || cat !== 'all');
    var life = $('s-life');
    if(life) life.hidden = !!(q || cat !== 'all');
    var toss = $('s-toss');
    if(toss) toss.hidden = !!(q || cat !== 'all');
    var terms = q.toLowerCase().replace(/\s+/g, ' ').trim().split(' ').filter(Boolean);
    var total = 0;
    chapters.forEach(function(sec){
      var n = 0;
      Array.prototype.forEach.call(sec.querySelectorAll('.card'), function(c){
        var ok = (cat === 'all' || sec.dataset.cat === cat) && terms.every(function(t){
          return (text[c.dataset.id] || '').indexOf(t) !== -1; });
        c.hidden = !ok;
        if(ok) n++;
      });
      sec.hidden = (n === 0);
      var cc = sec.querySelector('.chcount');
      if(cc) cc.textContent = '물건 ' + n + '가지';
      total += n;
    });
    var label = cat === 'all' ? '전체' : (LABEL[cat] || '');
    rs.innerHTML = q
      ? '&ldquo;' + esc(q) + '&rdquo; &middot; <b>' + total + '</b>가지'
      : label + ' &middot; <b>' + total + '</b>가지';
    box.classList.toggle('has', !!q);
    empty.classList.toggle('on', total === 0);
    if(anchor){
      var target = null;
      if(!total) target = empty;
      else chapters.forEach(function(sec){ if(!target && !sec.hidden) target = sec; });
      if(target){
        var bar = (document.querySelector('.site').offsetHeight || 0) +
                  (document.querySelector('.tabs').offsetHeight || 0) +
                  (document.querySelector('.tools').offsetHeight || 0);
        var y = target.getBoundingClientRect().top + window.scrollY - bar - 14;
        if(Math.abs(window.scrollY - y) > 120) window.scrollTo({top: Math.max(0, y), behavior: 'smooth'});
      }
    }
  }
  function setCat(next){
    cat = next;
    chips.forEach(function(c){ c.setAttribute('aria-pressed', String(c.dataset.cat === cat)); });
    apply(true);
  }
  function reset(){ q = ''; input.value = ''; setCat('all'); }

  chips.forEach(function(c){ c.addEventListener('click', function(){ setCat(c.dataset.cat); }); });
  input.addEventListener('input', function(e){ if(e.isComposing) return; q = input.value; if(q) toTab('b', true); apply(true); });
  input.addEventListener('compositionend', function(){ q = input.value; if(q) toTab('b', true); apply(true); });
  input.addEventListener('keydown', function(e){ if(e.key === 'Escape'){ input.value = ''; q = ''; apply(); } });
  $('qc').addEventListener('click', function(){ input.value = ''; q = ''; input.focus(); apply(true); });
  $('reset').addEventListener('click', function(){ reset(); });
  Array.prototype.forEach.call(document.querySelectorAll('.toc a'), function(a){
    a.addEventListener('click', function(){ if(cat !== 'all' || q) reset(); });
  });

  /* ---------- 상세 ---------- */
  var dv = $('dv'), nav = 0, last = null, opened = null;

  /* 110% 상세 — 클로드 API로 쓴 스펙·고르는 기준·장단점·비교표를 모달 안에 그린다 */
  function detailNode(d){
    var w = el('div', 'dxin');
    var top = el('div', 'dxhead');
    top.appendChild(el('p', 'dxk', '상세 안내 · 스펙과 고르는 기준'));
    if(d.kicker) top.appendChild(el('p', 'dxcat', d.kicker));
    var h = el('h2', 'dxh');
    String(d.headline || '').split(String.fromCharCode(10)).forEach(function(line, i){
      if(i) h.appendChild(document.createElement('br'));
      if(i === 1){ h.appendChild(el('em', '', line)); } else { h.appendChild(document.createTextNode(line)); }
    });
    top.appendChild(h);
    if(d.reason){ top.appendChild(el('p', 'dxr', d.reason)); }
    w.appendChild(top);

    if((d.specs || []).length){
      var s = el('div', 'dxsec');
      s.appendChild(el('h3', 'dxst', '한눈에 보는 스펙'));
      var dl = el('dl', 'dxspec');
      d.specs.forEach(function(r){
        dl.appendChild(el('dt', '', r[0]));
        dl.appendChild(el('dd', '', r[1]));
      });
      s.appendChild(dl); w.appendChild(s);
    }
    if((d.crit || []).length){
      var c = el('div', 'dxsec');
      c.appendChild(el('h3', 'dxst', '고르는 기준'));
      c.appendChild(el('p', 'dxss', '사기 전에 이 순서로 확인해 보세요.'));
      var ol = el('ol', 'dxcrit');
      d.crit.forEach(function(r){
        var li = el('li');
        li.appendChild(el('b', '', r[0]));
        li.appendChild(el('span', '', r[1]));
        ol.appendChild(li);
      });
      c.appendChild(ol); w.appendChild(c);
    }
    if((d.pros || []).length || (d.cons || []).length){
      var pc = el('div', 'dxsec');
      pc.appendChild(el('h3', 'dxst', '장점과 주의점'));
      var cols = el('div', 'dxpc');
      if((d.pros || []).length){
        var ok = el('div', 'ok');
        ok.appendChild(el('h4', '', '\u2713 장점'));
        var u1 = el('ul'); d.pros.forEach(function(t){ u1.appendChild(el('li', '', t)); });
        ok.appendChild(u1); cols.appendChild(ok);
      }
      if((d.cons || []).length){
        var no = el('div', 'no');
        no.appendChild(el('h4', '', '\u2715 주의점'));
        var u2 = el('ul'); d.cons.forEach(function(t){ u2.appendChild(el('li', '', t)); });
        no.appendChild(u2); cols.appendChild(no);
      }
      pc.appendChild(cols); w.appendChild(pc);
    }
    if(d.compare && (d.compare.rows || []).length){
      var cm = el('div', 'dxsec');
      cm.appendChild(el('h3', 'dxst', d.compare.title || '비교'));
      var wrap = el('div', 'dxtw');
      var tb = el('table', 'dxcmp');
      var head = d.compare.head || ['항목', '이 상품', '다른 선택'];
      var thead = el('thead'), trh = el('tr');
      head.forEach(function(t, i){ trh.appendChild(el('th', i === 1 ? 'cur' : '', t)); });
      thead.appendChild(trh); tb.appendChild(thead);
      var tbody = el('tbody');
      d.compare.rows.forEach(function(r){
        var tr = el('tr');
        r.forEach(function(t, i){ tr.appendChild(el('td', i === 1 ? 'cur' : '', t)); });
        tbody.appendChild(tr);
      });
      tb.appendChild(tbody); wrap.appendChild(tb); cm.appendChild(wrap); w.appendChild(cm);
    }
    if((d.who || []).length){
      var wh = el('div', 'dxwho');
      if(d.who[0]){ var l1 = el('p', 'fit'); l1.appendChild(el('b', '', '이런 분께')); l1.appendChild(el('span', '', d.who[0])); wh.appendChild(l1); }
      if(d.who[1]){ var l2 = el('p', 'skip'); l2.appendChild(el('b', '', '한 번 더')); l2.appendChild(el('span', '', d.who[1])); wh.appendChild(l2); }
      w.appendChild(wh);
    }
    if(d.note) w.appendChild(el('p', 'dxnote', d.note));
    return w;
  }

  function show(p){
    var from = document.activeElement;
    var rb = $('dw'), rv = $('dwv'), rl = $('dwl');
    if(p.video){
      rv.poster = (p.imgs || [])[0] || '';
      if(rv.getAttribute('src') !== p.video) rv.src = p.video;
      rl.href = p.video; rb.hidden = false;
    } else {
      try { rv.pause(); } catch(e){}
      rv.removeAttribute('src'); rv.load(); rb.hidden = true;
    }
    var g = $('gal'); g.textContent = '';
    (p.imgs || []).forEach(function(u){ var i = el('img'); i.src = u; i.alt = p.title; g.appendChild(i); });
    g.classList.toggle('one', (p.imgs || []).length < 2);
    var nc = document.querySelector('.card[data-id="' + p.id + '"] .no');
    $('dno').textContent = p.toss ? ('토스 하루특가 · ' + p.no)
      : (nc ? nc.textContent : ('No. ' + pad(I[p.id] || 0)));
    $('ds').textContent = LABEL[p.s] || p.st || '';
    $('ds').href = '#s-' + p.s;
    $('dt').textContent = p.title;
    $('dh').textContent = p.hook || '';
    $('dh').hidden = !p.hook;
    var u = $('dp'); u.textContent = '';
    (p.pts || []).forEach(function(s){ u.appendChild(el('li', '', s)); });
    $('pw').hidden = !(p.pts || []).length;
    var dd = DD[p.id] || null;
    var dxn = $('dx'); dxn.textContent = '';
    if(dd){ dxn.appendChild(detailNode(dd)); }
    dxn.hidden = !dd;
    $('dnoteL').textContent = p.toss
      ? '가격과 배송 조건은 토스쇼핑 상품 페이지에서 확인해 주세요.'
      : '가격과 배송 조건은 쿠팡 상품 페이지에서 확인해 주세요.';
    var a = $('cta'); a.textContent = '';
    [['cp', p.link, (p.toss ? '토스에서 보기' : a.dataset.cp)], ['nv', p.naver, a.dataset.nv]].forEach(function(b){
      if(b[1]){ var x = el('a', 'btn ' + b[0]);
        x.href = b[1]; x.appendChild(el('span', 'tx', b[2]));
        x.appendChild(el('span', 'ar', '\u2197'));
        x.target = '_blank'; x.rel = 'noopener noreferrer sponsored'; a.appendChild(x); }
    });
    var r = $('rel'); r.textContent = ''; var shown = 0, total = 0;
    D.forEach(function(o){
      if(o.s === p.s && o.id !== p.id) total++;
      if(o.s === p.s && o.id !== p.id && shown < 6){
        shown++;
        var x = el('a', 'rc'); x.href = '#p=' + encodeURIComponent(o.id);
        var i = el('img'); i.src = (o.imgs || [])[0]; i.alt = ''; i.loading = 'lazy';
        x.appendChild(i); x.appendChild(el('span', '', o.title)); r.appendChild(x);
      }
    });
    var more = $('rmore'); more.textContent = '';
    if(total > shown){
      var ma = el('a', 'morelink', '이 장에서 더 보기 (' + (total + 1) + '가지)');
      ma.href = '#s-' + p.s; more.appendChild(ma);
    }
    $('rw').hidden = !r.children.length;
    /* 닫으면 누른 자리(릴스 띠 카드 또는 장 카드)로 돌아간다 */
    opened = (from && from.getAttribute && from.getAttribute('href') === '#p=' + p.id)
      ? from : document.querySelector('.card[data-id="' + p.id + '"]');
    if(dv.hidden) last = document.activeElement;
    dv.hidden = false; document.body.style.overflow = 'hidden';
    dv.scrollTop = 0; g.scrollLeft = 0; $('bk').focus();
  }
  function closeDv(){
    var rv = $('dwv'); if(rv && !rv.paused){ try { rv.pause(); } catch(e){} }
    dv.hidden = true; document.body.style.overflow = '';
    if(opened){
      opened.scrollIntoView({block: 'center', behavior: 'smooth'});
      opened.classList.add('flash');
      var flashed = opened;
      setTimeout(function(){ flashed.classList.remove('flash'); }, 1800);
      opened = null;
    }
    if(last && last.focus) last.focus();
  }
  function route(){
    var m = /^#p=(.+)$/.exec(location.hash);
    var key = m ? decodeURIComponent(m[1]) : '';
    var p = m && (M[key] || TM[key]);
    if(p) show(p);
    else if(!dv.hidden) closeDv();
  }
  function back(){
    if(nav) history.back();
    else { history.replaceState(null, '', location.pathname + location.search); route(); }
  }
  window.addEventListener('hashchange', function(){ nav++; route(); revealHash(); });
  $('bk').onclick = back;
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !dv.hidden) back(); });

  /* 카드의 「상세 보기」 — 쿠팡 카드와 토스 카드 모두 해시(#p=)로 상세 모달을 연다 */
  Array.prototype.forEach.call(document.querySelectorAll('[data-p]'), function(b){
    b.addEventListener('click', function(e){
      e.preventDefault();
      var id = b.getAttribute('data-p');
      if(location.hash === '#p=' + encodeURIComponent(id)) route();
      else location.hash = '#p=' + encodeURIComponent(id);
    });
  });

  /* ---------- 생활 큐레이션 추천 코드 복사 ---------- */
  Array.prototype.forEach.call(document.querySelectorAll('.lcopy'), function(b){
    b.addEventListener('click', function(){
      var code = b.getAttribute('data-copy') || '';
      var lab = b.querySelector('.lct');
      function done(){
        if(!lab || lab.dataset.on) return;
        lab.dataset.on = '1'; lab.textContent = '복사됨';
        setTimeout(function(){ delete lab.dataset.on; lab.textContent = '복사'; }, 1600);
      }
      function fallback(){
        var t = document.createElement('textarea');
        t.value = code; t.setAttribute('readonly', '');
        t.style.position = 'fixed'; t.style.top = '-9999px';
        document.body.appendChild(t); t.select();
        try { document.execCommand('copy'); done(); } catch(e){}
        document.body.removeChild(t);
      }
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(code).then(done, fallback);
      } else { fallback(); }
    });
  });

  /* 머리말 개수는 데이터에서 */
  Array.prototype.forEach.call(document.querySelectorAll('[data-count]'), function(n){
    n.textContent = D.length;
  });
  apply();
  if(tabForHash(location.hash) === 'b') toTab('b', true);
  route();
  if(location.hash) revealHash();
})();
</script>
""")

    digest = hashlib.sha1(json.dumps(data, ensure_ascii=False).encode()).hexdigest()[:12]
    out.append(f"<!-- build:{digest} · _build/build_bridge.py 로 생성 -->\n</body>\n</html>\n")

    page = "".join(out)
    patch_dir = pathlib.Path(__file__).resolve().parent
    css = (patch_dir / "market.css").read_text(encoding="utf-8")
    js = (patch_dir / "market.js").read_text(encoding="utf-8")
    page = page.replace("</style>", css + "\n</style>", 1)
    page = page.replace("</body>", "<script>\n" + js + "\n</script>\n</body>", 1)
    page = apply_layout(page, data, toss_items=TOSS_ITEMS, details=DETAILS, best_notes=BEST_NOTES)
    INDEX.write_text(page, encoding="utf-8")
    print(f"built index.html — {len(data)} items, build:{digest}")


if __name__ == "__main__":
    build()
