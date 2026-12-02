(function () {
  'use strict';
  if (document.getElementById('dk-layer')) return;
  var dataNode = document.getElementById('d');
  if (!dataNode) return;
  var data = JSON.parse(dataNode.textContent),
    byId = Object.create(null),
    byLink = Object.create(null);
  data.forEach(function (p) {
    byId[p.id] = p;
    byLink[p.link] = p;
  });
  function all(selector, parent) {
    return Array.prototype.slice.call(
      (parent || document).querySelectorAll(selector)
    );
  }
  function el(tag, text, parent, cls) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    parent.appendChild(n);
    return n;
  }
  function closest(n, s) {
    while (n && n.nodeType === 1) {
      if ((n.matches || n.msMatchesSelector).call(n, s)) return n;
      n = n.parentElement;
    }
    return null;
  }
  function button(parent, label, fn, cls) {
    var b = el('button', label, parent, cls);
    b.type = 'button';
    b.onclick = fn;
    return b;
  }
  function track(name, params) {
    try {
      if (typeof window.gtag === 'function') window.gtag('event', name, params);
    } catch (e) {}
  }
  var layer = el('div', null, document.body, 'dc');
  layer.id = 'dk-layer';
  layer.hidden = true;
  var panel = el('section', null, layer);
  panel.id = 'dk-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-modal', 'true');
  panel.setAttribute('aria-labelledby', 'dk-title');
  var returnFocus,
    scrollY,
    overflow,
    inerted = [],
    kind = '',
    finalizeClose = null,
    media,
    afterBack,
    busy = false,
    closeTimer,
    reels = all('.rl[href^="#p="]'),
    reelIndex = 0;
  function idFrom(a) {
    if (a.dataset.dkId) return a.dataset.dkId;
    return decodeURIComponent((a.getAttribute('href') || '').slice(3));
  }
  function focusable() {
    return all(
      'button:not([disabled]),a[href],input:not([disabled]),[tabindex="0"]',
      panel
    ).filter(function (n) {
      return (
        n.getClientRects().length && getComputedStyle(n).visibility !== 'hidden'
      );
    });
  }
  function dateKey() {
    return new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10);
  }
  var clickKey = 'dokkaebi-clicks-v1';
  // 이 집계는 기기별 로컬 값입니다. 전체 방문자의 순위는 GA4에서 확인합니다.
  function readCounts() {
    try {
      var o = JSON.parse(localStorage.getItem(clickKey) || '{}');
      if (o && o.date === dateKey() && o.counts && typeof o.counts === 'object')
        return o;
    } catch (e) {}
    return { date: dateKey(), counts: {} };
  }
  function badge(bump) {
    var record = readCounts(),
      counts = record.counts;
    if (bump) counts[bump] = (Number(counts[bump]) || 0) + 1;
    try {
      localStorage.setItem(clickKey, JSON.stringify(record));
    } catch (e) {}
    all('.dk-badge').forEach(function (n) {
      n.parentNode.removeChild(n);
    });
    var winner = '',
      total = 0,
      high = 0;
    data.forEach(function (p) {
      var v = Number(counts[p.id]) || 0;
      total += v;
      if (v > high) {
        winner = p.id;
        high = v;
      }
    });
    if (high && total >= 5) {
      var card = all('.card[data-id]').filter(function (c) {
        return c.dataset.id === winner;
      })[0];
      if (card) {
        var b = el(
          'span',
          '오늘 가장 많이 눌린 물건',
          card.querySelector('.cbody') || card,
          'dk-badge'
        );
        b.title = '이 기기의 오늘 클릭 기준';
      }
    }
  }
  function midnight() {
    var d = new Date(Date.now() + 9 * 3600000);
    var delay = 86400000 - (d.getTime() % 86400000);
    setTimeout(function () {
      badge();
      midnight();
    }, delay + 50);
  }
  badge();
  midnight();
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) badge();
  });
  window.addEventListener('storage', function (e) {
    if (e.key === clickKey && e.newValue !== e.oldValue) badge();
  });
  function selected(p, source) {
    track('select_item', {
      item_id: p.id,
      item_name: p.title,
      item_category: p.st || p.s,
      source: source
    });
    badge(p.id);
  }
  function stopMedia() {
    if (media) {
      media.ontimeupdate = null;
      media.onerror = null;
      media.onended = null;
      media.pause();
      media.removeAttribute('src');
      media.load();
      media = null;
    }
  }
  function lock(trigger, mode, id, existing) {
    clearTimeout(closeTimer);
    busy = false;
    afterBack = null;
    returnFocus = trigger;
    scrollY = window.pageYOffset;
    overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    inerted = [];
    all('body > *').forEach(function (n) {
      if (n !== layer && n.tagName !== 'SCRIPT' && !n.hasAttribute('inert')) {
        n.setAttribute('inert', '');
        inerted.push(n);
      }
    });
    kind = mode;
    layer.hidden = false;
    layer.className = 'dc' + (mode === 'reel' ? ' dk-cinema' : '');
    panel.textContent = '';
    panel.scrollTop = 0;
    panel.removeAttribute('data-dk-sheet-item');
    if (!existing)
      history.pushState({ dkPack: mode, dkId: id || '' }, '', location.href);
  }
  function hide(immediate) {
    var next = afterBack;
    afterBack = null;
    stopMedia();
    kind = '';
    layer.classList.add('dk-leave');
    busy = true;
    function finish() {
      finalizeClose = null;
      clearTimeout(closeTimer);
      layer.hidden = true;
      layer.className = 'dc';
      panel.textContent = '';
      panel.removeAttribute('data-dk-sheet-item');
      inerted.forEach(function (n) {
        n.removeAttribute('inert');
      });
      document.body.style.overflow = overflow;
      if (returnFocus && returnFocus.isConnected) {
        try {
          returnFocus.focus({ preventScroll: true });
        } catch (e) {
          returnFocus.focus();
        }
      }
      window.scrollTo(0, scrollY);
      busy = false;
      if (next) next();
    }
    if (
      immediate ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    )
      finish();
    else {
      finalizeClose = finish;
      closeTimer = setTimeout(finish, 180);
    }
  }
  function dismiss(next) {
    if (!kind || busy) return;
    afterBack = typeof next === 'function' ? next : null;
    busy = true;
    if (history.state && history.state.dkPack) history.back();
    else hide(false);
  }
  window.addEventListener('popstate', function (e) {
    if (finalizeClose) finalizeClose();
    if (kind) {
      hide(!!afterBack);
      return;
    }
    if (e.state && e.state.dkPack) {
      // 앞으로 가기에서도 기존 해시 상세의 자리를 보존합니다.
      var id = e.state.dkId,
        mode = e.state.dkPack;
      if (mode === 'calc')
        openCalc(document.querySelector('[data-dk-calc]'), true);
      else if (byId[id]) {
        var a =
          mode === 'reel'
            ? reels.filter(function (r) {
                return idFrom(r) === id;
              })[0]
            : all('.card .name a, [data-dk-preview]').filter(function (r) {
                return idFrom(r) === id;
              })[0];
        if (a) {
          if (mode === 'reel') openReel(a, true);
          else openSheet(byId[id], a, true);
        }
      }
    }
  });
  layer.onclick = function (e) {
    if (e.target === layer) dismiss();
  };
  document.addEventListener(
    'keydown',
    function (e) {
      if (!kind) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopImmediatePropagation();
        dismiss();
        return;
      }
      var list = focusable(),
        first = list[0],
        last = list[list.length - 1];
      if (e.key === 'Tab' && first) {
        if (
          e.shiftKey &&
          (document.activeElement === first ||
            list.indexOf(document.activeElement) < 0)
        ) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    },
    true
  );
  function closer() {
    var x = button(
      panel,
      '×',
      function () {
        dismiss();
      },
      'dk-x'
    );
    x.setAttribute('aria-label', '닫기');
    return x;
  }
  function thumb(p, parent) {
    var t = el('span', p.title.charAt(0), parent, 'dk-thumb');
    t.setAttribute('aria-hidden', 'true');
    if (p.imgs && p.imgs[0]) {
      var i = el('img', null, t);
      i.alt = '';
      i.onerror = function () {
        this.hidden = true;
      };
      i.src = p.imgs[0];
    }
  }
  function label(p) {
    var card = all('.card').filter(function (c) {
      return c.dataset.id === p.id;
    })[0];
    var t = card && card.querySelector('.tag');
    return t ? t.textContent : p.st || p.s;
  }
  function outbound(p, parent, labelText) {
    var a = el('a', labelText, parent, 'dk-action dk-main');
    a.href = p.link;
    a.target = '_blank';
    a.rel = 'sponsored noopener noreferrer';
    a.onclick = function () {
      track('click_outbound', {
        item_id: p.id,
        item_name: p.title,
        destination: 'coupang',
        sheet_step: 'first'
      });
    };
  }
  function detail(p, parent, title) {
    button(parent, title, function () {
      dismiss(function () {
        location.hash = 'p=' + encodeURIComponent(p.id);
      });
    });
  }
  function openSheet(p, trigger, restoring) {
    lock(trigger, 'sheet', p.id, restoring);
    var x = closer(),
      top = el('div', null, panel, 'dk-top');
    thumb(p, top);
    var head = el('div', null, top);
    el('small', label(p), head);
    el('h2', p.title, head, 'dk-twoline').id = 'dk-title';
    var source = all('.bca').filter(function (a) {
      return a.href === p.link || a.getAttribute('href') === p.link;
    })[0];
    var review = '',
      meta = '';
    if (source) {
      var r = source.querySelector('.brev'),
        m = source.querySelector('.bmeta');
      if (r) review = r.textContent.replace(/^베스트 후기/, '').trim();
      if (m)
        meta = all('b,span', m)
          .map(function (n) {
            return n.textContent.trim();
          })
          .filter(Boolean)
          .join(' · ');
    }
    if (meta) {
      el('p', meta, panel);
      var dated =
        source.getAttribute('data-review-date') ||
        ((document.querySelector('.bnote') || {}).textContent || '').match(
          /\d{4}-\d{2}-\d{2}/
        );
      if (dated) el('small', String(dated) + ' 쿠팡 상품 페이지 기준', panel);
    }
    el('h3', '베스트 후기', panel);
    el(
      'p',
      review || '후기 요약 준비 중',
      panel,
      review ? 'dk-review' : 'dk-note'
    );
    el(
      'p',
      "휴대폰에서는 쿠팡 앱 설치 화면이나 '고객님을 위한 상품' 안내가 먼저 뜰 수 있어요. 상품 카드를 한 번 더 눌러 주세요.",
      panel,
      'dk-guide'
    );
    var row = el('div', null, panel, 'dk-row');
    outbound(p, row, '쿠팡에서 최저가 확인');
    detail(p, row, '자세히 보기');
    var sr = el('span', '', panel, 'dk-sr');
    sr.setAttribute('role', 'status');
    sr.textContent = '상품 요약이 열렸습니다';
    panel.setAttribute('data-dk-sheet-item', p.id);
    x.focus();
  }
  function renderFilm(index) {
    stopMedia();
    panel.textContent = '';
    reelIndex = (index + reels.length) % reels.length;
    var a = reels[reelIndex],
      p = byId[idFrom(a)];
    history.replaceState({ dkPack: 'reel', dkId: p.id }, '', location.href);
    track('open_reel', {
      item_id: p.id,
      reel_no: reelIndex + 1,
      position: reelIndex + 1
    });
    var v = el('video', null, panel, 'dk-film');
    media = v;
    v.preload = 'none';
    v.playsInline = true;
    v.setAttribute('playsinline', '');
    v.muted = true;
    v.loop = true;
    v.autoplay = true;
    v.poster = (p.imgs || [])[0] || '';
    v.setAttribute('aria-label', p.title);
    el('h2', p.title, panel, 'dk-film-title dk-twoline').id = 'dk-title';
    var x = closer(),
      ctrl = el('div', null, panel, 'dk-controls'),
      card = el('section', null, ctrl, 'dk-cardfloat');
    var title = el('header', null, card);
    thumb(p, title);
    el('b', p.title, title);
    var links = el('div', null, card, 'dk-row');
    outbound(p, links, '쿠팡에서 보기');
    detail(p, links, '설명 보기');
    var controls = el('div', null, ctrl, 'dk-row'),
      mute = button(controls, '소리 켜기', function () {
        v.muted = !v.muted;
        mute.textContent = v.muted ? '소리 켜기' : '소리 끄기';
        mute.setAttribute('aria-label', mute.textContent);
      });
    mute.setAttribute('aria-label', '소리 켜기');
    button(controls, '이전 릴스', function () {
      step(-1);
    });
    button(controls, '다음 릴스', function () {
      step(1);
    });
    var progress = el('progress', null, ctrl);
    progress.max = 100;
    progress.value = 0;
    progress.setAttribute('aria-label', '재생 진행률');
    var play = button(
      panel,
      '영상 재생',
      function () {
        attempt();
      },
      'dk-stageplay'
    );
    play.hidden = true;
    function fail() {
      if (v !== media) return;
      play.hidden = false;
      card.classList.add('on');
    }
    function attempt() {
      try {
        var promise = v.play();
        if (promise && promise.then)
          promise.then(function () {
            play.hidden = true;
          }, fail);
      } catch (e) {
        fail();
      }
    }
    v.onerror = fail;
    v.onplaying = function () {
      play.hidden = true;
    };
    var prev = 0,
      accented = false;
    v.ontimeupdate = function () {
      if (v.currentTime >= Math.min(3, v.duration || 3))
        card.classList.add('on');
      if (v.duration) progress.value = (v.currentTime / v.duration) * 100;
      if (
        !accented &&
        (v.currentTime < prev ||
          (v.duration && v.currentTime >= v.duration - 0.15))
      ) {
        accented = true;
        card.classList.add('on', 'dk-accent');
      }
      prev = v.currentTime;
    };
    v.src = p.video;
    attempt();
    x.focus();
  }
  function step(n) {
    var a = reels[(reelIndex + n + reels.length) % reels.length];
    selected(byId[idFrom(a)], 'reel');
    renderFilm(reelIndex + n);
  }
  function openReel(a, restoring) {
    lock(a, 'reel', idFrom(a), restoring);
    renderFilm(reels.indexOf(a));
  }
  var sx, sy;
  panel.addEventListener(
    'touchstart',
    function (e) {
      var t = e.changedTouches[0];
      sx = t.clientX;
      sy = t.clientY;
    },
    { passive: true }
  );
  panel.addEventListener(
    'touchend',
    function (e) {
      if (kind !== 'reel') return;
      var t = e.changedTouches[0],
        dx = t.clientX - sx,
        dy = t.clientY - sy;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 55) return;
      if (Math.abs(dy) > Math.abs(dx)) dismiss();
      else step(dx < 0 ? 1 : -1);
    },
    { passive: true }
  );
  function openCalc(a, restoring) {
    lock(a, 'calc', '', restoring);
    var x = closer(),
      host = el('div', null, panel);
    mountCosts(host, true, track, function (h) {
      all('#dk-title', panel).forEach(function (n) {
        n.removeAttribute('id');
      });
      h.id = 'dk-title';
    });
    x.focus();
  }
  function entry(target, after) {
    if (!target) return;
    var box = document.createElement('div');
    box.className = after ? 'dc dk-openlink' : 'dc dk-openbar';
    var b = button(box, '숨은 생활비 10초 절약 진단기', function () {
      openCalc(b);
    });
    b.setAttribute('data-dk-calc', '');
    target.parentNode.insertBefore(box, after ? target.nextSibling : target);
  }
  entry(document.getElementById('s-life'), false);
  entry(document.querySelector('.chips'), true);
  document.addEventListener(
    'click',
    function (e) {
      if (e.button !== 0 || e.ctrlKey || e.altKey || e.shiftKey || e.metaKey)
        return;
      var node = e.target,
        a = closest(node, 'a'),
        rec = closest(node, '[data-dk-service]'),
        life = closest(node, '.lc'),
        external = closest(node, '.mdja'),
        item,
        src,
        p;
      if (rec || (life && a && closest(a, '.lgo')) || external) {
        var name = rec
          ? rec.dataset.dkService
          : life
            ? life.querySelector('h3').textContent
            : '명당자리';
        if (!external)
          track('select_item', {
            item_id: name,
            item_name: name,
            item_category: '생활 큐레이션',
            source: 'life'
          });
        track('click_outbound', {
          item_id: name,
          item_name: name,
          destination: external ? 'myeongdangjari' : 'referio',
          sheet_step: 'first'
        });
        return;
      }
      if (a && closest(a, '#dv .cp')) {
        p = byLink[a.getAttribute('href')];
        if (p)
          track('click_outbound', {
            item_id: p.id,
            item_name: p.title,
            destination: 'coupang',
            sheet_step: 'second'
          });
        return;
      }
      /* '쿠팡에서 보기' 링크는 가로채지 않는다 — 시트를 거치지 않고 곧장 쿠팡으로 보낸다. */
      if (a && (closest(a, '.buy') || closest(a, '.bca'))) {
        p = byLink[a.getAttribute('href')];
        if (p)
          track('click_outbound', {
            item_id: p.id,
            item_name: p.title,
            destination: 'coupang',
            sheet_step: 'direct'
          });
        return;
      }
      if (kind || busy) return;
      item = closest(node, '.rl,.bca,.card[data-id],[data-dk-preview]');
      if (!item) return;
      if (item.classList.contains('rl')) {
        p = byId[idFrom(item)];
        src = 'reel';
      } else if (item.classList.contains('bca')) {
        p = byId[item.dataset.dkId] || byLink[item.getAttribute('href')];
        src = 'best';
      } else {
        p = byId[item.dataset.id || item.getAttribute('data-dk-preview')];
        src = 'card';
      }
      if (!p) return;
      e.preventDefault();
      selected(p, src);
      if (src === 'reel' && p.video) openReel(item);
      else
        openSheet(
          p,
          a && a.tabIndex >= 0 ? a : item.querySelector('.name a') || item
        );
    },
    true
  );
  function describe(n) {
    if (n.classList.contains('rl')) return [byId[idFrom(n)], 'reel'];
    if (n.classList.contains('bca'))
      return [byId[n.dataset.dkId] || byLink[n.getAttribute('href')], 'best'];
    if (n.classList.contains('lc')) {
      var name = n.querySelector('h3').textContent;
      return [{ id: name, title: name }, 'life'];
    }
    return [byId[n.dataset.id], 'card'];
  }
  var lists = {};
  all('.card[data-id],.rl,.bca,.lc').forEach(function (n) {
    var d = describe(n),
      p = d[0],
      name = d[1];
    if (!p) return;
    var ph = n.querySelector('.ph,.rlph,.bimg,.lph'),
      img = ph && ph.querySelector('img');
    if (img) {
      ph.classList.add('dk-listimg');
      ph.setAttribute('data-initial', p.title.charAt(0));
      function failed() {
        ph.classList.add('dk-missing');
      }
      img.addEventListener('error', failed);
      if (img.complete && !img.naturalWidth) failed();
    }
    lists[name] = lists[name] || [];
    lists[name].push(n);
  });
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          var n = entry.target,
            d = describe(n);
          track('view_item_list', {
            list_name: d[1],
            item_id: d[0].id,
            item_name: d[0].title,
            index: lists[d[1]].indexOf(n) + 1
          });
          observer.unobserve(n);
        });
      },
      { threshold: 0.1 }
    );
    Object.keys(lists).forEach(function (k) {
      lists[k].forEach(function (n) {
        observer.observe(n);
      });
    });
  }
  function mountCosts(root, embedded, send, onTitle) {
    var key = embedded ? 'dokkaebi-savings-v1' : 'savings-check-v1';
    var groups = embedded
      ? [
          [
            '구독',
            [
              ['넷플릭스', 10000],
              ['유튜브 프리미엄', 10000],
              ['티빙·웨이브', 10000],
              ['디즈니+', 10000],
              ['음악 구독', 7000],
              ['쿠팡 와우', 7000],
              ['신문·잡지', 5000]
            ]
          ],
          ['통신', [['휴대폰 요금제', 30000]]],
          [
            '생활',
            [
              ['헬스장·필라테스', 40000],
              ['정수기 렌탈', 20000]
            ]
          ]
        ]
      : [
          [
            '구독',
            [
              ['영상 구독 A', 10000],
              ['영상 구독 B', 10000],
              ['음악 구독', 7000],
              ['쇼핑 멤버십', 7000]
            ]
          ],
          [
            '통신',
            [
              ['휴대폰 요금제', 30000],
              ['집 인터넷', 22000]
            ]
          ],
          [
            '생활',
            [
              ['운동 이용권', 40000],
              ['정수기 렌탈', 20000],
              ['신문·잡지', 5000]
            ]
          ]
        ];
    var items = [],
      controls = [],
      flags = [],
      options = ['일할 자리가 필요해요', '차량이 있어요', '매장을 운영해요'];
    var state;
    try {
      state = JSON.parse(localStorage.getItem(key) || '{}') || {};
    } catch (e) {
      state = {};
    }
    var stage =
      typeof state.stage === 'number' && [0, 1, 2].indexOf(state.stage) >= 0
        ? state.stage
        : embedded
          ? 1
          : 0;
    function elem(tag, content, parent, cls) {
      var n = document.createElement(tag);
      if (content != null) n.textContent = content;
      if (cls) n.className = cls;
      parent.appendChild(n);
      return n;
    }
    function button(parent, title, action, primary) {
      var b = elem('button', title, parent, primary ? 'dk-main' : '');
      b.type = 'button';
      b.onclick = action;
      return b;
    }
    function money(n) {
      return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    }
    function number(input) {
      return Number(input.value.replace(/\D/g, '')) || 0;
    }
    function persist() {
      var values = controls.map(function (c) {
        return { on: c.box.checked, amount: number(c.input) };
      });
      try {
        localStorage.setItem(
          key,
          JSON.stringify({
            stage: stage,
            values: values,
            flags: flags.map(function (f) {
              return f.checked;
            })
          })
        );
      } catch (e) {}
    }
    var start = elem('section', null, root),
      form = elem('section', null, root),
      result = elem('section', null, root);
    var intro = embedded
      ? '숨은 생활비 10초 절약 진단기'
      : '숨은 고정비 10초 점검';
    var headline = elem(embedded ? 'h2' : 'h1', intro, start);
    elem('p', '매달 결제하는 항목을 골라 실제 월 요금을 넣어 보세요.', start);
    elem(
      'p',
      '개인정보를 수집하지 않습니다. 입력은 이 기기에 저장됩니다.',
      start,
      'dk-note'
    );
    button(
      start,
      '점검 시작',
      function () {
        show(1, true);
      },
      true
    );
    var formHead = elem(
      'h2',
      embedded ? intro : '매달 어떤 비용을 내세요?',
      form
    );
    elem(
      'p',
      '선택한 항목만 합산합니다. 월 요금은 직접 바꿀 수 있어요.',
      form,
      'dk-note'
    );
    var totalBox = elem('div', null, form, 'dk-summary');
    elem('span', '월 합계 ', totalBox);
    var totalNode = elem('strong', '0원', totalBox);
    totalNode.setAttribute('aria-live', 'polite');
    groups.forEach(function (group) {
      var fs = elem('fieldset', null, form);
      elem('legend', group[0], fs);
      group[1].forEach(function (it) {
        var ix = items.length,
          old = (Array.isArray(state.values) && state.values[ix]) || {};
        items.push(it);
        var row = elem('div', null, fs, 'dk-costrow'),
          lab = elem('label', null, row),
          box = elem('input', null, lab);
        box.type = 'checkbox';
        box.checked = old.on === true;
        lab.appendChild(document.createTextNode(it[0]));
        var side = elem('div', null, row),
          id = (embedded ? 'market-cost-' : 'fixed-cost-') + ix;
        var amountLabel = elem('label', '월 요금 (원)', side, 'dk-amountlabel');
        amountLabel.htmlFor = id;
        var input = elem('input', null, side, 'dk-amount');
        input.type = 'text';
        input.id = id;
        input.setAttribute('aria-label', it[0] + ' 월 요금 (원)');
        input.setAttribute('inputmode', 'numeric');
        input.autocomplete = 'off';
        var v =
          typeof old.amount === 'number' &&
          old.amount >= 0 &&
          old.amount <= 99999999999
            ? Math.floor(old.amount)
            : it[1];
        input.value = money(v);
        elem('small', '예시 기본값 ' + money(it[1]) + '원', side);
        controls.push({ box: box, input: input });
        box.onchange = updated;
        input.oninput = function () {
          var before = input.value,
            caret =
              input.selectionStart == null
                ? before.length
                : input.selectionStart;
          var digits = before.slice(0, caret).replace(/\D/g, '').length,
            raw = before.replace(/\D/g, '').slice(0, 11);
          input.value = raw ? money(Number(raw)) : '';
          var pos = 0;
          while (pos < input.value.length && digits > 0) {
            if (/[0-9]/.test(input.value.charAt(pos))) digits--;
            pos++;
          }
          try {
            input.setSelectionRange(pos, pos);
          } catch (e) {}
          updated();
        };
      });
    });
    if (embedded) {
      var profile = elem('fieldset', null, form);
      elem('legend', '해당하는 생활 조건', profile);
      options.forEach(function (s, i) {
        var l = elem('label', null, profile),
          b = elem('input', null, l);
        b.type = 'checkbox';
        b.checked = !!(state.flags && state.flags[i] === true);
        l.appendChild(document.createTextNode(s));
        b.onchange = persist;
        flags.push(b);
      });
    }
    var resultHead = elem('h2', '점검 결과', result),
      output = elem('div', null, result);
    output.setAttribute('aria-live', 'polite');
    var act = elem('div', null, result, 'dk-row');
    var note =
      '표시 금액은 예시이며 실제 요금은 각 서비스 기준입니다. 절약액은 이용 상황에 따라 달라집니다.';
    var copyStatus = elem('p', '', result);
    copyStatus.setAttribute('role', 'status');
    var summary = '';
    function selected() {
      return controls
        .map(function (c, i) {
          return {
            name: items[i][0],
            value: number(c.input),
            on: c.box.checked,
            index: i
          };
        })
        .filter(function (o) {
          return o.on;
        });
    }
    function sum(a) {
      return a.reduce(function (s, r) {
        return s + r.value;
      }, 0);
    }
    function updated() {
      totalNode.textContent = money(sum(selected())) + '원';
      persist();
    }
    function recommendations(rows) {
      var services = Array.prototype.slice.call(
        document.querySelectorAll('#s-life .lc')
      );
      if (embedded && services.length >= 4) {
        var order = [];
        function add(i) {
          if (order.indexOf(i) < 0) order.push(i);
        }
        if (
          rows.filter(function (r) {
            return r.index < 4;
          }).length >= 2
        )
          add(0);
        flags.forEach(function (f, i) {
          if (f.checked) add(i + 1);
        });
        [0, 1, 2, 3].forEach(add);
        return order.slice(0, 2).map(function (i) {
          var s = services[i],
            a = s.querySelector('.lgo'),
            code = s.querySelector('[data-copy]');
          return {
            name: s.querySelector('h3').textContent,
            desc:
              s.querySelector('.lb').textContent +
              (code ? ' · 추천 코드 ' + code.getAttribute('data-copy') : ''),
            url: a.href,
            cta: '조건 확인'
          };
        });
      }
      return [
        {
          name: '구독 이용 조건',
          desc: '영상·음악 멤버십의 이용 조건을 살펴보세요.',
          url: '#',
          cta: '구독 혜택 보기'
        },
        {
          name: '생활 큐레이션',
          desc: '일할 공간과 차량 등 생활 서비스의 신청 조건을 확인하세요.',
          url: '#',
          cta: '생활 혜택 보기'
        }
      ];
    }
    function draw(track) {
      output.textContent = '';
      copyStatus.textContent = '';
      var rows = selected(),
        m = sum(rows),
        annual = m * 12;
      var sorted = rows.slice().sort(function (a, b) {
        return a.value - b.value || a.index - b.index;
      });
      var trimmed = sorted.slice(0, embedded ? 2 : 1);
      var scenario = rows.length
        ? '지금 쓰는 ' +
          rows.length +
          '개 중 ' +
          trimmed.length +
          '개만 정리해도 1년에 약 ' +
          money(sum(trimmed) * 12) +
          '원'
        : '선택한 항목이 없어 월·연 합계가 0원입니다.';
      var ledger = elem('div', null, output, 'dk-ledger');
      elem('small', '월 합계', ledger);
      elem('strong', money(m) + '원', ledger, 'dk-total');
      elem('small', '연 합계', ledger);
      elem('strong', money(annual) + '원', ledger, 'dk-total');
      elem('p', scenario, output);
      if (rows.length)
        elem(
          'small',
          '월 요금이 낮은 항목부터 12개월 동안 정리한다고 가정했습니다. 대상 항목 · ' +
            trimmed
              .map(function (r) {
                return r.name;
              })
              .join(', '),
          output
        );
      rows.forEach(function (r) {
        var pct = m ? (r.value / m) * 100 : 0;
        elem(
          'p',
          r.name + ' · ' + money(r.value) + '원 (' + Math.round(pct) + '%)',
          output
        );
        var bar = elem('div', null, output, 'dk-bar');
        elem('i', null, bar).style.width = pct + '%';
      });
      elem('h3', '함께 볼 생활 혜택', output);
      var recs = recommendations(rows),
        cards = elem('div', null, output, 'dk-recs');
      recs.forEach(function (rec) {
        var c = elem('article', null, cards, 'dk-rec');
        elem('h3', rec.name, c);
        elem('p', rec.desc, c);
        var a = elem('a', rec.cta, c, 'dk-action');
        a.href = rec.url;
        if (rec.url === '#') {
          a.onclick = function (e) {
            e.preventDefault();
            copyStatus.textContent = '추천 링크 준비 중입니다.';
          };
        } else {
          a.target = '_blank';
          a.rel = 'sponsored noopener noreferrer';
          a.setAttribute('data-dk-service', rec.name);
        }
      });
      if (embedded)
        elem(
          'p',
          '추천 링크·코드를 통해 가입하거나 이용하면 일정 수수료를 제공받을 수 있습니다.',
          output,
          'dk-note'
        );
      summary =
        '월 합계 ' +
        money(m) +
        '원 / 연 합계 ' +
        money(annual) +
        '원\n' +
        scenario +
        '\n' +
        note;
      if (track && send)
        send('calc_result', {
          checked_count: rows.length,
          monthly_total: m,
          yearly_total: annual,
          recommended: recs
            .map(function (r) {
              return r.name;
            })
            .join(',')
        });
    }
    function copy() {
      function fallback() {
        var t = elem('textarea', summary, result);
        t.select();
        try {
          copyStatus.textContent = document.execCommand('copy')
            ? '결과를 복사했습니다.'
            : summary;
        } catch (e) {
          copyStatus.textContent = summary;
        }
        result.removeChild(t);
      }
      if (navigator.clipboard && navigator.clipboard.writeText)
        navigator.clipboard.writeText(summary).then(function () {
          copyStatus.textContent = '결과를 복사했습니다.';
        }, fallback);
      else fallback();
    }
    button(act, '결과 복사', copy, true);
    button(act, '다시 입력', function () {
      show(1, true);
    });
    button(
      form,
      '결과 보기',
      function () {
        show(2, true);
      },
      true
    );
    elem('p', note, result, 'dk-note dk-disclosure');
    function show(n, focus) {
      stage = n;
      start.hidden = n !== 0;
      form.hidden = n !== 1;
      result.hidden = n !== 2;
      if (n === 2) draw(focus);
      var heading = [headline, formHead, resultHead][n];
      heading.tabIndex = -1;
      if (onTitle) onTitle(heading);
      if (focus) {
        heading.focus();
        heading.scrollIntoView({ block: 'nearest' });
      }
      updated();
    }
    if (!embedded) {
      var reset = button(root, '초기화', function () {
        controls.forEach(function (c, i) {
          c.box.checked = false;
          c.input.value = money(items[i][1]);
        });
        show(0, true);
        try {
          localStorage.removeItem(key);
        } catch (e) {}
      });
      reset.setAttribute('class', 'dk-reset');
    }
    show(stage, false);
  }
})();
