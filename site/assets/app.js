/* 학원 가는 길 · app.js — 브라우저에서 도는 것 전부 (API 키는 여기 없다: 읽는 파일은 모두 미리 만든 JSON).

   1. 공통      fetch 15초 제한, localStorage, 측정 주가 9일 넘게 묵으면 맨 위 알림
   2. 학교 찾기  화면에 알리는 상태 — 불러오는 중 · 느림(3.5초 뒤 “평소보다 느립니다”) · 실패(“다시 시도” 버튼) ·
                맞는 학교 없음(빈 결과) · 걸어갈 거리에 학원 없음 · 위치 권한 거부 · 5km 안에 학교 없음
   3. 이제 할 일 물어볼 것 복사 · 보내기 · 이 길만 인쇄 · 해 본 것 체크(학교 목록에 ‘확인 2/3’)
   4. 목록 고르기 종목 · 순서 · 성인 대상 빼기 · 처음 불린 곳 → 조건에 맞는 학원이 없으면 그렇게 알림 · 학교 저장
   5. 3D 지도    정문에서 학원까지 따라 걷기 — 느림(4초) · 실패(“다시 시도” 버튼, 약도와 표는 그대로) */

/* ===== 1. 공통 ===== */
/* 모든 페이지가 먼저 쓰는 작은 공통 부분.
   브라우저에는 API 키가 없다: 여기서 읽는 파일은 전부 미리 만들어 둔 JSON이다.
   - HG.getJSON : 15초 제한을 둔 fetch (느림·실패를 화면에 알리려고)
   - HG.store   : localStorage (저장한 학교, 해 본 일). 막혀 있으면 null
   - 측정 주가 9일 넘게 묵었으면 화면 맨 위에 알린다 */
(function () {
  'use strict';
  var HG = window.HG = {
    B: document.body.dataset.base || '',
    WEEK: document.body.dataset.week,
    $: function (s, r) { return (r || document).querySelector(s); },
    $$: function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); },
    esc: function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); },
    getJSON: function (url, ms) {
      var ctl = new AbortController(), t = setTimeout(function () { ctl.abort(); }, ms || 15000);
      return fetch(url, { signal: ctl.signal }).then(function (r) {
        clearTimeout(t);
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      });
    },
    store: function (k, v) {
      try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; }
    }
  };
  /* 오래된 측정 주 알림: 주간 갱신이 9일 넘게 반영되지 않았을 때 */
  var el = HG.$('#stale');
  if (el && HG.WEEK) {
    var days = (Date.now() - new Date(HG.WEEK + 'T00:00:00+09:00').getTime()) / 864e5;
    if (days > 9.5) { el.hidden = false; el.textContent = '지금 보이는 AI 답변은 ' + HG.WEEK + ' 주 측정분입니다. 새 주 측정이 아직 반영되지 않았습니다.'; }
  }
})();

/* ===== 2. 학교 찾기와 상태 알림 (첫 화면) ===== */
/* 첫 화면: 학교 찾기, 내 위치에서 가까운 학교, 저장한 학교의 새 학원.
   화면에 알리는 상태: 불러오는 중 · 느림(3.5초) · 실패(다시 시도 버튼) · 맞는 학교 없음 ·
   걸어갈 거리에 학원 없음 · 위치 권한 거부 · 5km 안에 학교 없음 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, esc = HG.esc, B = HG.B;
  var q = $('#q'); if (!q) return;
  var state = $('#findState'), hits = $('#hits'), DATA = null, loading = null;
  var norm = function (s) { return s.replace(/\s+/g, '').replace(/초등학교$/, '초').toLowerCase(); };
  function say(text, err) { state.className = err ? 'state err' : 'state'; state.textContent = text; }

  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (loading) return loading;
    say('학교 목록을 불러오는 중입니다…');
    var slow = setTimeout(function () { say('학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…'); }, 3500);
    loading = HG.getJSON(B + '/data/schools.json').then(function (d) {
      clearTimeout(slow);
      DATA = d.schools.map(function (s) { return { id: s[0], name: s[1], where: s[2], lat: s[3], lon: s[4], n: s[5], k: norm(s[1]) }; });
      return DATA;
    }).catch(function (e) {
      clearTimeout(slow); loading = null;
      state.className = 'state err';
      state.innerHTML = '학교 목록을 불러오지 못했습니다. 연결을 확인하고 <button type="button" class="btn" id="retry">다시 시도</button> 하거나 <a href="' + B + '/r/">지역 목록</a>에서 골라 주세요.';
      $('#retry').onclick = run;
      throw e;
    });
    return loading;
  }
  function show(list, note) {
    hits.innerHTML = list.map(function (s) {
      var href = s.n ? B + '/s/' + s.id + '/' : '#';
      return '<li><a href="' + href + '"' + (s.n ? '' : ' data-empty="' + esc(s.name) + '"') + '><span><b>' + esc(s.name) + '</b> <small>' + esc(s.where) + (s.d ? ' · ' + Math.round(s.d) + 'm' : '') + '</small></span><small>' + (s.n ? 'AI 추천 학원 ' + s.n + '곳' : '걸어갈 거리에 없음') + '</small></a></li>';
    }).join('');
    say(note);
  }
  function run() {
    var v = norm(q.value);
    if (v.length < 2) { hits.innerHTML = ''; say('학교 이름을 두 글자 이상 넣으면 바로 찾습니다.'); return; }
    load().then(function (D) {
      var m = D.filter(function (s) { return s.k.indexOf(v) >= 0; }).sort(function (a, b) { return (b.n > 0) - (a.n > 0) || a.name.length - b.name.length; });
      if (!m.length) { hits.innerHTML = ''; say('“' + q.value + '”와 맞는 초등학교가 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'); return; }
      show(m.slice(0, 8), m.length > 8 ? m.length + '곳 중 8곳입니다. 이름을 더 넣으면 줄어듭니다.' : m.length + '곳을 찾았습니다.');
    }).catch(function () {});
  }
  q.addEventListener('input', run);
  q.addEventListener('focus', function () { load().catch(function () {}); }, { once: true });
  hits.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-empty]'); if (!a) return;
    e.preventDefault();
    say(a.dataset.empty + ': 정문에서 1.2km 안에 이번 주 AI가 이름 부른 학원 가운데 위치를 찾은 곳이 없습니다. 측정 지역 밖이거나, AI가 부른 곳이 멀리 있습니다.');
  });

  /* 내 위치에서 가까운 학교 (좌표는 기기 밖으로 나가지 않는다) */
  $('#near').addEventListener('click', function () {
    if (!navigator.geolocation) { say('이 브라우저는 위치를 알려 주지 않습니다. 학교 이름으로 찾아 주세요.', true); return; }
    say('위치를 확인하는 중입니다…');
    navigator.geolocation.getCurrentPosition(function (pos) {
      load().then(function (D) {
        var la = pos.coords.latitude, lo = pos.coords.longitude, kx = 111320 * Math.cos(la * Math.PI / 180);
        var m = D.map(function (s) { return Object.assign({}, s, { d: Math.hypot((s.lon - lo) * kx, (s.lat - la) * 110540) }); })
          .sort(function (a, b) { return a.d - b.d; }).slice(0, 5);
        if (m[0].d > 5000) { hits.innerHTML = ''; say('5km 안에 자료가 있는 초등학교가 없습니다.'); return; }
        show(m, '가까운 초등학교 ' + m.length + '곳입니다. 위치는 이 기기 안에서만 썼습니다.');
      }).catch(function () {});
    }, function () { say('위치를 받지 못했습니다. 권한을 허용하거나 학교 이름으로 찾아 주세요.', true); }, { timeout: 8000 });
  });

  /* 다시 온 사람: 저장한 학교에 지난번 뒤로 새로 불린 학원이 있는지 */
  var sv = HG.store('hg.school'), box = $('#saved');
  if (sv && box) {
    box.hidden = false;
    box.innerHTML = '<b>저장한 학교: <a href="' + B + '/s/' + sv.id + '/">' + esc(sv.name) + '</a></b><p class="state" id="svState">이번 주 목록과 견주는 중입니다…</p>' +
      '<p><a class="btn" href="' + B + '/s/' + sv.id + '/next.ics">다음 측정일 달력에 넣기</a></p>';
    HG.getJSON(B + '/data/s/' + sv.id + '.json').then(function (d) {
      var old = {}; (sv.pids || []).forEach(function (p) { old[p] = 1; });
      var fresh = d.places.filter(function (p) { return !old[p[0]]; });
      $('#svState').textContent = d.week === sv.week ? '저장한 주(' + sv.week + ')와 같은 측정분입니다. 새 주 측정이 나오면 이 자리에 새로 불린 학원이 뜹니다. 지금 걸어갈 수 있는 학원 ' + d.places.length + '곳.'
        : (fresh.length ? '저장한 뒤 새로 불린 학원 ' + fresh.length + '곳: ' + fresh.slice(0, 4).map(function (p) { return p[1]; }).join(', ') + (fresh.length > 4 ? ' 외' : '') : '저장한 뒤 새로 불린 학원은 없습니다. 지금 ' + d.places.length + '곳.');
    }).catch(function () { $('#svState').className = 'state err'; $('#svState').textContent = '이번 주 목록을 불러오지 못했습니다. 학교 이름을 눌러 직접 확인해 주세요.'; });
  }
})();

/* ===== 3. 이제 할 일 (길마다) ===== */
/* 결과를 본 뒤 화면에서 바로 이어서 하는 일.
   길 하나(article.walk)마다 ‘이제 할 일’ 버튼이 있다 (site/templates/_m.html 의 walk 매크로).

   1. [data-map]   3D 지도에서 정문→학원을 따라 걷기            → 아래 5
   2. [data-copy]  이 길의 숫자로 만든 ‘물어볼 것’을 주소와 함께 복사 (상담 때 붙여 넣기)
   3. a[href^="https://map.kakao.com/link/to/"]  카카오맵 길찾기로 넘어가기 (링크라 스크립트 없음)
   4. [data-share] 휴대폰 공유 창으로 이 길 보내기 (없으면 주소 복사) · [data-print] 이 길만 한 장 인쇄
   5. .todo        ‘같이 걸어 봤다 · 건너는 곳을 정했다 · 셔틀을 물어봤다’ 체크 → 이 기기에 기억(hg.todo)
                   → 학교 목록의 같은 학원 줄에 ‘확인 2/3’ 표시 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$;

  function walkUrl(art) {            /* 복사·공유에 붙는 주소: 그 길이 있는 학원 페이지의 그 자리 */
    if (art && art.dataset.url) return new URL(art.dataset.url, location.href).href;
    return location.origin + location.pathname + (art ? '#' + art.id : '');
  }
  function copy(text) { return navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject(); }

  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-copy-text]');             /* 먼저 고칠 자리: 건의 문구 복사 (학교 페이지) */
    if (c) {
      copy(c.dataset.copyText).then(function () { c.textContent = '복사했습니다 — 건의 글에 붙여 넣으세요'; },
        function () { c.textContent = '복사하지 못했습니다'; });
      return;
    }
    var s = e.target.closest('[data-send]');                  /* 학교 페이지: 이 학교의 결과 한 줄을 주소와 함께 보내기 */
    if (s) {
      var here = location.origin + location.pathname;
      if (navigator.share) navigator.share({ title: document.title, text: s.dataset.send, url: here }).catch(function () {});
      else copy(s.dataset.send + ' ' + here).then(function () { s.textContent = '문장과 주소를 복사했습니다'; }, function () { s.textContent = here; });
      return;
    }
    var b = e.target.closest('[data-copy],[data-share],[data-print]'); if (!b) return;
    var art = b.closest('.walk'), url = walkUrl(art);

    if (b.hasAttribute('data-copy')) {                       /* 2. 물어볼 것 복사 */
      var text = $$('.tips li', art).map(function (li) { return '- ' + li.textContent; }).join('\n') + '\n' + url;
      copy(text).then(function () { b.textContent = '복사했습니다 — 상담 메모에 붙여 넣으세요'; },
        function () { b.textContent = '복사하지 못했습니다. 위 글을 길게 눌러 직접 복사해 주세요'; });

    } else if (b.hasAttribute('data-share')) {               /* 4. 보내기 */
      if (navigator.share) navigator.share({ title: b.dataset.share, text: b.dataset.share, url: url }).catch(function () {});
      else copy(url).then(function () { b.textContent = '주소를 복사했습니다'; }, function () { b.textContent = url; });

    } else {                                                 /* 4. 이 길만 인쇄 */
      var sec = art.closest('section');
      document.body.classList.add('printing'); art.classList.add('print-me'); if (sec) sec.classList.add('print-sec');
      window.print();
      setTimeout(function () { document.body.classList.remove('printing'); art.classList.remove('print-me'); if (sec) sec.classList.remove('print-sec'); }, 500);
    }
  });

  /* 5. 해 본 일 체크 (이 기기에만 저장) */
  var TODO = HG.store('hg.todo') || {};
  $$('.todo[data-todo]').forEach(function (box) {
    box.hidden = false;
    var key = box.dataset.todo, have = TODO[key] || [];
    $$('input', box).forEach(function (c) {
      c.checked = have.indexOf(c.value) >= 0;
      c.addEventListener('change', function () {
        TODO[key] = $$('input', box).filter(function (x) { return x.checked; }).map(function (x) { return x.value; });
        HG.store('hg.todo', TODO);
      });
    });
  });
  /* 학교 목록: 이미 확인한 길에 ‘확인 n/3’ */
  $$('li[data-key]').forEach(function (li) {
    var n = (TODO[li.dataset.key] || []).length; if (!n) return;
    var t = document.createElement('span'); t.className = 'done'; t.textContent = n >= 3 ? '확인 끝' : '확인 ' + n + '/3';
    $('.nm', li).after(t);
  });
})();

/* ===== 4. 목록 고르기 (학교 페이지) ===== */
/* 학교 페이지: 고른 조건에 따라 학원 목록이 바뀐다.
   종목(칩) · 순서(가까운 순 / 위험 구간 짧은 순 / AI가 많이 부른 순) · 성인 대상 빼기 · 4주 만에 처음 불린 곳만 · 4주 내내 불린 곳만.
   조건에 맞는 곳이 없으면 그렇게 알린다. ‘이 학교 저장’은 이번 주 목록을 기기에 기억해 다음 주에 새 학원만 알려 준다. */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$;
  var rows = $('#rows'), filters = $('#filters'); if (!rows || !filters) return;
  filters.hidden = false;
  var items = $$('li', rows), leaf = '', count = $('#count');
  function apply() {
    var key = $('#sort').value, hide = $('#adult').checked, n = 0;
    items.sort(function (a, b) { return key === 'ai' ? b.dataset.ai - a.dataset.ai || a.dataset.len - b.dataset.len : a.dataset[key] - b.dataset[key] || a.dataset.len - b.dataset.len; });
    items.forEach(function (li) {
      var ok = (!leaf || (leaf === '@new' ? li.dataset.new === '1' : leaf === '@steady' ? li.dataset.steady === '1' : li.dataset.leaf.split(' ').indexOf(leaf) >= 0)) && !(hide && li.dataset.adult === '1');
      li.hidden = !ok; if (ok) n++; rows.appendChild(li);
    });
    count.className = 'state';
    count.textContent = n ? n + '곳을 보여 드립니다.' : '고른 조건에 맞는 학원이 없습니다. 종목을 ‘전체’로 바꾸거나 ‘성인 대상’ 빼기를 풀어 보세요.';
  }
  $$('.chip', filters).forEach(function (c) {
    c.addEventListener('click', function () { $$('.chip', filters).forEach(function (x) { x.classList.toggle('on', x === c); }); leaf = c.dataset.leaf; apply(); });
  });
  $('#sort').addEventListener('change', apply); $('#adult').addEventListener('change', apply); apply();

  var save = $('#save'); if (!save) return;
  var cur = HG.store('hg.school');
  function names() { var o = {}; items.forEach(function (li) { o[li.dataset.pid] = $('.nm', li).textContent; }); return o; }
  if (cur && cur.id === save.dataset.sid) {
    save.textContent = '저장한 학교 (누르면 이번 주로 갱신)';
    var since = $('#since');
    if (since && cur.week && cur.week !== HG.WEEK) {          /* 다시 온 사람: 저장한 주와 이번 주를 견준다 */
      var had = {}; (cur.pids || []).forEach(function (p) { had[p] = 1; });
      var now = names(), fresh = [], gone = [];
      items.forEach(function (li) {
        if (had[li.dataset.pid]) return;
        fresh.push(now[li.dataset.pid]);
        var t = document.createElement('b'); t.className = 'fresh'; t.textContent = '저장한 뒤 새로 불림'; $('.meta', li).prepend(t, ' · ');
      });
      (cur.pids || []).forEach(function (p) { if (!now[p]) gone.push(cur.names && cur.names[p] ? cur.names[p] : ''); });
      var list = function (a) { var n = a.filter(Boolean); return n.length ? ' (' + n.slice(0, 4).join(', ') + (a.length > 4 ? ' 외' : '') + ')' : ''; };
      since.hidden = false;
      since.textContent = '저장한 ' + cur.week + ' 주와 견주면: 새로 불린 학원 ' + fresh.length + '곳' + list(fresh) +
        ', 이번 주에는 불리지 않은 학원 ' + gone.length + '곳' + list(gone) + '.';
    }
  }
  save.addEventListener('click', function () {
    HG.store('hg.school', { id: save.dataset.sid, name: save.dataset.name, week: HG.WEEK, pids: items.map(function (li) { return li.dataset.pid; }), names: names() });
    save.textContent = HG.store('hg.school') ? '저장했습니다' : '이 브라우저는 저장을 막아 두었습니다';
  });
})();

/* ===== 5. 3D 지도에서 따라 걷기 ===== */
/* ‘3D 지도에서 따라 걷기’ ([data-map] 버튼).
   누른 길의 좌표(data/p/{학원}.json)를 읽어 MapLibre 지도에 올린다: 위험 격자는 기둥(상위 3% › 7% › 20%),
   가장 짧은 길은 먹선, 상위 3% 구간은 빨간 굵은 선, 돌아가는 길은 점선, 노란 점이 정문에서 학원까지 14초에 걷는다.
   지도 라이브러리는 버튼을 누를 때만 받는다. 느리면 4초 뒤 알리고, 실패하면 다시 시도 버튼을 준다(약도와 표는 그대로). */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, B = HG.B, getJSON = HG.getJSON;
  var lib = null, map = null, raf = 0;
  function loadLib() {
    if (window.maplibregl) return Promise.resolve();
    if (lib) return lib;
    lib = new Promise(function (ok, no) {
      var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css'; document.head.appendChild(l);
      var s = document.createElement('script'); s.src = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js';
      s.onload = function () { ok(); }; s.onerror = function () { lib = null; no(new Error('lib')); }; document.head.appendChild(s);
    });
    return lib;
  }
  function openMap(btn) {
    var box = $('#mapbox'), st = $('#mapState'), art = btn.closest('.walk');
    art.after(box); box.hidden = false; st.className = 'state'; st.textContent = '지도를 불러오는 중입니다…';
    var slow = setTimeout(function () { st.textContent = '지도가 평소보다 느립니다. 위 약도와 표는 이미 다 나와 있습니다…'; }, 4000);
    var fail = function () {
      clearTimeout(slow); st.className = 'state err';
      st.innerHTML = '지도를 불러오지 못했습니다. 위 약도와 표는 그대로 볼 수 있습니다. <button type="button" class="btn" id="mapRetry">다시 시도</button>';
      $('#mapRetry').onclick = function () { openMap(btn); };
    };
    Promise.all([loadLib(), getJSON(B + '/data/p/' + btn.dataset.map + '.json')]).then(function (res) {
      var d = res[1], r = d.routes.filter(function (x) { return x.school === btn.dataset.school; })[0];
      if (!r) throw new Error('route');
      draw(d, r, function () { clearTimeout(slow); st.className = 'state'; st.textContent = '빨간 기둥이 높을수록 위험 등급이 높은 격자입니다. 두 손가락으로 돌려 볼 수 있습니다.'; }, fail);
      box.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }).catch(fail);
  }
  function draw(d, r, done, fail) {
    if (map) { cancelAnimationFrame(raf); map.remove(); map = null; }
    var kx = 111320 * Math.cos(d.lat * Math.PI / 180), ky = 110540;
    var H = { 3: 46, 2: 22, 1: 7 }, C = { 3: '#de2016', 2: '#ff8b00', 1: '#ffd400' };
    var cells = d.cells.map(function (c) {
      var x0 = (c[0] * 50 - d.cx) / kx + d.lon, y0 = (c[1] * 50 - d.cy) / ky + d.lat, x1 = x0 + 50 / kx, y1 = y0 + 50 / ky;
      return { type: 'Feature', properties: { h: H[c[2]], c: C[c[2]] }, geometry: { type: 'Polygon', coordinates: [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]] } };
    });
    var ln = function (pts) { return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: pts.map(function (p) { return [p[0], p[1]]; }) } }; };
    var hot = [];
    for (var i = 0; i + 1 < r.short.length; i++) if (Math.max(r.short[i][2], r.short[i + 1][2]) === 3) hot.push(ln([r.short[i], r.short[i + 1]]));
    var b = new maplibregl.LngLatBounds();
    r.short.concat(r.safe || []).forEach(function (p) { b.extend([p[0], p[1]]); });
    map = new maplibregl.Map({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', bounds: b, fitBoundsOptions: { padding: 60 }, pitch: 56, bearing: -18, attributionControl: { compact: true } });
    var failed = false;
    map.on('error', function (e) { if (!failed && !map.loaded()) { failed = true; fail(); } });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
    map.on('load', function () {
      map.addSource('cells', { type: 'geojson', data: { type: 'FeatureCollection', features: cells } });
      map.addLayer({ id: 'cells', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.86 } });
      if (r.safe) { map.addSource('safe', { type: 'geojson', data: ln(r.safe) }); map.addLayer({ id: 'safe', type: 'line', source: 'safe', paint: { 'line-color': '#000000', 'line-width': 4, 'line-dasharray': [0.4, 1.6] }, layout: { 'line-cap': 'round' } }); }
      map.addSource('short', { type: 'geojson', data: ln(r.short) });
      map.addLayer({ id: 'short-case', type: 'line', source: 'short', paint: { 'line-color': '#ffffff', 'line-width': 10 }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
      map.addLayer({ id: 'short', type: 'line', source: 'short', paint: { 'line-color': '#000000', 'line-width': 5 }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
      map.addSource('hot', { type: 'geojson', data: { type: 'FeatureCollection', features: hot } });
      map.addLayer({ id: 'hot', type: 'line', source: 'hot', paint: { 'line-color': '#de2016', 'line-width': 5 }, layout: { 'line-cap': 'round' } });
      map.addSource('me', { type: 'geojson', data: { type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] } });
      map.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 9, 'circle-color': '#ffd400', 'circle-stroke-color': '#000000', 'circle-stroke-width': 3 } });
      var tag = function (p, t) { var el = document.createElement('div'); el.textContent = t; el.style.cssText = 'background:#000000;color:#ffffff;font:700 13px/1 "Gothic A1",sans-serif;padding:6px 8px'; new maplibregl.Marker({ element: el, anchor: 'bottom' }).setLngLat([p[0], p[1]]).addTo(map); };
      tag(r.short[0], r.name + ' 정문'); tag(r.short[r.short.length - 1], d.name);
      walk(r.short); done();
    });
    $('#walkPlay').onclick = function () { walk(r.short); };
    $('#mapClose').onclick = function () { cancelAnimationFrame(raf); if (map) { map.remove(); map = null; } $('#mapbox').hidden = true; };
  }
  function walk(pts) {
    cancelAnimationFrame(raf);
    var seg = [], total = 0;
    for (var i = 0; i + 1 < pts.length; i++) { var L = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]); seg.push(L); total += L; }
    if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var t0 = performance.now(), dur = 14000;
    (function step(now) {
      if (!map) return;
      var want = Math.min(1, (now - t0) / dur) * total, i = 0;
      while (i < seg.length - 1 && want > seg[i]) { want -= seg[i]; i++; }
      var f = seg[i] ? Math.min(1, want / seg[i]) : 0;
      var src = map.getSource('me');
      if (src) src.setData({ type: 'Point', coordinates: [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f] });
      if (now - t0 < dur) raf = requestAnimationFrame(step);
    })(t0);
  }
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-map]'); if (b) openMap(b); });
})();

