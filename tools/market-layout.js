(function () {
  'use strict';
  var allTab = document.getElementById('tab-b');
  var homeTab = document.getElementById('tab-a');
  var input = document.getElementById('q');
  var rail = document.querySelector('.reels .rail');
  var prev = document.getElementById('mk-prev');
  var next = document.getElementById('mk-next');
  function resetSearch() {
    if (input.value) document.getElementById('qc').click();
    var selected = document.querySelector('.chip[aria-pressed="true"]');
    if (selected && selected.getAttribute('data-cat') !== 'all') document.querySelector('.chip[data-cat="all"]').click();
  }
  function choose(category, focusSearch) {
    allTab.click();
    resetSearch();
    var chip = document.querySelector('.chip[data-cat="' + category + '"]');
    if (chip) chip.click();
    if (focusSearch) {
      input.focus();
      document.querySelector('.tools').scrollIntoView({block:'start'});
    }
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-mk-category]'), function (button) {
    button.addEventListener('click', function () { choose(button.getAttribute('data-mk-category'), false); });
  });
  document.getElementById('mk-search').addEventListener('click', function () { choose('all', true); });
  homeTab.addEventListener('click', function () {
    resetSearch();
    window.scrollTo(0,0);
  });
  document.querySelector('.site .brand').addEventListener('click', function (e) {
    e.preventDefault(); homeTab.click();
  });
  Array.prototype.forEach.call(document.querySelectorAll('.mk-cover a[href^="#s-"]'), function (a) {
    a.addEventListener('click', function () {
      resetSearch();
      var section = document.getElementById(a.getAttribute('href').slice(1));
      if (section) window.setTimeout(function () { section.scrollIntoView({block:'start'}); }, 0);
    });
  });
  function position() {
    prev.disabled = rail.scrollLeft <= 1;
    next.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
  }
  function advance(sign) {
    var card = rail.firstElementChild;
    var step = card ? card.getBoundingClientRect().width + parseFloat(getComputedStyle(rail).columnGap || '0') : rail.clientWidth;
    var count = Math.max(1, Math.floor(rail.clientWidth / step));
    rail.scrollBy({left: sign * step * count, behavior:window.matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'});
  }
  prev.addEventListener('click', function () { advance(-1); });
  next.addEventListener('click', function () { advance(1); });
  rail.addEventListener('scroll',position);
  window.addEventListener('resize',position);
  homeTab.addEventListener('click',position);
  position();
}());

(function () {
  'use strict';

  var catalog = document.getElementById('d');
  var search = document.getElementById('mk-search');
  var reels = document.getElementById('s-reels');
  var canonical = document.querySelector('link[rel="canonical"]');
  if (!catalog || !search || !reels || !canonical) return;
  var homeUrl = canonical.href.split('#')[0];
  var storageKey = 'dokkaebi-saved-v1';
  var products = Object.create(null);
  JSON.parse(catalog.textContent).forEach(function (item) { products[item.id] = item; });
  var ids = read();
  var fallbackTargets = [];
  var dialogTop = 0;
  var priorOverflow = '';
  var openedFrom = null;
  var afterClose = null;
  var historyOwned = false;
  var closing = false;
  var dayLength = 86400000;
  var kstOffset = 9 * 3600000;
  var picked = [
    ['bm-fleece-blanket', '극세사 담요', '소파나 책상 옆에 둘 담요를 찾을 때 살펴보세요.'],
    ['bm-touch-gloves', '스마트폰 터치 방한 장갑', '외출할 때 쓸 장갑이라면 손 크기와 터치 부분을 확인해 보세요.'],
    ['bm-mini-tree', '탁상용 미니 트리', '책상 위를 꾸미기 전에 받침까지 놓을 자리를 재 보세요.'],
    ['bm-bubble-wrap', '창문 단열 에어캡', '창 한 칸부터 붙여 보고 싶다면 유리 면의 너비를 재 보세요.'],
    ['bm-water-heating-mat', '싱글 온수매트', '매트를 놓을 자리와 조절기를 둘 위치를 먼저 살펴보세요.'],
    ['bm-silicone-container-s', '실리콘 밀폐용기 세트', '냉장고 한 칸을 정리한다면 선반 높이와 용기 크기를 대조해 보세요.'],
    ['bm-hoppang', '단팥·피자 호빵', '간식 고르기 전에 구성과 보관 방법을 확인해 보세요.']
  ].filter(function (pick) { return products[pick[0]]; });
  var symbols = {
    save: '<path d="M6 4h12v16l-6-4-6 4z"/>',
    share: '<path d="M12 15V3m-4 4 4-4 4 4M7 10H5v11h14V10h-2"/>'
  };

  function make(tag, parent, cls, value) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value) node.textContent = value;
    parent.appendChild(node);
    return node;
  }
  function icon(button, name) {
    button.insertAdjacentHTML('afterbegin', '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + symbols[name] + '</svg>');
  }
  function control(parent, name, cls, action) {
    var b = make('button', parent, 'mv-button' + (cls ? ' ' + cls : ''), name);
    b.type = 'button';
    b.addEventListener('click', action);
    return b;
  }
  function status(parent) {
    var s = make('span', parent, 'mv-status');
    s.setAttribute('role', 'status');
    return s;
  }
  function read() {
    try {
      var list = JSON.parse(window.localStorage.getItem(storageKey) || '[]');
      if (Array.isArray(list)) return list.filter(function (id, i) {
        return typeof id === 'string' && !!products[id] && list.indexOf(id) === i;
      });
    } catch (err) {}
    return [];
  }
  function write() {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(ids));
      return true;
    } catch (err) {
      return false;
    }
  }
  function productHash(id) { return '#p=' + encodeURIComponent(id); }
  function photo(parent, cls, item) {
    var frame = make('span', parent, cls, item.title.charAt(0));
    frame.setAttribute('aria-hidden', 'true');
    if (item.imgs && item.imgs[0]) {
      var image = make('img', frame);
      image.alt = '';
      image.loading = 'lazy';
      image.addEventListener('error', function () { if (image.parentNode) image.parentNode.removeChild(image); });
      image.src = item.imgs[0];
    }
  }
  function share(item, wrapper, msg) {
    var url = homeUrl + (item ? productHash(item.id) : '');
    var data = { title: item ? item.title + ' · 도깨비 시장' : '명당 도깨비 시장', url: url };
    var old = wrapper.querySelector('.mv-share-input');
    if (old) old.remove();
    msg.textContent = '';
    function copyBySelection() {
      if (!wrapper.isConnected) return;
      var field = make('input', wrapper, 'mv-share-input');
      field.readOnly = true;
      field.value = url;
      field.setAttribute('aria-label', '공유할 주소');
      var prior = document.activeElement;
      field.focus();
      field.select();
      var copied = false;
      try { copied = document.execCommand('copy'); } catch (err) {}
      if (copied) {
        field.remove();
        if (prior) prior.focus();
        msg.textContent = '링크를 복사했습니다.';
      } else msg.textContent = '주소가 선택됐어요. 복사해서 보내세요.';
    }
    function copy() {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(url).then(function () { msg.textContent = '링크를 복사했습니다.'; }, copyBySelection);
      } else copyBySelection();
    }
    if (location.protocol === 'https:' && typeof navigator.share === 'function') {
      try {
        navigator.share(data).then(function () {}, function (err) {
          if (!err || err.name !== 'AbortError') copy();
        });
      } catch (err) { copy(); }
    } else copy();
  }

  var toggle = control(search.parentNode, '', 'mv-shelf-toggle', function () { openShelf(false); });
  toggle.setAttribute('aria-haspopup', 'dialog');
  toggle.setAttribute('aria-controls', 'mv-saved-dialog');
  icon(toggle, 'save');
  make('span', toggle, '', '보관함');
  var count = make('span', toggle, 'mv-count');
  count.setAttribute('aria-hidden', 'true');

  var dialog = make('dialog', document.body, 'mv-dialog');
  dialog.id = 'mv-saved-dialog';
  dialog.setAttribute('aria-labelledby', 'mv-saved-title');
  dialog.setAttribute('aria-modal', 'true');
  var head = make('div', dialog, 'mv-dialog-head');
  var title = make('h2', head, '', '내 보관함');
  title.id = 'mv-saved-title';
  var closeButton = control(head, '닫기', '', function () { closeShelf(); });
  var hint = make('p', dialog, '', '상품을 보관하면 이 브라우저에서 다시 볼 수 있어요.');
  var shelfStatus = status(dialog);
  var shelfList = make('ul', dialog, 'mv-saved-list');

  function isOpen() { return dialog.hasAttribute('open'); }
  function drawShelf() {
    count.textContent = String(ids.length);
    count.hidden = !ids.length;
    toggle.setAttribute('aria-label', ids.length ? '내 보관함, ' + ids.length + '가지' : '내 보관함');
    Array.prototype.forEach.call(document.querySelectorAll('[data-mv-save]'), function (b) {
      var on = ids.indexOf(b.getAttribute('data-mv-save')) !== -1;
      b.setAttribute('aria-pressed', String(on));
      b.querySelector('span').textContent = on ? '보관함에 담김' : '보관하기';
    });
    if (!isOpen()) return;
    var selected = document.activeElement;
    var focusedId = selected && selected.getAttribute('data-mv-remove');
    shelfList.textContent = '';
    hint.textContent = ids.length ? '이 브라우저에 보관한 상품입니다.' : '아직 보관한 상품이 없어요. 상품에서 보관하기를 눌러 보세요.';
    ids.forEach(function (id) {
      var item = products[id];
      var li = make('li', shelfList);
      photo(li, 'mv-saved-image', item);
      var link = make('a', li, '', item.title);
      link.href = productHash(id);
      link.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        closeShelf(function () { location.hash = productHash(id); });
      });
      var remove = control(li, '빼기', '', function () { save(item, shelfStatus); });
      remove.setAttribute('aria-label', item.title + ' 보관함에서 빼기');
      remove.setAttribute('data-mv-remove', id);
    });
    if (focusedId) {
      var buttons = shelfList.querySelectorAll('[data-mv-remove]');
      var same = Array.prototype.filter.call(buttons, function (b) { return b.getAttribute('data-mv-remove') === focusedId; })[0];
      (same || buttons[0] || closeButton).focus();
    }
  }
  function save(item, msg) {
    var removing = ids.indexOf(item.id) !== -1;
    if (removing) ids = ids.filter(function (id) { return id !== item.id; });
    else ids.unshift(item.id);
    var persistent = write();
    drawShelf();
    msg.textContent = !persistent ? '이 페이지가 열려 있는 동안만 반영됩니다.' : removing ? '보관함에서 뺐습니다.' : '보관함에 담았습니다.';
  }
  function openShelf(restoring) {
    if (isOpen()) return;
    openedFrom = toggle;
    dialogTop = window.pageYOffset;
    priorOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    shelfStatus.textContent = '';
    if (typeof dialog.showModal === 'function') dialog.showModal();
    else {
      dialog.setAttribute('role', 'dialog');
      dialog.setAttribute('open', '');
      dialog.classList.add('mv-fallback-dialog');
      fallbackTargets = Array.prototype.filter.call(document.body.children, function (node) {
        return node !== dialog && node.tagName !== 'SCRIPT' && !node.hasAttribute('inert');
      });
      fallbackTargets.forEach(function (node) { node.setAttribute('inert', ''); });
    }
    historyOwned = restoring;
    if (!restoring) try {
      window.history.pushState({ mvShelf: true }, '', location.href);
      historyOwned = true;
    } catch (err) {}
    drawShelf();
    closeButton.focus();
  }
  function dismissShelf() {
    if (typeof dialog.close === 'function') dialog.close();
    else {
      dialog.removeAttribute('open');
      dialog.classList.remove('mv-fallback-dialog');
      fallbackTargets.forEach(function (node) { node.removeAttribute('inert'); });
      fallbackTargets = [];
    }
    document.body.style.overflow = priorOverflow;
    if (openedFrom) openedFrom.focus();
    window.scrollTo(0, dialogTop);
    closing = false;
    historyOwned = false;
    var next = afterClose;
    afterClose = null;
    if (next) next();
  }
  function closeShelf(next) {
    if (!isOpen() || closing) return;
    afterClose = next;
    if (historyOwned && history.state && history.state.mvShelf) {
      closing = true;
      history.back();
    } else dismissShelf();
  }
  dialog.addEventListener('cancel', function (e) { e.preventDefault(); closeShelf(); });
  dialog.addEventListener('click', function (e) {
    if (e.target !== dialog) return;
    var bounds = dialog.getBoundingClientRect();
    if (e.clientX < bounds.left || e.clientX > bounds.right || e.clientY < bounds.top || e.clientY > bounds.bottom) closeShelf();
  });
  dialog.addEventListener('keydown', function (e) {
    if (!dialog.classList.contains('mv-fallback-dialog')) return;
    if (e.key === 'Escape') { e.preventDefault(); closeShelf(); }
    if (e.key !== 'Tab') return;
    var list = dialog.querySelectorAll('a[href],button:not([disabled])');
    if (e.shiftKey && dialog.querySelector(':focus') === list[0]) { e.preventDefault(); list[list.length - 1].focus(); }
    else if (!e.shiftKey && dialog.querySelector(':focus') === list[list.length - 1]) { e.preventDefault(); list[0].focus(); }
  });
  window.addEventListener('popstate', function (e) {
    if (isOpen() && !(e.state && e.state.mvShelf)) dismissShelf();
    else if (!isOpen() && e.state && e.state.mvShelf) openShelf(true);
  });
  window.addEventListener('storage', function (e) {
    if (e.key === storageKey || e.key === null) { ids = read(); drawShelf(); }
  });
  drawShelf();

  function itemActions(parent, item) {
    var bar = make('div', parent, 'mk-visit mv-product-actions');
    var saveButton = control(bar, '', '', function () { save(item, msg); });
    saveButton.setAttribute('data-mv-save', item.id);
    icon(saveButton, 'save');
    make('span', saveButton);
    var shareButton = control(bar, '상품 공유', '', function () { share(item, bar, msg); });
    icon(shareButton, 'share');
    var msg = status(bar);
    drawShelf();
    return bar;
  }
  var sheet = document.getElementById('dk-panel');
  if (sheet && 'MutationObserver' in window) {
    new MutationObserver(function () {
      var item = products[sheet.getAttribute('data-dk-sheet-item')];
      if (item && !sheet.querySelector('.mv-product-actions')) itemActions(sheet, item);
    }).observe(sheet, { attributes: true, attributeFilter: ['data-dk-sheet-item'] });
  }
  var detail = document.getElementById('dh');
  function showDetailActions() {
    var panel = document.getElementById('dv');
    if (!detail || !panel || panel.hidden || location.hash.indexOf('#p=') !== 0) return;
    var item;
    try { item = products[decodeURIComponent(location.hash.slice(3))]; } catch (err) {}
    var old = panel.querySelector('.mv-product-actions');
    if (old) old.remove();
    if (item) detail.parentNode.insertBefore(itemActions(detail.parentNode, item), detail.nextSibling);
  }
  window.addEventListener('hashchange', showDetailActions);
  showDetailActions();

  var shareLane = document.querySelector('.mk-cover .mk-under');
  if (shareLane) {
    var shareMarket = control(shareLane, '시장 공유', 'mv-share-market', function () { share(null, shareLane, marketStatus); });
    icon(shareMarket, 'share');
    var marketStatus = status(shareLane);
  }
  if (picked.length) {
    var feature = document.createElement('section');
    feature.className = 'mk-visit mv-feature';
    feature.setAttribute('aria-labelledby', 'mv-feature-title');
    reels.parentNode.insertBefore(feature, reels.nextSibling);
    var shownDay = -1;
    function pickForToday() {
      var day = Math.floor((Date.now() + kstOffset) / dayLength);
      if (day === shownDay) return;
      shownDay = day;
      var pick = picked[day % picked.length];
      feature.textContent = '';
      var box = make('div', feature, 'mv-feature-panel');
      photo(box, 'mv-feature-image', products[pick[0]]);
      var copy = make('div', box);
      make('h2', copy, '', '도깨비의 오늘 추천').id = 'mv-feature-title';
      make('h3', copy, '', pick[1]);
      make('p', copy, '', pick[2]);
      var preview = make('a', box, 'mv-button mv-primary', '상품 살펴보기');
      preview.href = productHash(pick[0]);
      preview.setAttribute('data-dk-preview', pick[0]);
    }
    function atMidnight() {
      pickForToday();
      var delay = dayLength - ((Date.now() + kstOffset) % dayLength);
      window.setTimeout(atMidnight, delay + 100);
    }
    atMidnight();
    document.addEventListener('visibilitychange', function () { if (!document.hidden) pickForToday(); });
  }
}());

(function () {
  'use strict';

  var cover = document.querySelector('.mk-cover');
  var canonical = document.querySelector('link[rel="canonical"]');
  var config = document.querySelector('meta[name="dokkaebi-counter"]');
  if (!cover || !canonical) return;

  var localKey = 'dokkaebi-preview-views-v1';
  var visitorKey = 'dokkaebi-visitor-day-v1';
  var traffic = document.createElement('div');
  traffic.className = 'mk-traffic';
  traffic.setAttribute('aria-label', '시장 방문 통계');
  cover.appendChild(traffic);
  var list = document.createElement('dl');
  traffic.appendChild(list);

  function metric(label, initial, missing) {
    var pair = document.createElement('div');
    var term = document.createElement('dt');
    var value = document.createElement('dd');
    term.textContent = label;
    value.textContent = initial;
    if (missing) value.setAttribute('data-missing', '');
    pair.appendChild(term);
    pair.appendChild(value);
    list.appendChild(pair);
    return { pair: pair, value: value };
  }
  function setValue(cell, value) {
    cell.value.textContent = value;
    cell.value.removeAttribute('data-missing');
  }
  var total = metric('전체 조회', '—', true);
  var today = metric('오늘 방문', '—', true);
  var local = metric('이 브라우저 조회', '—', true);
  var info = document.createElement('details');
  info.className = 'mk-traffic-detail';
  var summary = document.createElement('summary');
  summary.textContent = '집계 기준';
  var note = document.createElement('p');
  note.textContent = '전체 집계를 연결하기 전까지 이 브라우저에서 연 횟수가 표시됩니다.';
  info.appendChild(summary);
  info.appendChild(note);
  traffic.appendChild(info);

  function endpoint() {
    if (!config || !config.content || !window.fetch || !window.URL || location.protocol !== 'https:') return null;
    try {
      var configured = new URL(config.content);
      var origin = new URL(canonical.href).origin;
      if (location.origin === origin && configured.protocol === 'https:' &&
        !configured.username && !configured.password && !configured.search && !configured.hash &&
        configured.pathname === '/counter') return configured.href;
    } catch (err) {}
    return null;
  }
  function kstDay() {
    return new Date(Date.now() + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);
  }
  function token() {
    if (!window.crypto || !window.crypto.getRandomValues) return null;
    try {
      var bytes = window.crypto.getRandomValues(new Uint8Array(16));
      return Array.prototype.map.call(bytes, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    } catch (err) { return null; }
  }
  function visitor() {
    try {
      var day = kstDay();
      var prior = localStorage.getItem(visitorKey) || '';
      if (prior.indexOf(day + ':') === 0 && /^[a-f0-9]{32}$/.test(prior.slice(11))) return prior.slice(11);
      var id = token();
      if (!id) return null;
      localStorage.setItem(visitorKey, day + ':' + id);
      return id;
    } catch (err) { return null; }
  }
  function validCount(n) {
    return typeof n === 'number' && isFinite(n) && Math.floor(n) === n && n >= 0 && n <= 9007199254740991;
  }
  function format(n) { return n.toLocaleString('ko-KR'); }
  function recordLocal() {
    try {
      var previous = parseInt(localStorage.getItem(localKey) || '0', 10);
      var n = validCount(previous) && previous < 9007199254740991 ? previous + 1 : 1;
      localStorage.setItem(localKey, String(n));
      setValue(local, format(n));
    } catch (err) { local.pair.hidden = true; }
  }
  function report(url, body, attempt) {
    var controller = typeof AbortController === 'function' ? new AbortController() : null;
    var deadline;
    var options = {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body,
      credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store'
    };
    if (controller) {
      options.signal = controller.signal;
      deadline = window.setTimeout(function () { controller.abort(); }, 4000);
    }
    return window.fetch(url, options).then(function (response) {
      if (!response.ok) {
        var err = new Error('집계 서버 응답 오류');
        err.permanent = response.status >= 400 && response.status < 500 && response.status !== 429;
        throw err;
      }
      return response.json();
    }).then(function (data) {
      window.clearTimeout(deadline);
      if (!data || !validCount(data.totalViews) || !validCount(data.todayVisitors) ||
        data.todayVisitors > data.totalViews || !/^\d{4}-\d{2}-\d{2}$/.test(data.day)) {
        note.textContent = '전체 집계 값을 확인할 수 없습니다.';
        return;
      }
      setValue(total, format(data.totalViews));
      setValue(today, format(data.todayVisitors));
      local.pair.hidden = true;
      note.textContent = '전체 조회는 집계 연결 후 열린 페이지 횟수입니다. 오늘 방문은 한국시간 기준 브라우저별 하루 한 번이며, 여러 기기는 각각 세어집니다.';
    }).catch(function (err) {
      window.clearTimeout(deadline);
      if (attempt === 1 && !err.permanent) return report(url, body, 2);
      note.textContent = local.pair.hidden ? '전체 집계에 연결할 수 없습니다.' : '전체 집계에 연결할 수 없어 이 브라우저에서 연 횟수를 표시합니다.';
    });
  }
  function start() {
    if (document.visibilityState === 'hidden' || document.prerendering) return;
    document.removeEventListener('visibilitychange', start);
    document.removeEventListener('prerenderingchange', start);
    var url = endpoint();
    var viewId = url ? token() : null;
    if (!url || !viewId) { recordLocal(); return; }
    local.pair.hidden = true;
    note.textContent = '전체 집계에 연결하는 중입니다.';
    report(url, JSON.stringify({ viewId: viewId, visitorId: visitor() }), 1).then(function () {
      if (total.value.hasAttribute('data-missing')) {
        local.pair.hidden = false;
        recordLocal();
        if (!local.pair.hidden) note.textContent = '전체 집계에 연결할 수 없어 이 브라우저에서 연 횟수를 표시합니다.';
      }
    });
  }
  document.addEventListener('visibilitychange', start);
  document.addEventListener('prerenderingchange', start);
  start();
}());
