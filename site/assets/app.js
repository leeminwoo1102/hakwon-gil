/* 학원 가는 길 · app.js — 브라우저에서 도는 것 전부 (API 키는 여기 없다: 읽는 JSON은 모두 GenRank.com API 응답을 서버 쪽에서 받아 주마다 계산해 둔 것 — pipeline/weekly.py).
   맨 위가 빈 결과 · 느린 응답 · 받기 실패를 화면에 알리는 코드다(NOTE: 알리는 말, HG.told: 알리는 방법). 구획 아홉의 목록은 그 바로 아래에 있다. */
(function () {
  'use strict';
  var HG = window.HG = { B: document.body.dataset.base || '', WEEK: document.body.dataset.week };
  var NOTE = HG.NOTE = {
    wait: '학교 목록을 불러오는 중입니다…',
    slow: '학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…',   /* 느린 응답: 3.5초 뒤 */
    fail: '학교 목록을 불러오지 못했습니다. 연결을 확인하고 ',   /* 받기 실패: 15초가 지나거나 끊기면, [다시 시도] 버튼과 함께 */
    none: function (q, wa) { return '“' + q + '”' + wa + ' 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'; }   /* 빈 결과 */
  };
  /* 받는 동안 · 느릴 때(3.5초 뒤) · 못 받았을 때를 같은 방식으로 알린다: box 에 글을 쓰고, 못 받으면 [다시 시도] 버튼(id)을 붙여 again 을 다시 부른다 */
  HG.told = function (url, box, words, again, id, slowMs) {
    box.className = 'state'; box.textContent = words.wait;
    var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
    return HG.getJSON(url).then(function (d) { clearTimeout(slow); return d; }, function (e) {
      clearTimeout(slow); box.className = 'state err';
      box.innerHTML = words.fail + '<button type="button" class="btn" id="' + id + '">다시 시도</button>' + (words.tail || '');
      HG.$('#' + id).onclick = again;
      throw e;
    });
  };
  HG.getJSON = function (url, ms) {      /* 15초 제한을 둔 fetch: 느림과 실패를 화면에 알리려고 */
    var ctl = new AbortController(), t = setTimeout(function () { ctl.abort(); }, ms || 15000);
    return fetch(url, { signal: ctl.signal }).then(function (r) {
      clearTimeout(t);
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  };

  /* 이 파일의 구획
   1. 공통      fetch 15초 제한 · 화면에 알리는 말(HG.NOTE: 빈 결과, 느린 응답, 받기 실패, 위치)과 알리는 방법(HG.told: 받는 중 → 느림 → 실패와 다시 시도) · localStorage ·
                측정 주가 9일 넘게 묵으면 맨 위 알림 · 없는 주소(지난주에만 있던 학원·학교·질문)에서는 이번 주에 갈 곳으로
   2. 학교 찾기  학교 이름 · 학원 이름 · AI에게 한 질문 · 지역·종목 · AI에게 받은 답을 통째로 붙여 넣기(그 답의 학원을 아이 학교에서 걷는 길로 다시 줄 세움) · 다시 온 사람에게는 저장한 학교의 새 학원과 지난번 걷던 길을 먼저
                화면에 알리는 상태 — 불러오는 중 · 느림(3.5초 뒤 “평소보다 느립니다”) · 실패(“다시 시도” 버튼) ·
                맞는 학교·학원 없음(빈 결과) · 걸어갈 거리에 학원 없음(→ 자료가 있는 가까운 학교) · 위치 권한 거부 · 5km 안에 학교 없음(→ 지역 목록)
   3. 이제 할 일 물어볼 것 복사 · 보내기 · 이 길만 인쇄 · 해 본 것 체크(학교 목록에 ‘확인 2/3’)
   4. 목록 고르기 종목 · 순서 · 성인 대상 빼기 · 처음 나온 곳 → 조건에 맞는 학원이 없으면 그렇게 알림 · 학교 저장
   5. 지도       첫 화면과 학교 화면의 실제 지도(답을 고르면 위험 격자가 솟고, 그림의 아이를 따라 점이 걷는다) — 받지 못하면 그 자리에 알리고, 약도와 표는 그대로
   6. 같이 걷기  실제로 걸을 때 사고 위험 구간(보행 사고 위험 상위 3%) 30m 앞과 들어설 때, 신호 없는 횡단보도 앞에서 진동·소리·말 — 위치 권한 거부 · 위치 부정확 · 길에서 벗어남
   7. 길바닥 그림 정문에서 학원까지를 위에서 아래로 편 그림: 먼저 ‘어느 길로 보낼까요’를 묻고, 고르면 최단경로의 위험 구간이 드러난다 · 화면을 내리면 아이가 걷고 위험 구간에서 안내판이 빨개지며 진동 · ‘미리 걷기’
   8. 길 전부   첫 화면의 ‘셋 중 둘은 사고 위험 구간을 지납니다’: 이번 주에 계산한 최단경로 전부를 정문 한 점에서 한꺼번에 걷는 그림
   9. 집에서 먼저 걸어 보기  휴대폰을 들고 제자리에서 걸으면 동네 모형 속 아이가 그 길을 걷는다(움직임 센서). 신호 없는 횡단보도에서는 휴대폰을 왼쪽, 오른쪽으로 돌려 살펴야(방향 센서) 건너간다 */

  /* ===== 1. 공통 ===== */
  /* 모든 페이지가 먼저 쓰는 작은 공통 부분.
     브라우저에는 API 키가 없다: 여기서 읽는 JSON은 전부 GenRank.com API 응답(학원 이름 · 그 학원을 추천한 AI 수 · 측정 주)을 pipeline/ 이 받아 학교 정문에서 걷는 길로 계산해 둔 것이다.
     - HG.getJSON : 15초 제한을 둔 fetch (느림·실패를 화면에 알리려고)
     - HG.NOTE    : 화면에 알리는 말(빈 결과 · 느린 응답 · 받기 실패 · 위치), HG.told : 받는 동안 · 느릴 때 · 못 받았을 때를 같은 방식으로 알림
     - HG.store   : localStorage (저장한 학교, 해 본 일). 막혀 있으면 null
     - 측정 주가 9일 넘게 묵었으면 화면 맨 위에 알린다
     - 입력 칸을 누르면 화면에 없는 글자용 글꼴 조각 목록을 받는다 */
  HG.$ = function (s, r) { return (r || document).querySelector(s); };
  HG.$$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  HG.esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  HG.store = function (k, v) {
    try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; }
  };
  /* 저장해 둔 목록(pids, names)에 있던 학원인가: 번호나 이름이 같으면 같은 곳으로 본다 */
  HG.had = function (saved) {
    var seen = {}, flat = function (s) { return '=' + String(s || '').replace(/[^0-9a-z가-힣]/gi, '').toLowerCase(); };
    (saved.pids || []).forEach(function (p) { seen[p] = 1; if (saved.names && saved.names[p]) seen[flat(saved.names[p])] = 1; });
    return function (pid, name) { return !!(seen[pid] || (name && seen[flat(name)])); };
  };
  /* 알리는 말의 나머지: 위치 · 걸어갈 거리에 학원이 없는 학교 · 지도 · 새 주 측정이 늦을 때.
     GenRank.com API를 다 못 읽은 주의 알림(받은 수와 HTTP 코드)은 화면을 만들 때 넣는다: site/templates/base.html 의 p.notice */
  Object.assign(NOTE, {
    nonePasted: '넣은 글에서 초등학교나 이번 주 AI가 추천한 학원 이름을 찾지 못했습니다. 학교 이름 앞부분만 넣어 보세요.',
    bare: '정문에서 1.2km 안에 이번 주 AI가 추천한 학원 가운데 위치를 찾은 곳이 없습니다. ',    /* 학원이 없는 학교: 자료가 있는 가까운 학교를 대신 보여 준다 */
    where: '위치를 받지 못했습니다. 권한을 허용하거나 학교 이름으로 찾아 주세요.',
    far: '5km 안에 자료가 있는 초등학교가 없습니다. GenRank.com이 이번 주에 측정한 ',
    filter: '고른 조건에 맞는 학원이 없습니다. 종목과 AI를 ‘전체’로 바꾸거나 ‘성인 대상’ 빼기를 풀어 보세요.',
    mapFail: '지도를 불러오지 못했습니다. 위 약도와 표는 그대로 볼 수 있습니다. ',
    rehFail: '동네 모형을 불러오지 못해 길만 그립니다. 걷고 살피는 것은 똑같이 됩니다.',          /* 집에서 먼저 걸어 보기 */
    locFail: '지도를 불러오지 못했습니다. 길바닥 그림과 표는 그대로 볼 수 있습니다.',   /* 첫 화면의 지도 */
    stale: function (week) { return '지금 보이는 AI 답변은 ' + week + ' 주 측정분입니다. 새 주 측정이 아직 반영되지 않았습니다.'; }
  });
  /* 글꼴: type.css 에는 이 사이트 화면에 나오는 글자만 들어 있다(site/typecut.py). 검색 칸에는 그 밖의 글자도 칠 수 있으므로,
     입력 칸을 처음 누를 때 나머지 글자 조각의 목록(fonts.css)을 받는다. type.css 앞에 넣어서, 겹치는 글자는 계속 type.css 것을 쓴다. */
  document.addEventListener('focusin', function more(e) {
    if (!e.target.matches || !e.target.matches('input[type=search],input[type=text],textarea')) return;
    document.removeEventListener('focusin', more);
    var own = HG.$('#type'), rest = document.createElement('link');
    rest.rel = 'stylesheet'; rest.href = HG.B + '/assets/fonts/fonts.css';
    if (own) own.parentNode.insertBefore(rest, own);
  });
  /* 없는 주소(404.html). AI 답은 주마다 바뀌어서, 지난주에 있던 주소가 이번 주에는 없을 수 있다.
     학원(/e/이름-지역/): 주소에서 이름과 지역을 읽어 왜 없는지 알리고, 그 지역의 이번 주 목록으로 잇는다.
     학교(/s/번호/): 걸어갈 거리에 있던 추천 학원이 없어진 주. 학교 이름을 찾아 알리고, 자료가 있는 가까운 학교로 잇는다.
     질문(/q/종목--지역/): 이번 주에 재지 않은 질문. 질문 전부와 그 지역으로 잇는다 */
  var lost = HG.$('#lost');
  if (lost) {
    try {
      var path = decodeURIComponent(location.pathname), regs = JSON.parse(lost.dataset.regions), hit = '';
      var gone = (path.match(/\/e\/([^\/]+)\/?$/) || [])[1], sid = (path.match(/\/s\/([^\/]+)(\/|$)/) || [])[1], asked = (path.match(/\/q\/([^\/]+)\/?$/) || [])[1];
      var lead = function (html) {            /* 이 주소에 맞는 갈 곳을 맨 앞에, 굵은 버튼으로 */
        HG.$$('#lostAct .pri').forEach(function (b) { b.classList.remove('pri'); });
        HG.$('#lostAct').insertAdjacentHTML('afterbegin', html + ' ');
      };
      if (gone) Object.keys(regs).forEach(function (r) { if (gone.slice(-r.length - 1) === '-' + r && r.length > hit.length) hit = r; });
      if (hit) {
        lost.textContent = '‘' + gone.slice(0, -hit.length - 1).replace(/-/g, ' ') + '’: 이번 주(' + HG.WEEK + ' 주 측정) AI 답에는 이 이름이 나오지 않았습니다. AI 답은 주마다 바뀌어서, 지난주에 있던 학원이 이번 주에는 빠질 수 있습니다.';
        lead('<a class="btn pri" href="' + HG.B + '/r/' + hit + '/">' + HG.esc(regs[hit]) + '의 이번 주 학원 보기</a>');
      } else if (sid) {
        HG.getJSON(HG.B + '/data/schools.json').then(function (d) {
          var me = d.schools.filter(function (s) { return s[0] === sid; })[0]; if (!me) return;      /* [번호, 이름, 시군구, 위도, 경도, 학원 수] */
          lost.textContent = '‘' + me[1] + '’: 이번 주(' + HG.WEEK + ' 주 측정) AI가 추천한 학원 가운데 이 학교 정문에서 걸어갈 거리(1.2km)에 위치를 찾은 곳이 없습니다. AI 답은 주마다 바뀌어서, 지난주에 있던 학교 화면이 이번 주에는 빠질 수 있습니다.';
          var kx = 111320 * Math.cos(me[3] * Math.PI / 180);
          var near = d.schools.filter(function (s) { return s[5]; }).map(function (s) { return { s: s, d: Math.hypot((s[4] - me[4]) * kx, (s[3] - me[3]) * 110540) }; })
            .filter(function (x) { return x.d <= 10000; }).sort(function (a, b) { return a.d - b.d; }).slice(0, 3);
          if (near.length) lead(near.map(function (x, i) {
            return '<a class="btn' + (i ? '' : ' pri') + '" href="' + HG.B + '/s/' + x.s[0] + '/">' + HG.esc(x.s[1]) + ' · ' + (x.d >= 1000 ? (x.d / 1000).toFixed(1) + 'km' : Math.round(x.d) + 'm') + ' · ' + x.s[5] + '곳</a>';
          }).join(' '));
        }).catch(function () {});
      } else if (asked) {
        var rg = asked.split('--')[1];
        lost.textContent = '이번 주(' + HG.WEEK + ' 주 측정)에는 GenRank.com이 이 질문을 측정하지 않았거나 주소가 바뀌었습니다.';
        lead('<a class="btn pri" href="' + HG.B + '/q/">AI에게 한 질문 전부 보기</a>' + (regs[rg] ? ' <a class="btn" href="' + HG.B + '/r/' + rg + '/">' + HG.esc(regs[rg]) + '의 이번 주 학원 보기</a>' : ''));
      }
    } catch (e) {}
  }
  /* 오래된 측정 주 알림: 주간 갱신이 9일 넘게 반영되지 않았을 때 */
  var el = HG.$('#stale');
  if (el && HG.WEEK) {
    var days = (Date.now() - new Date(HG.WEEK + 'T00:00:00+09:00').getTime()) / 864e5;
    if (days > 9.5) { el.hidden = false; el.textContent = NOTE.stale(HG.WEEK); }
  }
})();

/* 지역으로 찾기(보도블록 지도): 손을 올린 블록의 지역 이름과 숫자를 옆에 적는다. 계산 방법 화면의 차례: 지금 읽는 절에 노란 칠을 한다 */
(function () {
  'use strict';
  var HG = window.HG, bk = HG.$('.blocks'), bn = HG.$('.b-now'), toc = HG.$$('.toc a');
  if (bk && bn) ['mouseover', 'focusin'].forEach(function (ev) {
    bk.addEventListener(ev, function (e) {
      var a = e.target.closest('a'), v = a && a.dataset.v.split('|'), was = HG.$('.on', bk); if (!v) return;
      if (was) was.classList.remove('on'); a.classList.add('on');
      bn.innerHTML = '<b>' + HG.esc(a.textContent.trim()) + '</b>위치를 찾은 AI 추천 학원 ' + (+v[0]) + '곳 가운데 ' + HG.esc(v[1]) + '%가 문 앞 상위 3%입니다. 같은 지역의 학원 전체는 ' + HG.esc(v[2]) + '%입니다.';
    });
  });
  if (!toc.length) return;
  var at = toc.map(function (a) { return document.getElementById(a.hash.slice(1)); }), tick = 0;
  function look() {
    tick = 0; var i, k = 0, end = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    for (i = 0; i < at.length; i++) if (at[i] && (at[i].getBoundingClientRect().top < 160 || end)) k = i;
    toc.forEach(function (a, j) { a.classList.toggle('now', j === k); });
  }
  window.addEventListener('scroll', function () { if (!tick) tick = requestAnimationFrame(look); }, { passive: true }); look();
})();

/* ===== 2. 학교 찾기와 상태 알림 (첫 화면) ===== */
/* 첫 화면의 입력 칸 하나가 받는 것: 학교 이름, AI가 추천한 학원 이름, AI에게 한 질문(“일산 미술학원”), 지역·종목 이름, AI에게 받은 답을 통째로 붙여 넣은 글.
   그 밖에 내 위치에서 가까운 학교, 다시 온 사람에게는 저장한 학교의 새 학원과 지난번 같이 걷던 길.
   화면에 알리는 상태: 불러오는 중 · 느림(3.5초) · 실패(다시 시도 버튼) · 맞는 학교·학원 없음 ·
   걸어갈 거리에 학원 없음(자료가 있는 가까운 학교를 대신 보여 줌) · 위치 권한 거부 · 5km 안에 학교 없음(지역 목록으로) */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, esc = HG.esc, B = HG.B, NOTE = HG.NOTE;
  var q = $('#q'); if (!q) return;
  var state = $('#findState'), hits = $('#hits'), DATA = null, loading = null, placesP = null;
  var HINT = state.textContent;      /* 처음 안내 문장은 HTML 에 있는 그대로 (site/templates/home.html) */
  /* 좁은 휴대폰에서는 입력 칸 옆에 ‘내 위치’ 버튼이 있어 보기 글이 잘린다. 칸이 좁으면 학교 이름 하나만 보기로 둔다 */
  var fit = function () { if (q.clientWidth) q.placeholder = q.clientWidth < 250 ? '예: 둔산초' : '예: 둔산초, 일산 미술학원'; };
  fit(); window.addEventListener('resize', fit);
  var norm = function (s) { return s.replace(/\s+/g, '').replace(/초등학교$/, '초').toLowerCase(); };
  /* 학원 이름과 붙여 넣은 글을 비교할 때: 띄어쓰기와 괄호·점을 빼고 비교한다 */
  var flat = function (s) { return s.replace(/[\s·\-()（）\[\]'’‘“”".,:*#]/g, '').toLowerCase(); };
  var COMMON = /^(미술|수학|영어|음악|피아노|태권도|어)?(학원|교습소|도장|체육관)?$/;      /* 이름이 종목 낱말뿐이면 글 속 낱말과 헷갈리므로 붙여 넣은 글에서는 찾지 않는다 */
  var wa = function (w) { var c = w.trim().slice(-1); return c >= '가' && c <= '힣' ? ((c.charCodeAt(0) - 0xAC00) % 28 ? '과' : '와') : '와(과)'; };      /* 받침에 맞춘 조사 */
  var far = function (d) { return d >= 1000 ? (d / 1000).toFixed(1) + 'km' : Math.round(d) + 'm'; };
  function say(text, err) { state.className = err ? 'state err' : 'state'; state.textContent = text; }

  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (loading) return loading;
    /* 받는 동안 · 3.5초 넘게 느릴 때 · 못 받았을 때(다시 시도)를 HG.told 가 입력 칸 아래에 알린다 */
    loading = HG.told(B + '/data/schools.json', state, { wait: NOTE.wait, slow: NOTE.slow, fail: NOTE.fail, tail: ' 하거나 <a href="' + B + '/r/">지역 목록</a>에서 골라 주세요.' }, run, 'retry').then(function (d) {
      DATA = d.schools.map(function (s) {
        var full = flat(s[1]), core = full.replace(/^(서울|부산|대구|인천|광주|대전|울산|세종)/, '');      /* ‘대전둔산초등학교’를 글에서는 ‘둔산초등학교’로 쓴다 */
        return { id: s[0], name: s[1], where: s[2], lat: s[3], lon: s[4], n: s[5], k: norm(s[1]), full: full, core: core !== full && core.length >= 5 ? core : '' };
      });
      return DATA;
    }, function (e) { loading = null; throw e; });
    return loading;
  }
  /* 학교 이름 말고도 알아듣는 것의 목록: 이번 주 AI가 추천한 학원 이름, AI에게 한 질문(“일산 미술학원”), 지역, 종목.
     학교 목록과 따로 읽는다: 못 읽어도 학교 찾기는 그대로 되고, 다음에 칠 때 다시 읽는다 */
  function loadPlaces() {
    if (!placesP) placesP = HG.getJSON(B + '/data/places.json').then(function (d) {
      var stem = function (w) { return flat(w).replace(/(학원|장)$/, ''); }, key = function (w) { return flat(w).replace(/(.{2,})[구시군]$/, '$1'); };
      return {
        places: d.places.map(function (p) {
          /* core: ‘창조의아침미술학원 일산캠퍼스’ → ‘창조의아침미술학원’ (AI 답에는 지점 이름이 다르게 적히는 일이 많다) · rk: 지역 이름의 끝 낱말 ‘경기 일산’ → ‘일산’ */
          var core = flat(p[0].replace(/[（(].*$/, '').replace(/\s+\S*(캠퍼스|브랜치|지점|분원|센터|점|관)$/, ''));
          return { name: p[0], url: B + '/e/' + encodeURIComponent(p[1]) + '/', where: p[2], leaf: p[3], ai: p[4], pid: p[5], k: flat(p[0]), core: core, rk: key(p[2].split(' ').pop()) };
        }),
        /* GenRank.com 이 AI에게 한 질문 그대로: “일산 미술학원 추천해 줘” → 지역 낱말 ‘일산’ + 종목 낱말 ‘미술’(음악은 ‘피아노’로 물었다) */
        qs: (d.qs || []).map(function (q) {
          var w = q[1].split(' '), kind = w.pop();
          return { url: B + '/q/' + q[0] + '/', name: '“' + q[1] + ' 추천해 줘”', tag: 'AI에게 한 질문', right: '학원 ' + q[2] + '곳', label: q[3], kind: kind, rk: key(w.join('')), stems: [stem(kind)].concat(kind === '피아노학원' ? ['음악'] : []) };
        }),
        regions: (d.regions || []).map(function (g) { return { url: B + '/r/' + g[0] + '/', name: g[1], tag: '지역', right: '학교 ' + g[2] + '곳', k: flat(g[1]) }; }),
        leaves: (d.leaves || []).map(function (l) { return { url: B + '/c/' + l[0] + '/', name: l[1], tag: '종목', right: 'AI가 추천한 ' + l[2] + '곳', keys: [l[1]].concat(l[3] || []).map(flat) }; })
      };
    }).catch(function () { placesP = null; return { places: [], qs: [], regions: [], leaves: [] }; });
    return placesP;
  }
  function around(la, lo) {          /* 그 자리에서 가까운 순서로 (거리 d, m) */
    var kx = 111320 * Math.cos(la * Math.PI / 180);
    return DATA.map(function (s) { return Object.assign({}, s, { d: Math.hypot((s.lon - lo) * kx, (s.lat - la) * 110540) }); })
      .sort(function (a, b) { return a.d - b.d; });
  }
  function row(s) {
    if (s.tag) return '<li><a href="' + s.url + '"><span><b>' + esc(s.name) + '</b> <small>' + s.tag + '</small></span><small>' + s.right + '</small></a></li>';      /* 질문 · 지역 · 종목 */
    if (s.url) return '<li><a href="' + s.url + '"><span><b>' + esc(s.name) + '</b> <small>학원 · ' + esc(s.where) + ' · ' + esc(s.leaf) + '</small></span><small>AI ' + s.ai + '곳이 추천</small></a></li>';
    var href = s.n ? B + '/s/' + s.id + '/' : '#';
    return '<li><a href="' + href + '"' + (s.n ? '' : ' data-empty="' + esc(s.id) + '"') + '><span><b>' + esc(s.name) + '</b> <small>' + esc(s.where) + (s.d ? ' · ' + far(s.d) : '') + '</small></span><small>' + (s.n ? 'AI 추천 학원 ' + s.n + '곳' : '걸어갈 거리에 없음') + '</small></a></li>';
  }
  function show(list, note) { hits.innerHTML = list.map(row).join(''); say(note); }

  /* 붙여 넣은 AI 답을 아이 걸음으로 다시 읽기.
     글에서 찾은 학원마다 길 자료(data/p/…json)를 읽어, 그 학원들까지 걸어갈 수 있는 초등학교를 모은다.
     저장한 학교가 그 안에 있으면 그 학교부터, 없으면 걸어갈 수 있는 학원이 가장 많은 학교부터 보여 주고, 다른 학교는 눌러서 바꾼다.
     줄 세우는 순서: 최단경로의 사고 위험 구간이 짧은 순, 같으면 걷는 거리가 짧은 순. AI가 추천한 순서가 아니라 이 사이트의 계산이라고 적는다.
     화면에 알리는 상태: 읽는 중 · 길 자료를 못 받음(다시 시도) · 걸어갈 초등학교가 없음 */
  var orderBox = $('#order'), orderSeq = 0, orderFor = '', orderSchool = '';      /* orderSchool: 예시 단추가 정해 주는 학교(첫 화면의 그 길의 학교) */
  function lane(line, total, longest) {      /* 길 띠: 학교 화면의 줄마다 그리는 것과 같은 그림 (site/sketch.py 의 mini) */
    var kx = 111320 * Math.cos(line[0][1] * Math.PI / 180), runs = [];
    for (var i = 1; i < line.length; i++) {
      var d = Math.hypot((line[i][0] - line[i - 1][0]) * kx, (line[i][1] - line[i - 1][1]) * 110540), lv = Math.max(line[i][2], line[i - 1][2]);
      if (runs.length && runs[runs.length - 1][0] === lv) runs[runs.length - 1][1] += d; else runs.push([lv, d]);
    }
    return '<span class="road mini" style="--w:' + Math.min(1, total / Math.max(1, longest)).toFixed(3) + '" aria-hidden="true">' +
      runs.map(function (r) { return '<i class="l' + r[0] + '" style="flex-grow:' + Math.max(1, Math.round(r[1])) + '"></i>'; }).join('') + '</span>';
  }
  function order(list) {
    if (!orderBox) return;
    var key = list.map(function (p) { return p.pid; }).join(',');
    if (!list.length) { orderSeq++; orderFor = ''; orderBox.hidden = true; orderBox.innerHTML = ''; return; }
    if (key === orderFor) return;            /* 같은 학원들이면 다시 읽지 않는다 (글자를 더 쳐도 목록이 깜빡이지 않게) */
    var seq = ++orderSeq; orderFor = key;
    orderBox.hidden = false;
    orderBox.innerHTML = '<p class="state">이 학원들까지 걷는 길을 읽는 중입니다…</p>';
    Promise.all(list.map(function (p) {
      return HG.getJSON(B + '/data/p/' + p.pid + '.json').then(function (d) { return { p: p, d: d }; }, function () { return { p: p, d: null }; });
    })).then(function (got) {
      if (seq !== orderSeq) return;          /* 그사이 넣은 글이 바뀌었으면 버린다 */
      var lost = got.filter(function (g) { return !g.d; }).length;
      if (lost === got.length) {
        orderFor = '';
        orderBox.innerHTML = '<p class="state err">걷는 길 자료를 불러오지 못했습니다. 연결을 확인하고 <button type="button" class="btn" id="orderRetry">다시 시도</button> 하거나, 위 목록에서 학원을 눌러 보세요.</p>';
        $('#orderRetry').onclick = function () { order(list); };
        return;
      }
      var S = {}, ids = [];
      got.forEach(function (g) {
        if (g.d) g.d.routes.forEach(function (r) {
          if (!S[r.school]) { S[r.school] = { id: r.school, name: r.name, items: [] }; ids.push(r.school); }
          S[r.school].items.push({ p: g.p, r: r, m: r.m[0] });
        });
      });
      if (!ids.length) {
        orderBox.innerHTML = '<p class="state">넣은 글의 학원 ' + got.length + '곳은 걸어서 1.2km 안에 초등학교 정문이 없거나 그 사이 보행로를 찾지 못했습니다. 위 목록에서 학원을 누르면 문 앞의 위험 등급을 볼 수 있습니다.</p>';
        return;
      }
      var sv = HG.store('hg.school'), sum = function (id) { return S[id].items.reduce(function (t, x) { return t + x.m.len; }, 0); };
      ids.sort(function (a, b) { return S[b].items.length - S[a].items.length || sum(a) - sum(b); });      /* 걸어갈 수 있는 학원이 많은 학교부터, 같으면 덜 걷는 학교부터 */
      var pick = S[orderSchool] ? orderSchool : sv && S[sv.id] ? sv.id : ids[0];
      if (ids.indexOf(pick) > 4) { ids.splice(ids.indexOf(pick), 1); ids.unshift(pick); }
      function draw() {
        var it = S[pick].items.slice().sort(function (x, y) { return x.m.l3 - y.m.l3 || x.m.len - y.m.len; });
        var longest = Math.max.apply(null, it.map(function (x) { return x.m.len; }));
        var here = {}; it.forEach(function (x) { here[x.p.pid] = 1; });
        var out = got.filter(function (g) { return !here[g.p.pid]; });
        orderBox.innerHTML =
          '<p class="oh"><b>넣은 답에 나온 학원 ' + got.length + (it.length > 1 ? '곳, 위험 구간이 짧은 순서입니다' : '곳까지 걷는 길입니다') + '</b></p>' +
          '<p class="regs" role="group" aria-label="어느 학교에서 걸어가나요"><b>어느 학교에서 걸어가나요</b>' + ids.slice(0, 5).map(function (id) {
            return '<button type="button" data-sid="' + id + '" aria-pressed="' + (id === pick) + '"' + (id === pick ? ' class="on"' : '') + '>' + esc(S[id].name.replace(/초등학교$/, '초')) + ' <small>' + S[id].items.length + '곳</small></button>';
          }).join('') + '</p>' +
          '<ol class="hits ord">' + it.map(function (x, i) {
            var m = x.m;
            return '<li><a href="' + x.p.url + '#s-' + pick + '"><span><b>' + (i + 1) + '. ' + esc(x.p.name) + '</b>' + lane(x.r.short, m.len, longest) +
              '<small>' + m.len + 'm · ' + m.min + '분 · 사고 위험 구간 ' + (m.l3 ? '<b>' + m.l3 + 'm</b>' : '없음') + ' · 횡단보도 ' + m.cross + '번' + (m.unsig ? '(신호 없는 곳 ' + m.unsig + '번)' : '') + (x.r.round ? ' · 보행망 자료가 끊겨 크게 도는 길' : '') + '</small></span></a></li>';
          }).join('') + out.map(function (g) {
            return '<li class="off"><a href="' + g.p.url + '"><span><b>' + esc(g.p.name) + '</b><small>' + (g.d ? esc(S[pick].name) + ' 정문에서 걸어갈 거리(1.2km) 밖' : '길 자료를 받지 못함') + '</small></span></a></li>';
          }).join('') + '</ol>' +
          '<p class="src">' + esc(S[pick].name) + ' 정문에서 걸을 때 사고 위험 구간이 짧은 순서입니다. AI가 추천한 순서가 아니라 이 사이트의 계산입니다. 출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · ' + HG.WEEK.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$1년 $2월 $3일') + ' 주 측정에 이름이 나온 학원만 찾습니다. 넣은 글은 이 기기 밖으로 나가지 않습니다.</p>';
      }
      draw();
      orderBox.onclick = function (e) {
        var b = e.target.closest('button[data-sid]'); if (!b) return;
        pick = b.dataset.sid; draw();
        var on = $('button.on', orderBox); if (on) on.focus();
      };
    });
  }
  function run() {
    var raw = q.value, v = norm(raw);
    if (v.length < 2) { hits.innerHTML = ''; order([]); say(HINT); return; }
    Promise.all([load(), loadPlaces()]).then(function (r) {
      /* 넣은 글이 길면(12자 이상) AI에게 받은 답을 붙여 넣은 것으로 보고, 그 글 안에 나오는 학교·학원 이름을 찾는다 */
      var X = r[1], f = flat(raw), pasted = f.length >= 12, inText = 0, where = '', top = [], byWord = false;
      var byName = function (a, b) { return (b.n > 0) - (a.n > 0) || a.name.length - b.name.length; };
      var m = r[0].filter(function (s) { return s.k.indexOf(v) >= 0 || (pasted && (f.indexOf(s.full) >= 0 || (s.core && f.indexOf(s.core) >= 0))); }).sort(byName);
      var a = f.length < 2 ? [] : X.places.filter(function (p) {
        p.here = pasted && f.indexOf(p.rk) >= 0;                           /* 붙여 넣은 글에 그 학원의 지역 이름이 나오는가 */
        if (p.k.indexOf(f) >= 0) return true;
        if (!pasted || COMMON.test(p.core)) return false;
        if ((p.k.length >= 4 && f.indexOf(p.k) >= 0) || (p.here && p.core.length >= 4 && f.indexOf(p.core) >= 0)) { inText++; return true; }
        return false;
      });
      /* 붙여 넣은 글에 지역 이름이 있으면 그 지역 학원만 남긴다 (이름이 같은 다른 지역 지점을 걸러 낸다) */
      if (inText && a.some(function (p) { return p.here; })) {
        a = a.filter(function (p) { return p.here; }); inText = a.length;
        if (a.every(function (p) { return p.rk === a[0].rk; })) where = a[0].rk + ' ';
      }
      a.sort(function (x, y) { return y.ai - x.ai || x.name.length - y.name.length; });
      if (f.length >= 2) {
        /* AI에게 한 질문: 지역 낱말과 종목 낱말이 함께 있으면(“일산 미술학원 추천해 줘”) 그 질문의 화면. ‘부산 해운대 미술학원’은 더 좁은 지역(해운대)의 질문만 */
        var asked = X.qs.filter(function (x) { return f.indexOf(x.rk) >= 0 && x.stems.some(function (t) { return f.indexOf(t) >= 0; }); });
        top = asked.filter(function (x) { return !asked.some(function (y) { return y !== x && y.kind === x.kind && y.label !== x.label && (' ' + y.label + ' ').indexOf(' ' + x.label + ' ') >= 0; }); }).slice(0, 2);
        var each = raw.trim().split(/\s+/).map(flat).filter(function (t) { return t.length >= 2; });
        if (!pasted && !top.length && !(a.length && each.length > 1)) {     /* 질문이 아니면 낱말마다 지역 이름, 종목 이름과 비교한다 (“제주 태권도”, “강남”). 여러 낱말이 학원 이름 하나로 맞았으면(“아임파인아트 미술”) 비교하지 않는다 */
          var regs = X.regions.filter(function (g) { return each.some(function (t) { return g.k.indexOf(t) >= 0; }); });
          top = (regs.length > 2 ? [{ url: B + '/r/', name: raw.trim() + ' 지역 ' + regs.length + '곳', tag: '지역 목록', right: '목록에서 고르기' }] : regs)
            .concat(X.leaves.filter(function (l) { return each.some(function (t) { return l.keys.some(function (k) { return k.indexOf(t) === 0; }); }); }));
        }
      }
      if (!m.length && !a.length) {      /* “둔산초 미술학원”처럼 여러 낱말을 넣었으면 낱말 하나씩 학교 이름과 비교한다 (긴 글이나 지역·질문으로 알아들은 글에서는 ‘○○초’로 끝나는 낱말만) */
        var toks = raw.trim().split(/\s+/), words = toks.map(norm).filter(function (t) { return t.length >= 2 && (!(pasted || top.length) || /초$/.test(t)); });
        if (words.length && (pasted || toks.length > 1)) { m = r[0].filter(function (s) { return words.some(function (t) { return s.k.indexOf(t) >= 0; }); }).sort(byName); byWord = m.length > 0; }
      }
      if (!m.length && !a.length && !top.length) {
        hits.innerHTML = ''; order([]);
        say(pasted ? NOTE.nonePasted : NOTE.none(raw, wa(raw)));      /* 빈 결과 */
        return;
      }
      var room = 8 - top.length, ms = m.slice(0, room - Math.min(a.length, inText ? 6 : 3)), ps = a.slice(0, room - ms.length), cut = ms.length < m.length || ps.length < a.length;
      var parts = [], nq = top.filter(function (t) { return t.stems; }).length;
      if (nq) parts.push('AI에게 한 질문 ' + nq + '개');
      var nl = top.filter(function (t) { return t.tag === '종목'; }).length, ng = top.length - nq - nl;
      if (ng) parts.push('지역 ' + ng + '곳');
      if (nl) parts.push('종목 ' + nl + '개');
      if (a.length && inText) parts.push(where + '학원 ' + a.length + '곳');
      if (m.length) parts.push('학교 ' + m.length + '곳');
      if (a.length && !inText) parts.push('학원 ' + a.length + '곳');
      var found = parts.length === 1 && m.length ? m.length + '곳' : parts.join(', ');
      var kinds = byWord ? top.filter(function (t) { return t.tag === '종목'; }) : [];      /* “둔산초 미술학원”: 학교가 먼저, 종목은 그 아래 */
      show(top.filter(function (t) { return kinds.indexOf(t) < 0; }).concat(inText ? ps.concat(ms) : ms.concat(kinds, ps)),      /* 붙여 넣은 답에서는 학원이 먼저 */
        (parts.length === 1 && m.length && cut ? m.length + '곳 중 ' + ms.length + '곳입니다.' : (inText ? '넣은 글에서 ' : '') + found + (/개$/.test(found) ? '를' : '을') + ' 찾았습니다.' + (cut ? ' 위에서부터 ' + (top.length + ms.length + ps.length) + '줄입니다.' : '')) +
        (cut && !inText ? ' 이름을 더 넣으면 줄어듭니다.' : ''));
      order(inText ? a.slice(0, 8) : []);      /* 붙여 넣은 답이면 그 학원들을 걷는 길로 다시 줄 세운다 */
    }).catch(function () {});
  }
  q.addEventListener('input', function () { orderSchool = ''; run(); });
  /* ‘AI에게 받은 답 예시 넣어 보기’: 이번 주 AI가 추천한 학원 이름으로 지은 한 문장을 입력 칸에 넣어, 붙여 넣은 글에서 학원을 찾는 것을 바로 보여 준다 */
  var sample = $('#sample');
  if (sample) sample.addEventListener('click', function () {
    orderSchool = sample.dataset.school || ''; orderFor = '';
    q.value = sample.dataset.text; run();
    $('#find').scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  });
  /* ‘복사한 AI 답 붙여 넣기’: AI 앱에서 답을 복사해 온 사람이 입력 칸을 길게 누르지 않고 한 번에 넣는다. 읽은 글은 이 기기 안에서만 비교한다.
     클립보드 읽기를 지원하지 않는 브라우저에서는 버튼을 숨기고, 허용하지 않았거나 복사해 둔 글이 없으면 그렇게 알린다 */
  var pasteBtn = $('#paste');
  if (pasteBtn) {
    if (!navigator.clipboard || !navigator.clipboard.readText) pasteBtn.hidden = true;
    else pasteBtn.addEventListener('click', function () {
      navigator.clipboard.readText().then(function (t) {
        t = (t || '').replace(/\s+/g, ' ').trim();
        if (t.length < 2) { hits.innerHTML = ''; order([]); say('복사해 둔 글이 없습니다. AI의 답을 복사한 다음 다시 눌러 주세요.'); return; }
        orderSchool = ''; q.value = t.slice(0, 4000); run();
        $('#find').scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }, function () {
        say('붙여 넣기를 허용하지 않았습니다. 입력 칸을 길게 눌러 붙여 넣어 주세요.', true); q.focus();
      });
    });
  }
  q.addEventListener('focus', function () { load().catch(function () {}); loadPlaces(); }, { once: true });
  /* 걸어갈 거리에 학원이 없는 학교를 누르면: 막다른 길로 두지 않고, 자료가 있는 가까운 학교를 보여 준다 */
  hits.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-empty]'); if (!a || !DATA) return;
    e.preventDefault();
    var me = DATA.filter(function (s) { return s.id === a.dataset.empty; })[0]; if (!me) return;
    var near = around(me.lat, me.lon).filter(function (s) { return s.n && s.d <= 10000; }).slice(0, 4);
    var why = me.name + ': ' + NOTE.bare;
    if (near.length) { show(near, why + '자료가 있는 가까운 학교 ' + near.length + '곳입니다.'); return; }
    hits.innerHTML = ''; state.className = 'state';
    state.innerHTML = esc(why) + '10km 안에도 자료가 있는 학교가 없습니다. GenRank.com이 이번 주에 측정한 <a href="' + B + '/r/">지역 목록</a>에서 골라 보세요.';
  });

  /* 내 위치에서 가까운 학교 (좌표는 기기 밖으로 나가지 않는다) */
  $('#near').addEventListener('click', function () {
    if (!navigator.geolocation) { say('이 브라우저는 위치를 알려 주지 않습니다. 학교 이름으로 찾아 주세요.', true); return; }
    say('위치를 확인하는 중입니다…');
    navigator.geolocation.getCurrentPosition(function (pos) {
      load().then(function () {
        var all = around(pos.coords.latitude, pos.coords.longitude);
        var m = all.filter(function (s) { return s.n && s.d <= 5000; }).slice(0, 5);
        if (!m.length) {
          hits.innerHTML = ''; state.className = 'state';
          state.innerHTML = NOTE.far + '<a href="' + B + '/r/">지역 목록</a>에서 골라 보세요.';
          return;
        }
        if (!all[0].n) m = [all[0]].concat(m.slice(0, 4));      /* 가장 가까운 학교에 자료가 없으면 그 사실도 함께 보여 준다 */
        show(m, '가까운 초등학교 ' + m.length + '곳입니다. 위치는 이 기기 안에서만 썼습니다.');
      }).catch(function () {});
    }, function () { say(NOTE.where, true); }, { timeout: 8000 });
  });

  /* 다시 온 사람: 한 줄 설명 바로 아래(학교 찾기보다 먼저)에 저장한 학교의 이번 주 변화와 지난번 같이 걷던 길을 보여 준다.
     자리는 <head> 의 짧은 스크립트가 html.back 으로 미리 잡아 둔다(화면이 밀리지 않게). */
  var sv = HG.store('hg.school'), lastWalk = HG.store('hg.last'), box = $('#saved');
  if (box && (sv || lastWalk)) {
    var html = '';
    if (sv) html += '<b>저장한 학교: <a href="' + B + '/s/' + sv.id + '/">' + esc(sv.name) + '</a></b><p class="state" id="svState">이번 주 목록과 비교하는 중입니다…</p>' +
      '<p class="act"><a class="btn pri" href="' + B + '/s/' + sv.id + '/">이번 주 학원 보기</a><a class="btn" href="' + B + '/s/' + sv.id + '/next.ics">측정일 달력에 넣기</a></p>';
    if (lastWalk && lastWalk.p) html += '<p class="last">지난번 같이 걷던 길: <a href="' + B + '/go/?p=' + encodeURIComponent(lastWalk.p) + '&amp;s=' + encodeURIComponent(lastWalk.s) + '">' +
      esc(lastWalk.from) + ' 정문에서 ' + esc(lastWalk.to) + '까지 다시 걷기</a></p>';
    box.innerHTML = html;
    if (sv) HG.getJSON(B + '/data/s/' + sv.id + '.json').then(function (d) {
      var had = HG.had(sv), fresh = d.places.filter(function (p) { return !had(p[0], p[1]); });
      $('#svState').textContent = d.week === sv.week ? '저장한 주(' + sv.week + ')와 같은 측정분입니다. 새 주 측정이 나오면 이 자리에 새로 나온 학원이 뜹니다. 지금 걸어갈 수 있는 학원 ' + d.places.length + '곳.'
        : (fresh.length ? '저장한 뒤 새로 나온 학원 ' + fresh.length + '곳: ' + fresh.slice(0, 4).map(function (p) { return p[1]; }).join(', ') + (fresh.length > 4 ? ' 외' : '') : '저장한 뒤 새로 나온 학원은 없습니다. 지금 ' + d.places.length + '곳.');
    }).catch(function (e) {
      var st = $('#svState');
      if (!/HTTP 404/.test(String(e && e.message))) { st.className = 'state err'; st.textContent = '이번 주 목록을 불러오지 못했습니다. 학교 이름을 눌러 직접 확인해 주세요.'; return; }
      /* 저장한 학교의 화면이 이번 주에는 없다: AI 답이 바뀌어, 걸어갈 거리에 있던 추천 학원이 없어진 주. 죽은 링크를 두지 않고 자료가 있는 가까운 학교로 잇는다 */
      var had = (sv.pids || []).length, act = $('.act', box);
      $('b', box).textContent = '저장한 학교: ' + sv.name;
      st.textContent = '이번 주(' + HG.WEEK + ' 주 측정) AI가 추천한 학원 가운데 ' + sv.name + ' 정문에서 걸어갈 거리에 있는 곳이 없습니다.' +
        (had ? ' 저장한 주(' + sv.week + ')에는 ' + had + '곳이었습니다.' : '') + ' AI 답은 주마다 바뀌어 다음 측정에 다시 나올 수 있습니다.';
      act.innerHTML = '';
      load().then(function (all) {
        if (!q.value) say(HINT);
        var me = all.filter(function (s) { return s.id === sv.id; })[0]; if (!me) return;
        act.innerHTML = around(me.lat, me.lon).filter(function (s) { return s.n && s.d <= 10000; }).slice(0, 3).map(function (s, i) {
          return '<a class="btn' + (i ? '' : ' pri') + '" href="' + B + '/s/' + s.id + '/">' + esc(s.name) + ' · ' + far(s.d) + ' · ' + s.n + '곳</a>';
        }).join('');
      }).catch(function () {});
    });
  }
})();

/* ===== 3. 이제 할 일 (길마다) ===== */
/* 결과를 본 뒤 화면에서 바로 이어서 하는 일.
   길 하나(.walk)마다 ‘이제 할 일’ 버튼이 있다 (site/templates/_walk.html 의 after 매크로).

   1. .feel        집에서 먼저 걸어 보기                          → 아래 9
   2. [data-copy]  이 길의 숫자로 만든 ‘물어볼 것’을 주소와 함께 복사 (상담 때 붙여 넣기)
   3. a[href^="https://map.kakao.com/link/to/"]  카카오맵 길찾기로 넘어가기 (링크라 스크립트 없음)
   4. [data-share] 휴대폰 공유 창으로 이 길 보내기: 이 길의 한 줄(얼마나 더 걸으면 위험 구간을 피하는가)과 주소 (없으면 주소 복사)
      [data-print] 이 길만 한 장 인쇄: 길바닥 그림 대신 약도와 숫자, 물어볼 것을 찍는다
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
  function quiz(b, text, url) {                              /* 어느 길이 좋을지 물어보기: 답은 넣지 않는다. 받은 사람의 화면에서 그 길이 ‘어느 길로 보낼까요?’로 열린다 (7) */
    var ask = url.replace('#', '?ask=1#');
    if (navigator.share) navigator.share({ title: text, text: text, url: ask }).catch(function () {});
    else copy(text + ' ' + ask).then(function () { b.textContent = '문제와 주소를 복사했습니다'; }, function () { b.textContent = ask; });
  }
  function send(b, text, url) {                              /* 이 길 보내기: 이 길의 한 줄과 주소 */
    if (navigator.share) navigator.share({ title: text, text: text, url: url }).catch(function () {});
    else copy(url).then(function () { b.textContent = '주소를 복사했습니다'; }, function () { b.textContent = url; });
  }
  HG.sendWalk = function (b, art) {                          /* 9(집에서 먼저 걸어 보기)를 마친 화면에서: 두 길이 있으면 어느 길이 좋을지 묻고, 하나뿐이면 그 길을 보낸다 */
    var q = $('[data-quiz]', art), s = $('[data-share]', art);
    if (q) quiz(b, q.dataset.quiz, walkUrl(art)); else if (s) send(b, s.dataset.share, walkUrl(art));
  };

  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-copy-text]');             /* 먼저 고칠 자리: 건의 문구 복사 (학교 페이지) */
    if (c) {
      copy(c.dataset.copyText).then(function () { c.textContent = '복사했습니다. 건의 글에 붙여 넣으세요'; },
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
    var b = e.target.closest('[data-copy],[data-share],[data-quiz],[data-print]'); if (!b) return;
    var art = b.closest('.walk') || $('#example .walk'), url = walkUrl(art);        /* 첫 화면의 그림 아래에 있는 단추는 그 길의 표가 있는 구획(#example)의 것이다 */

    if (b.hasAttribute('data-copy')) {                       /* 2. 물어볼 것 복사 */
      var text = $$('.tips li', art).map(function (li) { return '- ' + li.textContent; }).join('\n') + '\n' + url;
      copy(text).then(function () { b.textContent = '복사했습니다. 상담 메모에 붙여 넣으세요'; },
        function () { b.textContent = '복사하지 못했습니다. 위 글을 길게 눌러 직접 복사해 주세요'; });

    } else if (b.hasAttribute('data-share')) send(b, b.dataset.share, url);            /* 4. 보내기 */
    else if (b.hasAttribute('data-quiz')) quiz(b, b.dataset.quiz, url);
    else {                                                 /* 4. 이 길만 인쇄 */
      var sec = art.closest('section'), shape = $('details.shape', art), was = shape && shape.open;
      if (shape) shape.open = true;                          /* 종이에는 아스팔트 바탕의 길바닥 그림 대신 접어 둔 약도를 펼쳐 찍는다 */
      document.body.classList.add('printing'); art.classList.add('print-me'); if (sec) sec.classList.add('print-sec');
      window.print();
      setTimeout(function () { document.body.classList.remove('printing'); art.classList.remove('print-me'); if (sec) sec.classList.remove('print-sec'); if (shape) shape.open = was; }, 500);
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
  /* 학원 화면 맨 위의 ‘어느 학교에서 걸어가나요’: 저장한 학교가 그 가운데 있으면 노랗게 표시한다 (자리는 그대로 — 화면이 밀리지 않게) */
  var sv = HG.store('hg.school'), mine = sv && $('.jump a[data-sid="' + sv.id + '"]');
  if (mine) { mine.classList.add('mine'); mine.title = '저장한 학교'; }
})();

/* ===== 4. 목록 고르기 (학교 페이지) ===== */
/* 학교 페이지: 고른 조건에 따라 학원 목록이 바뀐다.
   종목(칩) · AI(그 AI의 답에 이번 주 나온 곳만. 고른 AI는 기기에 기억해 다른 학교에서도 그대로) · 순서(가까운 순 / 위험 구간 짧은 순 / AI가 많이 추천한 순)
   · 성인 대상 빼기 · 4주 만에 처음 나온 곳만 · 4주 내내 나온 곳만.
   조건에 맞는 곳이 없으면 그렇게 알린다. ‘이 학교 저장’은 이번 주 목록을 기기에 기억해 다음 주에 새 학원만 알려 준다. */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$;
  var rows = $('#rows'), filters = $('#filters'); if (!rows || !filters) return;
  filters.hidden = false;
  var items = $$('li', rows), leaf = '', count = $('#count'), ai = $('#ai');
  var mine = HG.store('hg.ai');                              /* 지난번에 고른 AI: 이 학교 근처에서도 추천한 AI일 때만 되살린다 */
  if (mine && $$('option', ai).some(function (o) { return o.value === mine; })) ai.value = mine;
  function apply() {
    var key = $('#sort').value, hide = $('#adult').checked, who = ai.value, n = 0;
    items.sort(function (a, b) { return key === 'ai' ? b.dataset.ai - a.dataset.ai || a.dataset.len - b.dataset.len : a.dataset[key] - b.dataset[key] || a.dataset.len - b.dataset.len; });
    items.forEach(function (li) {
      var ok = (!leaf || (leaf === '@new' ? li.dataset.new === '1' : leaf === '@steady' ? li.dataset.steady === '1' : li.dataset.leaf.split(' ').indexOf(leaf) >= 0)) && !(hide && li.dataset.adult === '1')
        && (!who || li.dataset.m.split(' ').indexOf(who) >= 0);
      li.hidden = !ok; if (ok) n++; rows.appendChild(li);
    });
    count.className = 'state';
    if (!n) count.textContent = HG.NOTE.filter;
    else count.textContent = (who ? '‘' + ai.options[ai.selectedIndex].dataset.name + '’ 답에 이번 주 나온 ' : '') + n + '곳을 보여 드립니다.';
    var prev = '';                                           /* 바로 위에 보이는 줄과 같은 길이면 띠와 한 줄을 접는다(같은 건물의 학원들) */
    items.forEach(function (li) { if (li.hidden) return; li.classList.toggle('same', !!li.dataset.sig && li.dataset.sig === prev); prev = li.dataset.sig || ''; });
    try { document.dispatchEvent(new CustomEvent('hg:rows')); } catch (e) {}   /* 학교 화면의 지도(5 다)에게: 보이는 줄이 바뀌었다 */
  }
  $$('.chip', filters).forEach(function (c) {
    c.addEventListener('click', function () { $$('.chip', filters).forEach(function (x) { x.classList.toggle('on', x === c); }); leaf = c.dataset.leaf; apply(); });
  });
  $('#sort').addEventListener('change', apply); $('#adult').addEventListener('change', apply);
  ai.addEventListener('change', function () { HG.store('hg.ai', ai.value); apply(); });
  apply();

  var save = $('#save'); if (!save) return;
  var cur = HG.store('hg.school');
  function names() { var o = {}; items.forEach(function (li) { o[li.dataset.pid] = $('.nm', li).textContent; }); return o; }
  if (cur && cur.id === save.dataset.sid) {
    save.textContent = '저장한 학교 (누르면 이번 주로 갱신)';
    var since = $('#since');
    if (since && cur.week && cur.week !== HG.WEEK) {          /* 다시 온 사람: 저장한 주와 이번 주를 비교한다 */
      var had = HG.had(cur), now = names(), here = HG.had({ pids: Object.keys(now), names: now }), fresh = [], gone = [];
      items.forEach(function (li) {
        if (had(li.dataset.pid, now[li.dataset.pid])) return;
        fresh.push(now[li.dataset.pid]);
        var t = document.createElement('b'); t.className = 'fresh'; t.textContent = '저장한 뒤 새로 나옴'; $('.meta', li).prepend(t, ' · ');
      });
      (cur.pids || []).forEach(function (p) { var n = cur.names && cur.names[p] || ''; if (!here(p, n)) gone.push(n); });
      var list = function (a) { var n = a.filter(Boolean); return n.length ? ' (' + n.slice(0, 4).join(', ') + (a.length > 4 ? ' 외' : '') + ')' : ''; };
      since.hidden = false;
      since.textContent = '저장한 ' + cur.week + ' 주와 비교하면: 새로 나온 학원 ' + fresh.length + '곳' + list(fresh) +
        ', 이번 주에는 나오지 않은 학원 ' + gone.length + '곳' + list(gone) + '.';
    }
  }
  save.addEventListener('click', function () {
    HG.store('hg.school', { id: save.dataset.sid, name: save.dataset.name, week: HG.WEEK, pids: items.map(function (li) { return li.dataset.pid; }), names: names() });
    save.textContent = HG.store('hg.school') ? '저장했습니다' : '이 브라우저는 저장을 막아 두었습니다';
  });
})();

/* ===== 5. 지도: 실제 길 모양 위의 위험 격자 ===== */
/* 지도는 다섯 군데에 있고 바탕(style)은 하나다. OpenStreetMap 자료를 OpenFreeMap 이 나눠 주는 벡터 타일에 아스팔트 색을 입히고, 건물은 흰 모형으로 세운다.
   가. 첫 화면(#loc): 이번 주 길. 정문 · 학원 · 두 길(최단경로 흰 띠, 안전경로 노란 띠) · 그 학교에서 걸어갈 수 있는 다른 AI 추천 학원(노란 점).
       지도가 읽는 값은 HTML 끝의 #locdata 에 함께 들어 있다. 따로 받는 것은 지도 라이브러리와 바탕 지도 타일뿐이다.
       묻는 동안에는 위험 격자를 감춰 둔다. 답을 고르면 격자가 바닥에서 솟고(상위 3% 빨강 · 7% 주황), 길바닥 그림의 아이가 걷는 만큼(hg:walk) 카메라가 따라 걷는다.
       넓은 화면에서는 왼쪽을 다 채우고, 좁은 화면에서는 길바닥 그림 아래에 온다. 라이브러리는 화면이 다 뜬 뒤에(좁은 화면은 지도 자리가 가까워지면) 받는다.
   나. 집에서 먼저 걸어 보기(9): 화면 가득 세운 모형에서 아이 뒤를 따라 걷는다. 이 구획의 바탕 · 띠 · 표지판을 같이 쓴다.
   다. 학교 화면(.fanbox): 정문에서 가는 길 전부와 AI 추천 학원. 약도가 먼저 보이고, 지도가 뜨면 그 자리를 넘겨받는다.
   라. 학원 화면의 왼쪽(#pst, 넓은 화면): 펼친 길의 두 띠. 그림의 아이를 따라 걷는다. 같이 걷기(/go/)의 미리 보기도 같은 것을 쓴다.
   마. 목록 화면의 왼쪽(지역 · 종목 · 질문, 넓은 화면): 읽고 있는 줄의 동네로 옮겨 간다. */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, B = HG.B, getJSON = HG.getJSON;
  var lib = null;
  var ROAD = '#26282c', PAVE = '#d4d6d8', HOT = '#de2016', WARM = '#ff8b00', SIGN = '#ffd400', MODEL = '#e4e5e7', PAINT = '#fafaf7';
  var FINE = window.matchMedia('(min-width:720px)').matches;      /* 넓은 화면에서는 건물과 띠의 모서리를 매끈하게 그린다 */
  /* 화면이 다 뜬 뒤 한가할 때. 바쁜 화면에서도 0.9초 안에는 시작한다 */
  function soon(f) { if (window.requestIdleCallback) window.requestIdleCallback(function () { f(); }, { timeout: 900 }); else setTimeout(f, 300); }
  function loadLib() {
    if (window.maplibregl) return Promise.resolve();
    if (lib) return lib;
    /* 지도 라이브러리(MapLibre GL JS 4.7.1): 배포할 때 같이 실은 것(<body data-ml>, site/render.py 의 vendor_map)을 이 사이트에서 받는다. 싣지 못한 배포이거나 받다가 실패하면 unpkg 에서 받는다 */
    lib = new Promise(function (ok, no) {
      var cdn = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl', own = document.body.dataset.ml ? B + '/assets/vendor/maplibre-gl' : '';
      var from = function (u, bad) {
        var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = u + '.css'; document.head.appendChild(l);
        var s = document.createElement('script'); s.src = u + '.js';
        s.onload = function () { ok(); }; s.onerror = function () { l.remove(); s.remove(); bad(); }; document.head.appendChild(s);
      };
      var give = function () { lib = null; no(new Error('lib')); };
      if (own) from(own, function () { from(cdn, give); }); else from(cdn, give);
    });
    return lib;
  }
  /* 지도 다섯 군데의 손짓은 같다. 마우스 휠과 손가락 하나는 화면을 내리는 데만 쓰고, 지도는 끌거나 + − 단추로(휴대폰은 손가락 둘로) 움직인다.
     MapLibre 의 cooperativeGestures 를 마우스에도 켜면 지도 위에서 화면을 내릴 때마다 지도가 어두워지고 영어 안내가 떠서, 손가락으로 만지는 기기에만 켠다. 지도가 띄우는 말도 우리말로 */
  var TOUCH = window.matchMedia('(pointer: coarse)').matches;
  var KO = { 'CooperativeGesturesHandler.MobileHelpText': '지도는 두 손가락으로 움직입니다', 'CooperativeGesturesHandler.WindowsHelpText': '지도는 Ctrl 을 누르고 굴리면 커집니다', 'CooperativeGesturesHandler.MacHelpText': '지도는 ⌘ 을 누르고 굴리면 커집니다',
    'NavigationControl.ZoomIn': '지도 크게', 'NavigationControl.ZoomOut': '지도 작게', 'NavigationControl.ResetBearing': '북쪽이 위로', 'AttributionControl.ToggleAttribution': '지도 출처', 'Map.Title': '지도', 'Marker.Title': '표지', 'Popup.Close': '닫기' };
  function mapOf(o) {
    return new maplibregl.Map(Object.assign({ antialias: FINE, attributionControl: false, maxPitch: 70, cooperativeGestures: TOUCH, scrollZoom: TOUCH, locale: KO,
      localIdeographFontFamily: '"Gothic A1","Apple SD Gothic Neo","Malgun Gothic",sans-serif' }, o));
  }
  /* 지도의 바탕: 길바닥과 같은 색. 땅은 아스팔트, 찻길은 한 단계 밝은 회색(큰길일수록 밝고 넓다), 건물은 윤곽만, 이름은 흰 칠 색.
     model 이면 그 동네의 건축 모형: 건물을 흰 모형으로 세우고(높이는 실제 render_height 의 0.4배: 다 세우면 아파트 사이의 길이 가려진다), 같은 모양을 바닥에 비껴 깔아 그림자로 쓴다 */
  function style(model) {
    var name = ['coalesce', ['get', 'name:ko'], ['get', 'name']];
    var bld = model ? [
      { id: 'bld-shade', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14,
        paint: { 'fill-color': '#000000', 'fill-opacity': 0.4, 'fill-translate-anchor': 'map', 'fill-translate': ['interpolate', ['exponential', 2], ['zoom'], 14, ['literal', [1, 1.3]], 16, ['literal', [4, 5.2]], 18, ['literal', [16, 21]]] } },
      { id: 'bld', type: 'fill-extrusion', source: 'omt', 'source-layer': 'building', minzoom: 14,
        paint: { 'fill-extrusion-color': MODEL, 'fill-extrusion-height': ['*', 0.4, ['coalesce', ['get', 'render_height'], 9]], 'fill-extrusion-base': ['*', 0.4, ['coalesce', ['get', 'render_min_height'], 0]], 'fill-extrusion-vertical-gradient': true } }
    ] : [{ id: 'bld', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14, paint: { 'fill-color': '#30343a', 'fill-outline-color': '#4b5057' } }];
    var s = { version: 8, glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
      sources: { omt: { type: 'vector', url: 'https://tiles.openfreemap.org/planet' } },
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': ROAD } },
        { id: 'green', type: 'fill', source: 'omt', 'source-layer': 'landcover', paint: { 'fill-color': '#2a2e2b' } },
        { id: 'park', type: 'fill', source: 'omt', 'source-layer': 'park', paint: { 'fill-color': '#2a2e2b' } },
        { id: 'water', type: 'fill', source: 'omt', 'source-layer': 'water', paint: { 'fill-color': '#1b1d20' } },
        { id: 'road', type: 'line', source: 'omt', 'source-layer': 'transportation',
          filter: ['all', ['==', ['geometry-type'], 'LineString'], ['!', ['in', ['get', 'class'], ['literal', ['rail', 'transit', 'ferry']]]]],
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: { 'line-color': ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], '#646a73', ['secondary', 'tertiary'], '#575c64', ['path', 'track'], '#41454b', '#4a4f56'],
            'line-width': ['interpolate', ['exponential', 1.6], ['zoom'], 12, ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], 1.6, ['secondary', 'tertiary'], 1, 0.4],
              16, ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], 13, ['secondary', 'tertiary'], 9, ['path', 'track'], 1.5, 5],
              18, ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], 40, ['secondary', 'tertiary'], 26, ['path', 'track'], 4, 14]] } },
        { id: 'road-name', type: 'symbol', source: 'omt', 'source-layer': 'transportation_name', minzoom: 15,
          layout: { 'symbol-placement': 'line', 'text-field': name, 'text-font': ['Noto Sans Regular'], 'text-size': 12.5 },
          paint: { 'text-color': '#d0d3d7', 'text-halo-color': ROAD, 'text-halo-width': 1.6 } },
        { id: 'poi', type: 'symbol', source: 'omt', 'source-layer': 'poi', minzoom: 15.2,
          filter: ['in', ['get', 'class'], ['literal', ['school', 'park', 'railway', 'hospital', 'town_hall', 'library', 'college']]],
          layout: { 'text-field': name, 'text-font': ['Noto Sans Regular'], 'text-size': 11.5, 'text-max-width': 7 },
          paint: { 'text-color': '#b4b8be', 'text-halo-color': ROAD, 'text-halo-width': 1.5 } }
      ] };
    var at = 0; while (at < s.layers.length && s.layers[at].id !== 'road-name') at++;
    Array.prototype.splice.apply(s.layers, [at, 0].concat(bld));      /* 건물은 찻길 위, 이름 아래 */
    if (model) s.light = { anchor: 'map', color: '#ffffff', intensity: 0.42, position: [1.3, 315, 38] };
    return s;
  }
  /* 격자 한 칸(50m)을 지도 좌표의 네모로. d: data/p/{학원}.json (cx · cy: 그 학원이 선 칸 안에서의 자리 m) */
  function cellsOf(d, H, least) {
    var kx = 111320 * Math.cos(d.lat * Math.PI / 180), ky = 110540, C = { 3: HOT, 2: WARM, 1: SIGN };
    return { type: 'FeatureCollection', features: d.cells.filter(function (c) { return c[2] >= least; }).map(function (c) {
      var x0 = (c[0] * 50 - d.cx) / kx + d.lon, y0 = (c[1] * 50 - d.cy) / ky + d.lat, x1 = x0 + 50 / kx, y1 = y0 + 50 / ky;
      return { type: 'Feature', properties: { h: H[c[2]], c: C[c[2]] }, geometry: { type: 'Polygon', coordinates: [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]] } };
    }) };
  }
  function ln(pts) { return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: pts.map(function (p) { return [p[0], p[1]]; }) } }; }
  function hotOf(pts) {                               /* 길 가운데 위험 상위 3% 칸을 지나는 토막들 */
    var o = [];
    for (var i = 0; i + 1 < pts.length; i++) if (Math.max(pts[i][2], pts[i + 1][2]) === 3) o.push(ln([pts[i], pts[i + 1]]));
    return { type: 'FeatureCollection', features: o };
  }
  /* 길을 너비 w(m)의 띠로: 모형 위에서는 길을 선으로 긋지 않고 이 띠를 세운다(모서리는 이어 붙인다) */
  function band(pts, w, lat) {
    var kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110540, X = [], L = [], R = [], i;
    pts.forEach(function (p) { var q = [p[0] * kx, p[1] * ky], z = X[X.length - 1]; if (!z || Math.hypot(q[0] - z[0], q[1] - z[1]) > 0.3) X.push(q); });
    if (X.length < 2) return null;
    var dir = function (a, b) { var l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
    for (i = 0; i < X.length; i++) {
      var d1 = dir(X[Math.max(0, i - 1)], X[Math.max(1, i)]), d2 = dir(X[Math.min(X.length - 2, i)], X[Math.min(X.length - 1, i + 1)]);
      var mx = -(d1[1] + d2[1]), my = d1[0] + d2[0], ml = Math.hypot(mx, my);
      if (ml < 0.01) { mx = -d2[1]; my = d2[0]; } else { mx /= ml; my /= ml; }
      var k = (w / 2) / Math.max(0.4, mx * -d2[1] + my * d2[0]);
      L.push([(X[i][0] + mx * k) / kx, (X[i][1] + my * k) / ky]); R.push([(X[i][0] - mx * k) / kx, (X[i][1] - my * k) / ky]);
    }
    var ring = L.concat(R.reverse()); ring.push(ring[0]);
    return ring;
  }
  /* 길 하나의 띠들: 바탕 띠(col) 하나와, 위험 상위 3% 칸을 지나는 토막마다 더 넓은 붉은 띠(hot: 답이 나오면 솟는다) */
  function ribbons(pts, col, lat, w) {
    w = w || 3.4;
    var base = [], hot = [], run = [], i, ring = band(pts, w, lat);
    if (ring) base.push({ type: 'Feature', properties: { c: col }, geometry: { type: 'Polygon', coordinates: [ring] } });
    var end = function () { var r = run.length > 1 && band(run, w * 1.45, lat); if (r) hot.push({ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [r] } }); run = []; };
    for (i = 0; i + 1 < pts.length; i++) {
      if (Math.max(pts[i][2], pts[i + 1][2]) === 3) { if (!run.length) run.push(pts[i]); run.push(pts[i + 1]); } else end();
    }
    end();
    return { base: { type: 'FeatureCollection', features: base }, hot: { type: 'FeatureCollection', features: hot } };
  }
  /* 길 위에서 처음부터 f(0~1)만큼 간 자리 */
  function along(pts, f, lat) {
    var kx = Math.cos((lat || pts[0][1]) * Math.PI / 180), seg = [], total = 0, i;
    for (i = 0; i + 1 < pts.length; i++) { var L = Math.hypot((pts[i + 1][0] - pts[i][0]) * kx, pts[i + 1][1] - pts[i][1]); seg.push(L); total += L; }
    var want = Math.max(0, Math.min(1, f)) * total; i = 0;
    while (i < seg.length - 1 && want > seg[i]) { want -= seg[i]; i++; }
    var t = seg[i] ? Math.min(1, want / seg[i]) : 0;
    return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t];
  }
  function sign(m, p, html, cls, opt) {               /* 지도 위의 표지판(정문 · 학원 · 번호) */
    var el = document.createElement(opt && opt.btn ? 'button' : 'div');
    if (opt && opt.btn) { el.type = 'button'; el.setAttribute('aria-label', opt.btn); }
    el.className = 'mk ' + cls; el.innerHTML = html;
    new maplibregl.Marker({ element: el, anchor: (opt && opt.anchor) || 'bottom', offset: (opt && opt.offset) || [0, -10] }).setLngLat([p[0], p[1]]).addTo(m);
    return el;
  }
  /* 읽고 있는 줄: 화면 위에서 40% 자리에 걸친 줄. 손을 움직여 다른 줄에 올리면 그 줄. 바뀌고 0.25초 머물면 set 을 부르고, 그 줄에 now 를 단다 */
  function reader(rows, set, top) {
    if (!rows.length) return;
    var cur = null, wait = 0, tick = 0;
    var go = function (row) {
      if (row === cur) return; if (cur) cur.classList.remove('now'); cur = row; if (row) row.classList.add('now');
      clearTimeout(wait); wait = setTimeout(function () { if (row) set(row); else top(); }, 250);
    };
    var look = function () {
      tick = 0; var y = window.innerHeight * 0.4, best = rows[0], i;
      if (top && window.scrollY < 40) return go(null);
      for (i = 0; i < rows.length; i++) { if (rows[i].getBoundingClientRect().top <= y) best = rows[i]; else break; }
      go(best);
    };
    window.addEventListener('scroll', function () { if (!tick) tick = requestAnimationFrame(look); }, { passive: true });
    rows.forEach(function (r) {
      r.addEventListener('mousemove', function (e) { if (e.movementX || e.movementY) go(r); });
      r.addEventListener('focusin', function () { go(r); });
    });
    if (!top || window.scrollY >= 40) { cur = rows[0]; cur.classList.add('now'); }      /* 처음에는 첫 줄: 무대가 그 줄로 시작한다. top 이 있으면 화면 맨 위에서는 어느 줄도 고르지 않는다 */
  }
  HG.mapkit = { load: loadLib, map: mapOf, style: style, cells: cellsOf, line: ln, hot: hotOf, along: along, band: band, ribbons: ribbons, sign: sign };

  /* --- 가. 첫 화면의 지도 --- */
  (function () {
    var box = $('#loc'), el = box && $('#locmap'), scene = $('#scene'); if (!box || !el || !scene) return;
    var wide = window.matchMedia('(min-width:720px)'), home = $('.lead') || box.parentNode, after = $('#locslot'), m = null, D = null, R = null, told = !scene.classList.contains('ask'), last = null, grow = 0, started = false, pad = null, fit = null;
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, look = null, cam = 0, over = null, PITCH = 52, LOW = 2.4, HIGH = 6.6;
    var seen = '', turn = 0, peek = null, pvGate = null, pvLines = null, bnd = null, brg1 = null;      /* 무대에서 미리 보는 학교(아래 preview) */
    function seat() {                                  /* 넓은 화면: 왼쪽 열(학교 입력 칸 아래)로 · 좁은 화면: 길바닥 그림 아래(HTML 에 적힌 자리)로 */
      var to = wide.matches ? home : (after || home), why = $('.why');
      if (to === home) {
        if (box.parentNode !== home) home.insertBefore(box, $('.why', home) || null);
        if (why && why.parentNode !== home) home.appendChild(why);      /* 지도 아래의 한 문단도 같이 */
        box.classList.remove('put');
      }
      else { if (box.previousElementSibling !== after) after.after(box); box.classList.add('put'); }
      if (m) { m.resize(); if (fit) fit(); }
    }
    function fail() {                                  /* 지도를 받지 못했다: 자리는 그대로 두고(다른 것이 밀리지 않게) 그 안에 알린다. 길바닥 그림과 표는 그대로다 */
      if (m) { try { m.remove(); } catch (e) {} m = null; }
      box.classList.add('off'); el.innerHTML = '<p class="state">' + HG.NOTE.locFail + '</p>';
      var lg = $('.lgd', box); if (lg) lg.hidden = true;
    }
    function rise() {                                  /* 답이 나오면: 위험 격자가 바닥에서 솟고(붉은 · 주황 포장), 길의 위험 구간은 붉은 띠로 더 높이 솟는다. 0.7초 */
      if (!m || !m.getLayer('cells')) return;
      if (opening && HG.endOpening) HG.endOpening();
      if (seen && peek) peek('');                    /* 다른 학교를 미리 보던 중이면 이번 주 길로 돌아와서 솟는다 */
      ['hot', 'hot2'].forEach(function (id) { if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', 'visible'); });
      var t0 = performance.now();
      cancelAnimationFrame(grow);
      (function up(now) {
        if (!m) return;
        var k = calm ? 1 : Math.min(1, (now - t0) / 700), e = 1 - Math.pow(1 - k, 3);
        m.setPaintProperty('cells', 'fill-extrusion-height', ['*', ['get', 'h'], e]);
        m.setPaintProperty('cells', 'fill-extrusion-opacity', 0.94 * Math.min(1, e * 2));
        ['hot', 'hot2'].forEach(function (id) { if (m && m.getLayer(id)) m.setPaintProperty(id, 'fill-extrusion-height', LOW + (HIGH - LOW) * e); });
        if (k < 1) grow = requestAnimationFrame(up);
      })(t0);
      box.classList.add('told');
    }
    /* 아이가 걷는 만큼 카메라가 그 뒤 위에서 따라 걷는다(길 방향으로 천천히 돈다). 출발 자리로 돌아오면 다시 동네 전체 */
    function follow(pts, f, here) {
      if (calm || !over || seen) return;
      if (!wide.matches) { if (look !== null) { look = null; over(0); } return; }      /* 좁은 화면에서는 지도가 길바닥 그림 아래에 있다: 걷는 동안 보이지 않으므로 따라가지 않고 길 전체를 보여 준다 */
      if (f <= 0.006) { if (look !== null) { look = null; cancelAnimationFrame(cam); over(900); } return; }
      var a = along(pts, Math.max(0, f - 0.05), D.lat), c = along(pts, Math.min(1, f + 0.08), D.lat);
      var brg = Math.atan2((c[0] - a[0]) * Math.cos(D.lat * Math.PI / 180), c[1] - a[1]) * 180 / Math.PI;
      if (look === null) look = brg; else look += (((brg - look + 540) % 360) - 180) * 0.3;
      cancelAnimationFrame(cam);
      cam = requestAnimationFrame(function () {
        if (!m) return;
        var h = el.clientHeight, big = el.clientWidth >= 600, top = big && pad ? pad().top : Math.round(h * 0.3);
        m.easeTo({ center: [here[0], here[1]], bearing: look, zoom: el.clientWidth < 520 ? 17.1 : big ? 17.9 : 17.4, pitch: big ? 58 : 54, duration: 260, easing: function (x) { return x; }, padding: { top: top, bottom: 0, left: 0, right: 0 } });
      });
    }
    function put(d) {                                  /* 길바닥 그림의 아이가 선 자리로 */
      last = d; if (!m || !R) return;
      if (opening && HG.endOpening && d.f > 0.006) HG.endOpening();
      if (seen && peek && d.f > 0.006) peek('');       /* 걷기 시작하면 무대는 다시 이번 주 길을 따라간다 */
      var pts = d.r === 'safe' && R.safe ? R.safe : R.short, src = m.getSource('me'), here = along(pts, d.f, D.lat);
      if (src) src.setData({ type: 'Point', coordinates: here });
      follow(pts, d.f, here);
    }
    /* 처음 한 번의 장면(넓은 화면, 이 탭에서 처음 열었을 때만): 찻길만 보이는 높이에서 동네로 내려오는 동안 건물이 솟고, 다 내려오면 정문에서 두 길이 학원까지 그어진다.
       건물 높이를 배율에 묶어 두어(14에서 0, 16에서 다 섬) 내려오는 것만으로 솟는다. 손을 대거나, 글자를 치거나, 화면을 내리면 바로 끝난 모습이 된다 */
    var opening = false;
    function firstTime() { try { if (sessionStorage.getItem('hg.seen')) return false; sessionStorage.setItem('hg.seen', '1'); return true; } catch (e) { return false; } }
    function head(pts, f) {                            /* 길의 처음부터 f(0~1)까지 */
      var kx = Math.cos(pts[0][1] * Math.PI / 180), L = [], sum = 0, i, o = [pts[0]];
      for (i = 0; i + 1 < pts.length; i++) { L.push(Math.hypot((pts[i + 1][0] - pts[i][0]) * kx, pts[i + 1][1] - pts[i][1])); sum += L[i]; }
      var left = sum * f;
      for (i = 0; i < L.length; i++) { if (left >= L[i]) { o.push(pts[i + 1]); left -= L[i]; } else { var t = L[i] ? left / L[i] : 0; o.push([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t, pts[i][2]]); break; } }
      return o;
    }
    function open(drawn, wide6, r, d) {
      var evs = ['wheel', 'touchstart', 'pointerdown', 'keydown'], raf = 0, wait = 0, landed = false, blank = { type: 'FeatureCollection', features: [] };
      var paint = function (f) { var w = wide6(); drawn.forEach(function (x) { m.getSource(x[0]).setData(f > 0 ? ribbons(f < 1 ? head(x[1], f) : x[1], x[2], d.lat, w).base : blank); }); };
      var end = function () {                          /* 끝난 모습: 제자리의 카메라 · 다 선 건물 · 다 그어진 길 · 표지 */
        if (!opening) return; opening = false; clearTimeout(wait); cancelAnimationFrame(raf);
        evs.forEach(function (e) { window.removeEventListener(e, end); }); window.removeEventListener('scroll', end);
        if (!m) return; if (!landed && look === null && !seen) over(500);
        style(true).layers.forEach(function (l) { if (l.id === 'bld') m.setPaintProperty('bld', 'fill-extrusion-height', l.paint['fill-extrusion-height']); if (l.id === 'bld-shade') m.setPaintProperty('bld-shade', 'fill-opacity', l.paint['fill-opacity']); });
        drawn.forEach(function (x) { var g = ribbons(x[1], x[2], d.lat, wide6()); m.getSource(x[0]).setData(g.base); m.getSource(x[3]).setData(g.hot); });
        box.classList.remove('opening', 'gate');
      };
      HG.endOpening = end;                             /* 길을 고르거나 걷기 시작하면(rise · put · 찾기) 먼저 끝낸다 */
      evs.forEach(function (e) { window.addEventListener(e, end, { passive: true }); }); window.addEventListener('scroll', end, { passive: true });
      paint(0);
      var down = function () {
        clearTimeout(wait); if (!opening || !m) return;
        var c = m.cameraForBounds(bnd, { padding: pad(), bearing: brg1() }); if (!c) return end();
        m.easeTo({ center: c.center, zoom: c.zoom, bearing: brg1(), pitch: PITCH, duration: 2900, easing: function (x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; } });
        m.once('moveend', function () {
          if (!opening) return; landed = true; box.classList.add('gate');
          var t0 = 0; raf = requestAnimationFrame(function go(t) { if (!opening || !m) return; if (!t0) t0 = t; var k = Math.min(1, (t - t0) / 1100); paint(1 - Math.pow(1 - k, 2)); if (k < 1) raf = requestAnimationFrame(go); else end(); });
        });
      };
      m.once('idle', down); wait = setTimeout(down, 3500);
    }
    function draw(d) {
      var r = d; D = d; R = r;
      var b = new maplibregl.LngLatBounds(); r.short.concat(r.safe || []).forEach(function (p) { b.extend([p[0], p[1]]); });
      bnd = b;
      /* 무대(넓은 화면)에서는 한 줄 설명과 학교 입력 칸이 지도 위에 얹혀 있다. 길이 보일 자리를 잰다.
         목록이 접혀 있으면 입력 칸 아래(below). 찾은 목록이 펼쳐져 있으면 그 아래와 오른쪽(right) 가운데 더 넓은 쪽. 둘 다 좁으면 목록을 접었을 때의 자리(none) */
      var stage = window.matchMedia('(min-width:1100px)'), spot = function () {
        var s = el.getBoundingClientRect(), f = $('#find'), st = $('#findState'), h = $('h1', home);
        if (!f || !st) return { at: 'below', pad: { top: 40, bottom: 150, left: 90, right: 90 } };
        var fr = f.getBoundingClientRect(), sr = st.getBoundingClientRect(), open = fr.bottom - sr.bottom > 40;
        var top = Math.max(0, Math.round(fr.bottom - s.top)) + 40, below = { at: 'below', pad: { top: top, bottom: 150, left: 90, right: 90 } };
        if (!open) return below;
        var left = Math.round(fr.right - s.left) + 40, topR = (h ? Math.max(0, Math.round(h.getBoundingClientRect().bottom - s.top)) : 0) + 34;
        var roomB = Math.min(s.width - 180, s.height - top - 150), roomR = Math.min(s.width - left - 60, s.height - topR - 120);
        if (Math.max(roomB, roomR) < 230) return { at: 'none', pad: { top: Math.max(0, Math.round(sr.bottom - s.top)) + 56, bottom: 150, left: 90, right: 90 } };
        return roomB >= roomR ? below : { at: 'right', pad: { top: topR, bottom: 120, left: left, right: 60 } };
      };
      pad = function () {
        if (stage.matches) return spot().pad;
        var w = el.clientWidth, side = w < 420 ? 70 : 56; return { top: 66, bottom: 40, left: side, right: side };   /* 표지판이 지도 밖으로 잘리지 않을 만큼 */
      };
      var z = r.short[r.short.length - 1], a0 = r.short[0], az = Math.atan2((z[0] - a0[0]) * Math.cos(d.lat * Math.PI / 180), z[1] - a0[1]) * 180 / Math.PI;
      /* 서는 방향: 가로로 긴 틀에서는 길이 왼쪽 아래(정문)에서 오른쪽 위(학원)로 눕고, 세로로 긴 틀에서는 정문에서 학원 쪽을 보고 선다 */
      var brg0 = brg1 = function () { return az + (el.clientWidth >= el.clientHeight ? -55 : 12); };
      over = function (ms) { if (m) m.fitBounds(b, { padding: pad(), pitch: PITCH, bearing: brg0(), duration: ms || 0, animate: !!ms }); };
      fit = function () { if (look === null) over(0); };
      var look0 = style(true);
      opening = stage.matches && !calm && !told && !(last && last.f > 0.006) && window.scrollY < 80 && !($('#q') && $('#q').value) && firstTime();
      if (opening) {
        look0.layers.forEach(function (l) { if (l.id === 'bld') l.paint['fill-extrusion-height'] = ['interpolate', ['linear'], ['zoom'], 14, 0, 16, l.paint['fill-extrusion-height']]; if (l.id === 'bld-shade') l.paint['fill-opacity'] = ['interpolate', ['linear'], ['zoom'], 14.4, 0, 16, 0.4]; });
        box.classList.add('opening');
      }
      try {
        m = mapOf({ container: el, style: look0, bounds: b, fitBoundsOptions: { padding: pad(), bearing: brg0(), pitch: PITCH }, pitch: PITCH, bearing: brg0() });
      } catch (e) { return fail(); }
      HG.map = m;                                      /* 공유 그림을 찍을 때(tests/go_check.py --shot) 카메라를 옮기는 데 쓴다 */
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right'); if (wide.matches && window.innerWidth >= 1100) m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
      if (opening) m.jumpTo({ zoom: 14.05, pitch: 26, bearing: brg0() + 46 });
      var dead = false, ready = false;                /* 처음 뜨기 전에 난 오류만 ‘못 받음’이다. 뜬 뒤의 타일 한 장 실패는 지도를 내리지 않는다 */
      m.on('error', function () { if (!dead && m && !ready) { dead = true; fail(); } });
      m.on('load', function () {
        ready = true;
        /* 위험 격자: 건물과 겹치지 않게 낮은 판으로(상위 3% 2m · 7% 1.2m). 건물 그림자 아래에 깔린다 */
        m.addSource('cells', { type: 'geojson', data: cellsOf(d, { 3: 2, 2: 1.2 }, 2) });
        m.addLayer({ id: 'cells', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': 0, 'fill-extrusion-opacity': 0 } }, 'bld-shade');
        /* 두 길: 솟은 띠(최단경로 흰 칠, 안전경로 노랑). 위험 구간의 붉은 띠는 답이 나올 때까지 감춘다 */
        var wide6 = function () { return Math.max(3.4, 6.5 * 78271.5 * Math.cos(d.lat * Math.PI / 180) / Math.pow(2, m.getZoom())); };   /* 멀리서 봐도 띠가 6px 쯤은 되게 */
        var drawn = [], ww = wide6();
        var rib = function (id, pts, col, hid) {
          var g = ribbons(pts, col, d.lat, ww); drawn.push([id, pts, col, hid]);
          m.addSource(id, { type: 'geojson', data: g.base });
          m.addLayer({ id: id, type: 'fill-extrusion', source: id, paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': id === 'safe' ? LOW - 0.5 : LOW } });      /* 두 길이 겹치는 곳에서 최단경로가 위에 오게 조금 낮춘다(같은 높이면 두 색이 얼룩진다) */
          m.addSource(hid, { type: 'geojson', data: g.hot });
          m.addLayer({ id: hid, type: 'fill-extrusion', source: hid, paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': LOW }, layout: { visibility: 'none' } });
        };
        if (r.safe) rib('safe', r.safe, SIGN, 'hot2');
        rib('short', r.short, PAINT, 'hot');
        m.on('zoomend', function () {                 /* 배율이 크게 바뀌면 띠 너비를 다시 잰다 */
          var w2 = wide6(); if (Math.abs(w2 - ww) / ww < 0.25) return; ww = w2;
          drawn.forEach(function (x) { var g = ribbons(x[1], x[2], d.lat, ww); m.getSource(x[0]).setData(g.base); m.getSource(x[3]).setData(g.hot); });
        });
        /* 이 학교에서 걸어갈 수 있는 다른 AI 추천 학원: 길의 끝점 */
        var oth = (d.oth || []).map(function (e) { return { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [e[0], e[1]] } }; });
        m.addSource('oth', { type: 'geojson', data: { type: 'FeatureCollection', features: oth } });
        m.addLayer({ id: 'oth', type: 'circle', source: 'oth', paint: { 'circle-radius': 4.5, 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 2 } });
        m.addSource('me', { type: 'geojson', data: { type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] } });
        m.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 8, 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 3 } });
        sign(m, r.short[0], HG.esc(box.dataset.gate), 'gate');
        sign(m, r.short[r.short.length - 1], HG.esc(box.dataset.name) + '<b>' + HG.esc(box.dataset.ai) + '</b>', 'dest');
        if (r.safe) {                                  /* 번호 표지: 누르면 길바닥 그림에서 그 길을 고른 것과 같다 */
          var pick = function (which) { return function () { var p = $('[data-r="' + which + '"]', scene); if (p) p.click(); }; };
          sign(m, along(r.short, 0.45, d.lat), '1', 'no', { anchor: 'center', offset: [0, 0], btn: '1번 길 고르기' }).addEventListener('click', pick('short'));
          sign(m, along(r.safe, 0.5, d.lat), '2', 'no', { anchor: 'center', offset: [0, 0], btn: '2번 길 고르기' }).addEventListener('click', pick('safe'));
        }
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');   /* 출처는 지도 아래 글에 적혀 있다: 지도 위의 것은 접어 둔다 */
        if (told) rise();
        if (last) put(last);
        var lg = $('.lgd', box); if (lg) lg.hidden = false;
        box.classList.add('on');
        if (opening) open(drawn, wide6, r, d);
        /* 무대에서 찾기(넓은 화면): 학교가 찾아지면 그 동네의 모형으로 날아가, 정문에서 AI 추천 학원까지 가는 길 전부를 노란 띠로 세운다(사고 위험 상위 3% 구간은 붉은 띠).
           찾은 줄을 누르면 전처럼 그 학교 화면으로 간다. 글자를 지우거나, 오른쪽 그림에서 길을 고르거나 걷기 시작하면 이번 주 길로 돌아온다.
           읽는 것은 학교 화면의 지도와 같은 자료(data/s/{학교}.json)이고, 한 번 읽은 학교는 다시 받지 않는다 */
        var none = { type: 'FeatureCollection', features: [] }, got = {}, pvSign = null, pvLgd = null, lgd = $('.lgd', box), at0 = '';
        m.addSource('pv', { type: 'geojson', data: none }); m.addSource('pv-hot', { type: 'geojson', data: none }); m.addSource('pv-door', { type: 'geojson', data: none });
        m.addLayer({ id: 'pv', type: 'fill-extrusion', source: 'pv', paint: { 'fill-extrusion-color': SIGN, 'fill-extrusion-height': LOW } });
        m.addLayer({ id: 'pv-hot', type: 'fill-extrusion', source: 'pv-hot', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': HIGH } });
        m.addLayer({ id: 'pv-door', type: 'circle', source: 'pv-door', paint: { 'circle-radius': 5.5, 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 2.5 } });
        var mine = ['cells', 'safe', 'short', 'hot', 'hot2', 'oth', 'me'];
        var swap = function (on) {                     /* on: 이번 주 길을 보인다 / off: 찾은 학교의 길에 자리를 내준다 */
          mine.forEach(function (id) { if (m.getLayer(id) && !((id === 'hot' || id === 'hot2') && !told)) m.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none'); });
          el.classList.toggle('pv', !on);
          if (lgd) lgd.hidden = !on;
          if (pvLgd) pvLgd.hidden = on;
        };
        var ribs = function () {
          var base = [], hot = [], w = wide6();
          (pvLines || []).forEach(function (pts) { var g = ribbons(pts, SIGN, pvGate[1], w); base = base.concat(g.base.features); hot = hot.concat(g.hot.features); });
          m.getSource('pv').setData({ type: 'FeatureCollection', features: base }); m.getSource('pv-hot').setData({ type: 'FeatureCollection', features: hot });
        };
        m.on('zoomend', function () { if (seen && pvLines) ribs(); });
        var showSchool = function (S, name) {
          var bb = new maplibregl.LngLatBounds(), doors = [], short = (name || S.name || '').replace(/등학교$/, '');
          pvGate = [S.gate[1], S.gate[0]]; bb.extend(pvGate);
          pvLines = (S.lines || []).map(function (l) { return l[1]; }).filter(function (pts) { return pts && pts.length > 1; });
          pvLines.forEach(function (pts) {
            pts.forEach(function (q) { bb.extend([q[0], q[1]]); });
            var e = pts[pts.length - 1]; doors.push({ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [e[0], e[1]] } });
          });
          /* 이번 주 문제의 학교를 찾았는데 아직 답을 고르지 않았다면 붉은 띠는 감춘다(답을 먼저 보이지 않으려고) */
          var same = Math.abs(pvGate[0] - r.short[0][0]) < 3e-4 && Math.abs(pvGate[1] - r.short[0][1]) < 3e-4, quiet = same && !told;
          m.setLayoutProperty('pv-hot', 'visibility', quiet ? 'none' : 'visible');
          if (!pvLgd && lgd) { pvLgd = document.createElement('p'); pvLgd.className = 'lgd pvl'; lgd.parentNode.appendChild(pvLgd); }
          if (pvLgd) pvLgd.innerHTML = '<span><i class="k way"></i>' + HG.esc(short) + ' 정문에서 AI 추천 학원 ' + pvLines.length + '곳까지 걷는 길</span>' + (quiet ? '' : ' <span><i class="k l3"></i>사고 위험 상위 3% 구간</span>');
          swap(false); ribs(); m.getSource('pv-door').setData({ type: 'FeatureCollection', features: doors });
          if (pvSign) pvSign.remove();
          var tag = document.createElement('div'); tag.className = 'mk gate pvk'; tag.textContent = short + ' 정문';
          pvSign = new maplibregl.Marker({ element: tag, anchor: 'bottom', offset: [0, -10] }).setLngLat(pvGate).addTo(m);
          cancelAnimationFrame(cam); look = null;
          /* 건물 모형이 보이는 배율(14.3)보다 멀어지지 않는다: 길이 멀리까지 뻗은 학교는 정문 둘레를 보이고 먼 길은 화면 밖으로 나간다 */
          var sp = spot(), brg = m.getBearing(), c = m.cameraForBounds(bb, { padding: sp.pad, bearing: brg, maxZoom: 17.2 }), ZMIN = 14.3;
          at0 = sp.at;
          if (c && c.zoom < ZMIN) {
            var k = Math.pow(2, c.zoom - ZMIN), sw = bb.getSouthWest(), ne = bb.getNorthEast(), near = function (q) { return [pvGate[0] + (q.lng - pvGate[0]) * k, pvGate[1] + (q.lat - pvGate[1]) * k]; };
            bb = new maplibregl.LngLatBounds(near(sw), near(ne));
          }
          m.fitBounds(bb, { padding: sp.pad, pitch: PITCH, bearing: brg, duration: calm ? 0 : 2200, maxZoom: 17.2 });
        };
        peek = function (sid, name) {
          if (!m) return;
          if (!sid || !stage.matches || spot().at === 'none') {      /* 찾은 학교가 없거나 세울 자리가 없다: 이번 주 길로 */
            if (!seen) return; seen = ''; turn++; pvLines = null;
            ['pv', 'pv-hot', 'pv-door'].forEach(function (id) { m.getSource(id).setData(none); });
            if (pvSign) { pvSign.remove(); pvSign = null; }
            swap(true); look = null; over(calm ? 0 : 1400); return;
          }
          if (sid === seen) { if (got[sid] && spot().at !== at0) showSchool(got[sid], name); return; }      /* 같은 학교: 목록 길이가 달라져 자리가 바뀌었으면 다시 맞춘다 */
          seen = sid; var n = ++turn;
          (got[sid] ? Promise.resolve(got[sid]) : getJSON(B + '/data/s/' + sid + '.json')).then(function (S) {
            got[sid] = S; if (n === turn && m) showSchool(S, name);
          }).catch(function () { if (n === turn) seen = ''; });
        };
        var hitsEl = $('#hits'), wait = 0, sidOf = function (a) { return a && (a.getAttribute('href').match(/\/s\/([^\/]+)\//) || [])[1]; };
        var first = function () { var a = $('a[href*="/s/"]', hitsEl), b = a && $('b', a); peek(sidOf(a) || '', b ? b.textContent : ''); };
        if (hitsEl && 'MutationObserver' in window) {
          new MutationObserver(function () {
            home.classList.toggle('finding', hitsEl.children.length > 0);      /* 목록이 펼쳐진 동안 오른쪽 위 설명은 접어 자리를 낸다 */
            clearTimeout(wait); wait = setTimeout(first, 350);
          }).observe(hitsEl, { childList: true });
          hitsEl.addEventListener('mouseover', function (e) {      /* 여러 학교가 찾아졌을 때: 손을 올린 줄의 학교로 */
            var a = e.target.closest('a[href*="/s/"]'), id = sidOf(a), b = a && $('b', a);
            if (id) { clearTimeout(wait); peek(id, b ? b.textContent : ''); }
          });
          hitsEl.addEventListener('focusin', function (e) {        /* 자판으로 줄을 옮길 때도 같다 */
            var a = e.target.closest('a[href*="/s/"]'), id = sidOf(a), b = a && $('b', a);
            if (id) { clearTimeout(wait); peek(id, b ? b.textContent : ''); }
          });
          if (hitsEl.children.length) { home.classList.add('finding'); first(); }
        }
      });
    }
    function start() {
      if (started) return; started = true;
      var d; try { d = JSON.parse(($('#locdata') || {}).textContent || box.dataset.loc); } catch (e) { return fail(); }      /* 좌표와 격자 등급: 본문 끝의 #locdata */
      loadLib().then(function () { seat(); draw(d); }).catch(fail);
    }
    scene.addEventListener('hg:walk', function (e) { put(e.detail); });
    scene.addEventListener('hg:told', function () { told = true; rise(); });
    if (wide.addEventListener) wide.addEventListener('change', seat);
    var rs = 0; window.addEventListener('resize', function () { clearTimeout(rs); rs = setTimeout(function () { if (m) { m.resize(); if (fit) fit(); } }, 200); });
    var go = function () {
      seat();
      if (wide.matches || !('IntersectionObserver' in window)) { soon(start); return; }
      var io = new IntersectionObserver(function (en) { if (en.some(function (x) { return x.isIntersecting; })) { io.disconnect(); start(); } }, { rootMargin: '300px 0px' });   /* 좁은 화면: 지도 자리가 300px 앞으로 다가오면 받는다(첫 화면만 보고 가는 사람에게는 받지 않는다) */
      io.observe(box);
    };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();

  /* --- 다. 학교 화면의 지도 --- */
  /* 그 학교 정문에서 AI 추천 학원까지 가는 길 전부(data/s/{학교}.json 의 lines)를 실제 지도에 올린다. 길은 보도 색, 위험 상위 3% 구간은 빨강, 학원은 노란 점과 이름.
     학원을 누르면 그 길이 굵어지고 표지(이름 · 추천한 AI 수 · 위험 구간)가 서며, 아래 목록의 그 줄이 보이게 온다. 목록에서 종목 · AI 를 고르면 지도의 학원도 같이 걸러진다.
     약도(그려 둔 SVG)는 처음부터 보이고, 지도가 다 뜨면 같은 크기의 그 자리를 넘겨받는다. 지도를 받지 못하면 약도가 그대로 남는다. */
  (function () {
    var fig = $('.fanbox[data-s]'), el = fig && $('#smap', fig); if (!fig || !el) return;
    var m = null, pop = null, lis = {}, picked = '';
    HG.$$('#rows li[data-pid]').forEach(function (li) { lis[li.dataset.pid] = li; });
    function shown() { return Object.keys(lis).filter(function (k) { return !lis[k].hidden; }); }
    function filter() {
      if (!m || !m.getLayer('ways')) return;
      var on = ['in', ['get', 'pid'], ['literal', shown()]];
      ['ways-case', 'ways', 'hots', 'doors', 'names'].forEach(function (id) { if (m.getLayer(id)) m.setFilter(id, on); });
      if (picked && lis[picked] && lis[picked].hidden) pick('');
    }
    function pick(pid, fromMap) {
      picked = pid;
      if (!m) return;
      var one = ['==', ['get', 'pid'], pid || '-'];
      ['way-on-case', 'way-on', 'hot-on'].forEach(function (id) { if (m.getLayer(id)) m.setFilter(id, one); });
      if (pop) { pop.remove(); pop = null; }
      var li = lis[pid]; if (!li) return;
      var f = m.querySourceFeatures('doors', { filter: one })[0] || null, at = f ? f.geometry.coordinates : null;
      if (!at) return;
      var l3 = +li.dataset.l3, a = $('.nm', li);
      pop = new maplibregl.Popup({ closeButton: false, offset: 12, className: 'sp', maxWidth: '260px' }).setLngLat(at)
        .setHTML('<b>' + HG.esc(a.textContent) + '</b><span>이번 주 AI ' + (+li.dataset.ai) + '곳이 추천 · ' + (l3 ? '위험 구간 ' + l3 + 'm' : '위험 구간 없음') + '</span><a href="' + HG.esc(a.getAttribute('href')) + '">이 길 걸어 보기</a>').addTo(m);
      if (fromMap) {
        try { li.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } catch (e) { li.scrollIntoView(); }
        li.classList.add('hit'); setTimeout(function () { li.classList.remove('hit'); }, 1800);
      }
    }
    function draw(d) {
      var b = new maplibregl.LngLatBounds(), ways = [], hots = [], doors = [], gate = [d.gate[1], d.gate[0]];
      b.extend(gate);
      d.lines.forEach(function (l) {
        var pid = l[0], line = l[1], li = lis[pid], i; if (!line.length || !li) return;
        line.forEach(function (p) { b.extend([p[0], p[1]]); });
        ways.push({ type: 'Feature', properties: { pid: pid }, geometry: { type: 'LineString', coordinates: line.map(function (p) { return [p[0], p[1]]; }) } });
        for (i = 0; i + 1 < line.length; i++) if (Math.max(line[i][2], line[i + 1][2]) === 3)
          hots.push({ type: 'Feature', properties: { pid: pid }, geometry: { type: 'LineString', coordinates: [[line[i][0], line[i][1]], [line[i + 1][0], line[i + 1][1]]] } });
        var e = line[line.length - 1];
        doors.push({ type: 'Feature', properties: { pid: pid, name: $('.nm', li).textContent, ai: +li.dataset.ai }, geometry: { type: 'Point', coordinates: [e[0], e[1]] } });
      });
      if (!ways.length) return;
      var fc = function (f) { return { type: 'FeatureCollection', features: f }; }, west = b.getWest(), span = (b.getEast() - west) || 1;
      doors.forEach(function (f) { var x = (f.geometry.coordinates[0] - west) / span; f.properties.side = x > 0.78 ? 'e' : x < 0.22 ? 'w' : ''; });      /* 동쪽 끝의 학원은 이름을 왼쪽에, 서쪽 끝은 오른쪽에 적는다(지도 밖으로 잘리지 않게) */
      /* 무대(넓은 화면): 지도가 화면 왼쪽을 다 쓰고 목록은 오른쪽에서 내려간다. 첫 화면의 무대처럼 모형을 비스듬히 보고, 길은 선이 아니라 솟은 띠로 세운다.
         그보다 좁은 화면: 같은 모형을 바로 위에서 본다(흰 건물과 그 그림자, 그 사이의 길) */
      var st = window.matchMedia('(min-width:1100px)').matches && window.CSS && CSS.supports && CSS.supports('selector(:has(*))');
      var padS = st ? { top: 70, bottom: 150, left: 80, right: 80 } : { top: 48, bottom: 40, left: 56, right: 56 }, view = st ? { pitch: 50, bearing: -18 } : { pitch: 0, bearing: 0 };
      try {
        m = mapOf({ container: el, style: style(true), bounds: b, fitBoundsOptions: { padding: padS, pitch: view.pitch, bearing: view.bearing }, pitch: view.pitch, bearing: view.bearing, maxPitch: st ? 70 : 0 });
      } catch (e) { m = null; return; }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right');
      /* 확대 단추는 위쪽 두 구석 가운데 학원이 적은 쪽에(이름을 가리지 않게) */
      var south = b.getSouth(), tall = (b.getNorth() - south) || 1, up = function (e) { return doors.filter(function (f) { var c = f.geometry.coordinates, x = (c[0] - west) / span; return (c[1] - south) / tall > 0.6 && (e ? x > 0.6 : x < 0.4); }).length; };
      m.addControl(new maplibregl.NavigationControl({ showCompass: false }), up(true) > up(false) ? 'top-left' : 'top-right');
      var dead = false, ready = false;
      m.on('error', function () { if (!dead && m && !ready) { dead = true; fig.classList.remove('live'); try { m.remove(); } catch (e) {} m = null; } });
      m.on('load', function () {
        ready = true;
        /* 정문에서 300m(어린이보호구역 지정 기준 거리): 점선 동그라미 */
        var zone = +fig.dataset.zone || 0, ring = [], kx = 111320 * Math.cos(gate[1] * Math.PI / 180), k;
        if (zone) { for (k = 0; k <= 72; k++) ring.push([gate[0] + zone * Math.cos(k * Math.PI / 36) / kx, gate[1] + zone * Math.sin(k * Math.PI / 36) / 110540]);
          m.addSource('zone', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: ring } } });
          m.addLayer({ id: 'zone', type: 'line', source: 'zone', paint: { 'line-color': '#f4f4f0', 'line-width': 1.5, 'line-dasharray': [2, 3], 'line-opacity': 0.7 } }); }
        m.addSource('doors', { type: 'geojson', data: fc(doors) });
        var none = ['==', ['get', 'pid'], '-'];
        if (st) {
          /* 띠: 길마다 노란 띠 하나와 위험 상위 3% 토막의 붉은 띠. 고른 길은 더 넓고 높은 흰 띠가 덮는다. 너비는 화면에서 6px 쯤 되게 배율에 맞춰 다시 잰다 */
          var wOf = function () { return Math.max(3.2, 6 * 78271.5 * Math.cos(gate[1] * Math.PI / 180) / Math.pow(2, m.getZoom())); }, w0 = 0;
          var bands = function () {
            var w = wOf(), base = [], hot = [], on = [], onHot = [];
            d.lines.forEach(function (l) {
              if (!l[1].length || !lis[l[0]]) return;
              var tag = function (f) { f.properties.pid = l[0]; return f; }, g = ribbons(l[1], SIGN, gate[1], w), g2 = ribbons(l[1], PAINT, gate[1], w * 1.7);
              base = base.concat(g.base.features.map(tag)); hot = hot.concat(g.hot.features.map(tag));
              on = on.concat(g2.base.features.map(tag)); onHot = onHot.concat(g2.hot.features.map(tag));
            });
            w0 = w; return { ways: fc(base), hots: fc(hot), on: fc(on), onHot: fc(onHot) };
          };
          var g0 = bands();
          m.addSource('ways', { type: 'geojson', data: g0.ways }); m.addSource('hots', { type: 'geojson', data: g0.hots }); m.addSource('on', { type: 'geojson', data: g0.on }); m.addSource('on-hot', { type: 'geojson', data: g0.onHot });
          m.addLayer({ id: 'ways', type: 'fill-extrusion', source: 'ways', paint: { 'fill-extrusion-color': SIGN, 'fill-extrusion-height': 2.4 } });
          m.addLayer({ id: 'hots', type: 'fill-extrusion', source: 'hots', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 5 } });
          m.addLayer({ id: 'way-on', type: 'fill-extrusion', source: 'on', filter: none, paint: { 'fill-extrusion-color': PAINT, 'fill-extrusion-height': 3.4 } });
          m.addLayer({ id: 'hot-on', type: 'fill-extrusion', source: 'on-hot', filter: none, paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 7.5 } });
          m.on('zoomend', function () {
            var w = wOf(); if (Math.abs(w - w0) / w0 < 0.25) return;
            var g = bands(); m.getSource('ways').setData(g.ways); m.getSource('hots').setData(g.hots); m.getSource('on').setData(g.on); m.getSource('on-hot').setData(g.onHot);
          });
        } else {
          m.addSource('ways', { type: 'geojson', data: fc(ways) }); m.addSource('hots', { type: 'geojson', data: fc(hots) });
          var round = { 'line-cap': 'round', 'line-join': 'round' };
          m.addLayer({ id: 'ways-case', type: 'line', source: 'ways', paint: { 'line-color': '#000000', 'line-width': 6 }, layout: round });
          m.addLayer({ id: 'ways', type: 'line', source: 'ways', paint: { 'line-color': SIGN, 'line-width': 3 }, layout: round });   /* 흰 건물 사이에서 묻히지 않게 길은 표지 노랑 */
          m.addLayer({ id: 'hots', type: 'line', source: 'hots', paint: { 'line-color': HOT, 'line-width': 4 } });
          m.addLayer({ id: 'way-on-case', type: 'line', source: 'ways', filter: none, paint: { 'line-color': '#000000', 'line-width': 11 }, layout: round });
          m.addLayer({ id: 'way-on', type: 'line', source: 'ways', filter: none, paint: { 'line-color': '#ffffff', 'line-width': 7 }, layout: round });
          m.addLayer({ id: 'hot-on', type: 'line', source: 'hots', filter: none, paint: { 'line-color': HOT, 'line-width': 7 } });
        }
        m.addLayer({ id: 'doors', type: 'circle', source: 'doors', paint: { 'circle-radius': ['+', 4.5, ['*', 1.1, ['get', 'ai']]], 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 2.5 } });   /* 점이 클수록 이번 주에 추천한 AI가 많다 */
        m.addLayer({ id: 'names', type: 'symbol', source: 'doors', layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-variable-anchor-offset': ['match', ['get', 'side'],
            'e', ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'right', [-0.9, 0], 'top-right', [-0.6, 0.6], 'bottom-right', [-0.6, -0.6]]],
            'w', ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'left', [0.9, 0], 'top-left', [0.6, 0.6], 'bottom-left', [0.6, -0.6]]],
            ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'left', [0.9, 0], 'right', [-0.9, 0], 'top-left', [0.6, 0.6], 'top-right', [-0.6, 0.6]]]], 'text-max-width': 9, 'text-optional': true, 'symbol-sort-key': ['-', 0, ['get', 'ai']] },
          paint: { 'text-color': '#ffffff', 'text-halo-color': '#000000', 'text-halo-width': 2 } });
        /* 정문 표지판이 설 자리를 먼저 맡아 둔다: 보이지 않는 글자를 같은 자리에 놓으면 학원 이름들이 그 자리를 비켜 간다(위에 있는 층이 먼저 놓인다) */
        m.addSource('hold', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: gate } } });
        m.addLayer({ id: 'hold', type: 'symbol', source: 'hold', layout: { 'text-field': fig.dataset.gate + '\n■', 'text-font': ['Noto Sans Bold'], 'text-size': 14, 'text-line-height': 1.7, 'text-anchor': 'bottom', 'text-offset': [0, 0.6], 'text-padding': 5, 'text-allow-overlap': true }, paint: { 'text-opacity': 0 } });
        /* 길이 가장 많이 겹치는 위험 칸(먼저 고칠 자리): 흰 테 네모 */
        var sq = (d.spots || []).map(function (t) { var dx = 25 / kx, dy = 25 / 110540; return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[t[1] - dx, t[0] - dy], [t[1] + dx, t[0] - dy], [t[1] + dx, t[0] + dy], [t[1] - dx, t[0] + dy], [t[1] - dx, t[0] - dy]] } }; });
        if (sq.length) { m.addSource('spots', { type: 'geojson', data: fc(sq) }); m.addLayer({ id: 'spots', type: 'line', source: 'spots', paint: { 'line-color': '#ffffff', 'line-width': 2.5 } }, 'doors'); }
        sign(m, gate, '', 'spot', { anchor: 'center', offset: [0, 0] }); sign(m, gate, HG.esc(fig.dataset.gate), 'gate');
        m.on('click', 'doors', function (e) { if (e.features && e.features[0]) pick(e.features[0].properties.pid, true); });
        m.on('click', 'names', function (e) { if (e.features && e.features[0]) pick(e.features[0].properties.pid, true); });
        ['doors', 'names'].forEach(function (id) { m.on('mouseenter', id, function () { m.getCanvas().style.cursor = 'pointer'; }); m.on('mouseleave', id, function () { m.getCanvas().style.cursor = ''; }); });
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');
        filter();
        fig.classList.add('live');
        var cap = $('figcaption', fig);
        if (cap && !$('.osm', cap)) { var sp = document.createElement('span'); sp.className = 'osm'; sp.textContent = '점이 클수록 이번 주에 추천한 AI가 많습니다 · 지도 © OpenStreetMap contributors · OpenFreeMap'; cap.appendChild(sp); }
        m.resize(); m.fitBounds(b, { padding: padS, pitch: view.pitch, bearing: view.bearing, maxZoom: 17, animate: false });
      });
    }
    document.addEventListener('hg:rows', filter);
    /* 목록의 줄에 손을 올리거나 초점을 주면 지도의 그 길이 굵어진다 */
    var rowsEl = $('#rows');
    if (rowsEl) {
      rowsEl.addEventListener('mouseover', function (e) { var li = e.target.closest('li[data-pid]'); if (li && m && li.dataset.pid !== picked) pick(li.dataset.pid); });
      rowsEl.addEventListener('focusin', function (e) { var li = e.target.closest('li[data-pid]'); if (li && m && li.dataset.pid !== picked) pick(li.dataset.pid); });
    }
    /* 넓은 화면: 화면이 다 뜬 뒤 한가할 때 받는다. 휴대폰: 처음 화면을 만지거나 내릴 때 받는다(읽기만 하는 동안에는 약도가 그 자리에 있고, 느린 휴대폰의 첫 화면을 지도가 붙잡지 않는다).
       약도와 지도는 같은 크기의 칸을 쓰므로 바뀔 때 아래 글이 밀리지 않는다 */
    var began = false, evs = ['pointerdown', 'touchstart', 'keydown', 'scroll', 'mousemove'];
    function begin() {
      if (began) return; began = true;
      evs.forEach(function (ev) { window.removeEventListener(ev, begin); });
      Promise.all([loadLib(), getJSON(B + '/data/s/' + fig.dataset.s + '.json')]).then(function (res) { draw(res[1]); }).catch(function () {});
    }
    var go = function () {
      if (window.matchMedia('(min-width:760px)').matches) soon(begin);
      else evs.forEach(function (ev) { window.addEventListener(ev, begin, { passive: true }); });
    };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();

  /* --- 라. 학원 화면의 무대(넓은 화면) --- */
  /* 첫 화면의 무대와 같은 것을 학원 화면에도 세운다. 왼쪽에 그 동네 모형과 두 길(최단경로 흰 띠, 안전경로 노란 띠, 사고 위험 상위 3% 구간은 붉은 띠,
     위험 격자는 낮은 포장)이 붙어 있고, 오른쪽 길바닥 그림의 아이가 걷는 만큼 카메라가 따라 걷는다. 다른 학교의 길을 펼치면 무대도 그 길로 바뀐다.
     읽는 것은 data/p/{학원}.json. 1100px 보다 좁은 화면에는 없다(길바닥 그림과 ‘집에서 먼저 걸어 보기’가 그 일을 한다) */
  (function () {
    var box = $('#pst'), el = box && $('#pstmap', box); if (!box || !el) return;
    if (!window.matchMedia('(min-width:1100px)').matches || !(window.CSS && CSS.supports && CSS.supports('selector(:has(*))'))) return;
    var m = null, P = null, R = null, cur = '', look = null, cam = 0, marks = [], ww = 1, live = false, PITCH = 52, LOW = 2.4, HIGH = 6.6;      /* live: 지도의 층이 다 놓였다 */
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var told = !document.documentElement.classList.contains('asking');      /* ‘어느 길이 좋을지 물어보기’로 온 사람: 답을 고르기 전에는 위험 격자와 붉은 띠를 감춘다 */
    var pad = { top: 90, bottom: 150, left: 90, right: 90 }, fc = function (f) { return { type: 'FeatureCollection', features: f || [] }; };
    function fail() { live = false; try { if (m) m.remove(); } catch (e) {} m = null; el.innerHTML = '<p class="state">' + HG.NOTE.mapFail + '</p>'; }
    function route(sid) { return P.routes.filter(function (x) { return x.school === sid; })[0] || null; }
    function says() { var n = {}; (P.qs || []).forEach(function (q) { (q.w4 || []).forEach(function (w) { if (w[3]) n[w[0]] = 1; }); }); return '이번 주 AI ' + Object.keys(n).length + '곳이 추천'; }
    function brg(r) {      /* 가로로 긴 틀: 길이 왼쪽 아래(정문)에서 오른쪽 위(학원)로 눕게 */
      var a = r.short[0], z = r.short[r.short.length - 1];
      return Math.atan2((z[0] - a[0]) * Math.cos(P.lat * Math.PI / 180), z[1] - a[1]) * 180 / Math.PI + (el.clientWidth >= el.clientHeight ? -55 : 12);
    }
    function bounds(r) { var b = new maplibregl.LngLatBounds(); r.short.concat(r.safe || []).forEach(function (p) { b.extend([p[0], p[1]]); }); return b; }
    function over(ms) { if (m && R) m.fitBounds(bounds(R), { padding: pad, pitch: PITCH, bearing: brg(R), duration: ms || 0, animate: !!ms, maxZoom: 18 }); }
    function bands() {      /* 띠 너비는 화면에서 6px 쯤 되게 배율에 맞춘다 */
      ww = Math.max(3.4, 6.5 * 78271.5 * Math.cos(P.lat * Math.PI / 180) / Math.pow(2, m.getZoom()));
      var s = ribbons(R.short, PAINT, P.lat, ww), d = R.safe && R.safe.length > 1 ? ribbons(R.safe, SIGN, P.lat, ww) : null;
      m.getSource('short').setData(s.base); m.getSource('hot').setData(s.hot);
      m.getSource('safe').setData(d ? d.base : fc()); m.getSource('hot2').setData(d ? d.hot : fc());
    }
    function mark(p, html, cls) {
      var e = document.createElement('div'); e.className = 'mk ' + cls; e.innerHTML = html;
      return new maplibregl.Marker({ element: e, anchor: 'bottom', offset: [0, -10] }).setLngLat([p[0], p[1]]).addTo(m);
    }
    function show(sid, ms) {      /* 그 학교에서 오는 길로 */
      var r = route(sid); if (!r || !m || !live) return;
      cur = sid; R = r; look = null; cancelAnimationFrame(cam);
      over(ms || 0); bands();
      m.getSource('me').setData({ type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] });
      marks.forEach(function (x) { x.remove(); });
      marks = [mark(r.short[0], HG.esc(r.name.replace(/등학교$/, '')) + ' 정문', 'gate'),
               mark(r.short[r.short.length - 1], HG.esc(box.dataset.name || P.name) + '<b>' + HG.esc(box.dataset.ai || says()) + '</b>', 'dest')];
      var two = $('.lgd .two', box); if (two) two.hidden = !(r.safe && r.safe.length > 1);
    }
    function reveal() { if (live) ['cells', 'hot', 'hot2'].forEach(function (id) { if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', 'visible'); }); box.classList.add('told'); }
    function follow(pts, f, here, back) {      /* 아이가 걷는 만큼 그 뒤 위에서 따라 걷는다. 출발 자리로 돌아오면 다시 길 전체. back: 학원에서 학교로 */
      if (calm) return;
      if ((back ? 1 - f : f) <= 0.006) { if (look !== null) { look = null; cancelAnimationFrame(cam); over(900); } return; }
      var a = along(pts, Math.max(0, Math.min(1, f + (back ? 0.05 : -0.05))), P.lat), c = along(pts, Math.max(0, Math.min(1, f + (back ? -0.08 : 0.08))), P.lat);
      var b = Math.atan2((c[0] - a[0]) * Math.cos(P.lat * Math.PI / 180), c[1] - a[1]) * 180 / Math.PI;
      if (look === null) look = b; else look += (((b - look + 540) % 360) - 180) * 0.3;
      cancelAnimationFrame(cam);
      cam = requestAnimationFrame(function () {
        if (m) m.easeTo({ center: [here[0], here[1]], bearing: look, zoom: 17.9, pitch: 58, duration: 260, easing: function (x) { return x; }, padding: { top: 140, bottom: 0, left: 0, right: 0 } });
      });
    }
    function draw() {
      var open = $('details.walk[open]'), r = (open && route(open.id.slice(2))) || route(box.dataset.s) || P.routes[0]; if (!r) return;
      R = r;
      try {
        m = mapOf({ container: el, style: style(true), bounds: bounds(r), fitBoundsOptions: { padding: pad, pitch: PITCH, bearing: brg(r), maxZoom: 18 }, pitch: PITCH, bearing: brg(r) });
      } catch (e) { return fail(); }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right'); m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
      var dead = false, ready = false;                /* 처음 뜨기 전에 난 오류만 ‘못 받음’이다 */
      m.on('error', function () { if (!dead && m && !ready) { dead = true; fail(); } });
      m.on('load', function () {
        ready = true;
        var vis = { visibility: told ? 'visible' : 'none' }, was = told;
        m.addSource('cells', { type: 'geojson', data: cellsOf(P, { 3: 2, 2: 1.2 }, 2) });
        m.addLayer({ id: 'cells', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.94 }, layout: vis }, 'bld-shade');
        ['safe', 'short'].forEach(function (id) { m.addSource(id, { type: 'geojson', data: fc() }); m.addLayer({ id: id, type: 'fill-extrusion', source: id, paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': id === 'safe' ? LOW - 0.5 : LOW } }); });
        ['hot2', 'hot'].forEach(function (id) { m.addSource(id, { type: 'geojson', data: fc() }); m.addLayer({ id: id, type: 'fill-extrusion', source: id, paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': HIGH }, layout: vis }); });
        m.addSource('me', { type: 'geojson', data: { type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] } });
        m.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 8, 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 3 } });
        m.on('zoomend', function () { if (!R) return; var w2 = Math.max(3.4, 6.5 * 78271.5 * Math.cos(P.lat * Math.PI / 180) / Math.pow(2, m.getZoom())); if (Math.abs(w2 - ww) / ww >= 0.25) bands(); });
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');
        live = true; show(r.school, 0);
        var lg = $('.lgd', box); if (lg) lg.hidden = false;
        box.classList.add('on'); if (told) { if (!was) reveal(); box.classList.add('told'); }
      });
    }
    /* 길바닥 그림이 알린다: 아이가 선 자리(hg:walk) · 답이 나온 때(hg:told). 어느 학교의 그림인지는 그 그림이 든 접이 칸의 이름으로 안다 */
    document.addEventListener('hg:walk', function (e) {
      if (!live || !m || !P || !R) return;
      var w = e.target && e.target.closest ? e.target.closest('details.walk') : null, sid = w ? w.id.slice(2) : cur, d = e.detail || {};
      if (sid && sid !== cur) show(sid, 0);
      var pts = d.r === 'safe' && R.safe && R.safe.length > 1 ? R.safe : R.short, here = along(pts, d.f || 0, P.lat);
      m.getSource('me').setData({ type: 'Point', coordinates: here });
      follow(pts, d.f || 0, here, d.back);
    });
    document.addEventListener('hg:told', function () { if (!told) { told = true; reveal(); } });
    /* 질문 화면: 학원 목록이다. 읽고 있는 줄(손을 올린 줄)의 학원으로 옮겨 가, 가장 가까운 학교에서 오는 길을 보인다 */
    if (box.dataset.list) reader(HG.$$('.rows li[data-p]'), function (li) {
      var pid = li.dataset.p;
      getJSON(B + '/data/p/' + pid + '.json').then(function (d) {
        if (!live || !m || !d.routes || !d.routes.length || !li.classList.contains('now')) return;
        P = d; box.dataset.name = $('.nm', li).textContent; box.dataset.ai = li.dataset.ai;
        m.getSource('cells').setData(cellsOf(P, { 3: 2, 2: 1.2 }, 2)); show(P.routes[0].school, calm ? 0 : 1700);
      }).catch(function () {});
    });
    document.addEventListener('toggle', function (e) {      /* 다른 학교의 길을 펼치면 무대도 그 길로 (toggle 은 위로 올라오지 않아 잡아서 듣는다) */
      var w = e.target; if (live && w && w.matches && w.matches('details.walk') && w.open && w.id.slice(2) !== cur) show(w.id.slice(2), 0);
    }, true);
    var go = function () { soon(function () {
      Promise.all([loadLib(), getJSON(B + '/data/p/' + box.dataset.p + '.json')]).then(function (res) { P = res[1]; if (P && P.routes && P.routes.length) draw(); }).catch(fail);
    }); };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();

  /* --- 마. 목록 화면의 무대(넓은 화면) --- */
  /* 지역 · 종목 · 질문 · 먼저 고칠 자리 화면은 목록이다. 넓은 화면에서는 그 왼쪽에 지도를 세우고, 읽고 있는 줄이 가리키는 곳으로 간다.
     멀리서: 그 지역의 정문마다 AI 추천 학원까지 가는 길 전부를 노란 선으로(사고 위험 상위 3% 구간은 빨강). 가까이서: 첫 화면과 같은 모형 위에 솟은 띠로.
     data-kind  region: 지역 하나(학교 이름에 손을 올리면 그 학교로)   list: 줄마다 지역(data-r)   spots: 길이 겹치는 자리 30곳(data-n)
     읽는 자료: data/r/{지역}.json(정문과 길) · data/spots.json(자리와 그 칸을 지나는 길). 한 번 읽은 것은 다시 받지 않는다 */
  (function () {
    var box = $('#dst'), el = box && $('#dstmap', box); if (!box || !el) return;
    if (!window.matchMedia('(min-width:1100px)').matches || !(window.CSS && CSS.supports && CSS.supports('selector(:has(*))'))) return;
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, kind = box.dataset.kind;
    var m = null, live = false, got = {}, D = null, reg = '', near = null, w0 = 1, marks = [], pop = null, later = 0, cutT = 0, fc = function (f) { return { type: 'FeatureCollection', features: f || [] }; };
    function want(u) { return got[u] || (got[u] = getJSON(B + '/data/' + u + '.json').catch(function (e) { delete got[u]; throw e; })); }
    function fail() { live = false; try { if (m) m.remove(); } catch (e) {} m = null; el.innerHTML = '<p class="state">' + HG.NOTE.mapFail + '</p>'; }
    function set(id, f) { m.getSource(id).setData(fc(f)); }
    function sweep() { marks.forEach(function (x) { x.remove(); }); marks = []; if (pop) { pop.remove(); pop = null; } }
    function mark(p, html, cls) {
      var e = document.createElement('div'); e.className = 'mk ' + cls; e.innerHTML = html;
      marks.push(new maplibregl.Marker({ element: e, anchor: 'bottom', offset: [0, -10] }).setLngLat([p[0], p[1]]).addTo(m));
    }
    /* 가까이서 보는 길: 띠. 너비는 화면에서 6px 쯤 되게 배율에 맞춘다 */
    function wide() { return Math.max(3.2, 6 * 78271.5 * Math.cos(near.lat * Math.PI / 180) / Math.pow(2, m.getZoom())); }
    function bands() {
      var base = [], hot = []; w0 = wide();
      near.lines.forEach(function (l) { var g = ribbons(l, SIGN, near.lat, w0); base = base.concat(g.base.features); hot = hot.concat(g.hot.features); });
      set('near', base); set('near-hot', hot);
      set('doors', near.lines.map(function (l) { var e = l[l.length - 1]; return { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [e[0], e[1]] } }; }));
    }
    function dim(on) { m.setPaintProperty('far', 'line-opacity', on ? 0.25 : 1); m.setPaintProperty('far-hot', 'line-opacity', on ? 0.25 : 1); ['gates', 'gate-names'].forEach(function (id) { m.setLayoutProperty(id, 'visibility', on ? 'none' : 'visible'); }); }
    function to(b, o) {      /* 가까우면 날아가고, 먼 도시로는 장면을 바꾼다(그 사이의 지도 타일을 다 받지 않게) */
      var c = m.cameraForBounds(b, { padding: o.pad, bearing: o.bearing, maxZoom: o.max || 17.2 }); if (!c) return;
      var z = Math.max(c.zoom, o.min || 0), at = c.zoom < (o.min || 0) ? o.at : c.center, far = m.getCenter().distanceTo(maplibregl.LngLat.convert(at)) > 9000;
      var cam = { center: at, zoom: z, pitch: o.pitch, bearing: o.bearing, padding: { top: 0, bottom: 0, left: 0, right: 0 } };
      clearTimeout(cutT);
      if (calm) { m.jumpTo(cam); return; }
      if (!far) { el.classList.remove('cut'); m.flyTo(Object.assign({ duration: 1700, essential: true }, cam)); return; }
      el.classList.add('cut');
      cutT = setTimeout(function () { m.jumpTo(Object.assign({}, cam, { zoom: z - 0.7, bearing: o.bearing - 24 })); el.classList.remove('cut'); m.easeTo(Object.assign({ duration: 1900 }, cam)); }, 220);
    }
    function legend(ways) { var lg = $('.lgd', box); if (lg) lg.hidden = !ways; }      /* 길을 그리지 않은 전국 그림에서는 길의 범례를 감춘다 */
    /* 목록 화면의 첫 장면: 전국. 줄마다 적힌 그 지역의 한가운데(data-at)에 점을 찍는다. 점을 누르면 그 줄로, 줄을 읽기 시작하면 그 지역으로 */
    function nation(first) {
      if (!live) return;
      D = null; reg = ''; near = null; sweep(); ['near', 'near-hot', 'doors', 'cell', 'far', 'far-hot'].forEach(function (id) { set(id, []); }); dim(false);
      var b = new maplibregl.LngLatBounds(), seen = {}, f = [];
      HG.$$('tr[data-at]').forEach(function (tr) {
        var p = tr.dataset.at.split(',').map(Number), n = tr.dataset.l || $('th a', tr).textContent; if (p.length < 2 || seen[tr.dataset.r]) return;
        seen[tr.dataset.r] = 1; b.extend(p); f.push({ type: 'Feature', properties: { reg: tr.dataset.r, name: n, n: Math.max(1, Math.round(+tr.dataset.n / 8)) }, geometry: { type: 'Point', coordinates: p } });
      });
      set('gates', f); legend(false);
      var o = { pad: { top: 50, bottom: 130, left: 60, right: 60 }, pitch: 24, bearing: 0, max: 8 };
      if (first) { var c = m.cameraForBounds(b, { padding: o.pad, bearing: 0, maxZoom: 8 }); if (c) m.jumpTo({ center: c.center, zoom: c.zoom, pitch: o.pitch, bearing: 0 }); }
      else to(b, o);
    }
    function overview(slug, first) {      /* 지역 하나를 멀리서 */
      want('r/' + slug).then(function (d) {
        if (!live) return;
        D = d; reg = slug; near = null; sweep(); legend(true); set('near', []); set('near-hot', []); set('doors', []); set('cell', []); dim(false);
        var b = new maplibregl.LngLatBounds(), ways = [], hots = [];
        d.walks.forEach(function (w) { ways.push(ln(w[1])); hots = hots.concat(hot(w[1])); w[1].forEach(function (p) { b.extend([p[0], p[1]]); }); });
        d.schools.forEach(function (s) { b.extend([s[2], s[3]]); });
        set('far', ways); set('far-hot', hots);
        set('gates', d.schools.map(function (s) { return { type: 'Feature', properties: { sid: s[0], name: s[1], n: s[4] }, geometry: { type: 'Point', coordinates: [s[2], s[3]] } }; }));
        var o = { pad: { top: 70, bottom: 150, left: 70, right: 70 }, pitch: 38, bearing: -14, max: 15.4 };
        if (first) { var c = m.cameraForBounds(b, { padding: o.pad, bearing: o.bearing, maxZoom: o.max }); if (c) m.jumpTo({ center: c.center, zoom: c.zoom, pitch: o.pitch, bearing: o.bearing }); }
        else to(b, o);
      }).catch(function () {});
    }
    function hot(pts) { return hotOf(pts).features; }
    function school(sid) {      /* 그 학교 정문에서 가는 길을 가까이서 */
      if (!live || !D) return;
      var s = D.schools.filter(function (x) { return x[0] === sid; })[0], ls = D.walks.filter(function (w) { return w[0] === sid; }).map(function (w) { return w[1]; }); if (!s) return;
      near = { lat: s[3], lines: ls }; sweep(); bands(); dim(true); mark([s[2], s[3]], HG.esc(s[1]) + ' 정문', 'gate');
      var b = new maplibregl.LngLatBounds(); b.extend([s[2], s[3]]); ls.forEach(function (l) { l.forEach(function (p) { b.extend([p[0], p[1]]); }); });
      to(b, { pad: { top: 110, bottom: 160, left: 90, right: 90 }, pitch: 52, bearing: -18, min: 14.4, at: [s[2], s[3]] });
    }
    function spot(i, first) {      /* 길이 가장 많이 겹치는 자리 하나: 붉은 칸과 그 칸을 지나는 길 전부 */
      want('spots').then(function (d) {
        var t = d.spots[i]; if (!live || !t) return;
        near = { lat: t.at[1], lines: t.lines }; sweep(); dim(true); bands();
        var dx = 25 / (111320 * Math.cos(t.at[1] * Math.PI / 180)), dy = 25 / 110540, x = t.at[0], y = t.at[1];
        set('cell', [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[[x - dx, y - dy], [x + dx, y - dy], [x + dx, y + dy], [x - dx, y + dy], [x - dx, y - dy]]] } }]);
        t.gates.forEach(function (g) { mark(g, HG.esc(g[2]) + ' 정문', 'gate'); });
        mark(t.at, '이 칸을 지나는 길<b>' + t.n + '개</b>', 'dest');
        var b = new maplibregl.LngLatBounds(); b.extend(t.at); t.gates.forEach(function (g) { b.extend([g[0], g[1]]); });
        t.lines.forEach(function (l) { l.forEach(function (p) { if (Math.abs(p[0] - x) < 5.2 * dx * 2 && Math.abs(p[1] - y) < 5.2 * dy * 2) b.extend([p[0], p[1]]); }); });
        var o = { pad: { top: 120, bottom: 170, left: 110, right: 110 }, pitch: 56, bearing: [-24, 32, 14, -40][i % 4], min: 15.75, max: 16.8, at: t.at };
        if (first) { var c = m.cameraForBounds(b, { padding: o.pad, bearing: o.bearing, maxZoom: o.max }); if (c) m.jumpTo({ center: c.zoom < o.min ? t.at : c.center, zoom: Math.max(o.min, c.zoom), pitch: o.pitch, bearing: o.bearing }); }
        else to(b, o);
      }).catch(function () {});
    }
    function draw() {
      try { m = mapOf({ container: el, style: style(true), center: [126.98, 37.4], zoom: 11, pitch: 38, bearing: -14 }); } catch (e) { return fail(); }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right'); m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
      var dead = false; m.on('error', function () { if (!dead && m && !live) { dead = true; fail(); } });
      m.on('load', function () {
        ['far', 'far-hot', 'near', 'near-hot', 'doors', 'gates', 'cell'].forEach(function (id) { m.addSource(id, { type: 'geojson', data: fc() }); });
        var round = { 'line-cap': 'round', 'line-join': 'round' };
        m.addLayer({ id: 'cell', type: 'fill-extrusion', source: 'cell', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 2.2, 'fill-extrusion-opacity': 0.96 } }, 'bld-shade');
        m.addLayer({ id: 'far', type: 'line', source: 'far', layout: round, paint: { 'line-color': SIGN, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.8, 13, 1.6, 15, 3] } });
        m.addLayer({ id: 'far-hot', type: 'line', source: 'far-hot', layout: round, paint: { 'line-color': HOT, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 1.3, 13, 2.4, 15, 4.5] } });
        m.addLayer({ id: 'near', type: 'fill-extrusion', source: 'near', paint: { 'fill-extrusion-color': SIGN, 'fill-extrusion-height': 2.4 } });
        m.addLayer({ id: 'near-hot', type: 'fill-extrusion', source: 'near-hot', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 5.2 } });
        m.addLayer({ id: 'doors', type: 'circle', source: 'doors', paint: { 'circle-radius': 4.5, 'circle-color': SIGN, 'circle-stroke-color': '#000000', 'circle-stroke-width': 2 } });
        m.addLayer({ id: 'gates', type: 'circle', source: 'gates', paint: { 'circle-radius': ['+', 3, ['sqrt', ['get', 'n']]], 'circle-color': PAINT, 'circle-stroke-color': '#000000', 'circle-stroke-width': 2 } });
        m.addLayer({ id: 'gate-names', type: 'symbol', source: 'gates', layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 0.9, 'text-optional': true, 'symbol-sort-key': ['-', 0, ['get', 'n']] }, paint: { 'text-color': '#ffffff', 'text-halo-color': '#000000', 'text-halo-width': 2 } });
        m.on('zoomend', function () { if (near && Math.abs(wide() - w0) / w0 >= 0.25) bands(); });
        var tell = function (e) {
          var f = e.features && e.features[0]; if (!f) return; if (pop) pop.remove();
          var row = f.properties.reg && $('tr[data-r="' + f.properties.reg + '"]');
          if (row) { row.scrollIntoView({ block: 'center', behavior: calm ? 'auto' : 'smooth' }); return; }      /* 전국 그림의 점: 그 지역의 줄로 */
          pop = new maplibregl.Popup({ closeButton: false, offset: 12, className: 'sp' }).setLngLat(f.geometry.coordinates).setHTML('<b>' + HG.esc(f.properties.name) + '</b><span>걸어갈 거리의 AI 추천 학원 ' + (+f.properties.n) + '곳</span><a href="' + B + '/s/' + HG.esc(f.properties.sid) + '/">이 학교에서 가는 길</a>').addTo(m);
        };
        ['gates', 'gate-names'].forEach(function (id) { m.on('click', id, tell); m.on('mouseenter', id, function () { m.getCanvas().style.cursor = 'pointer'; }); m.on('mouseleave', id, function () { m.getCanvas().style.cursor = ''; }); });
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');
        live = true; legend(true); box.classList.add('on');
        var now = $('tr.now[data-r]'), li = $('li.now[data-n]');
        if (kind === 'spots') spot(li ? +li.dataset.n : 0, true); else if (kind === 'list' && !now) nation(true); else overview(now ? now.dataset.r : box.dataset.r, true);
      });
    }
    if (kind === 'list') reader(HG.$$('tr[data-r]'), function (tr) { if (live && tr.dataset.r !== reg) overview(tr.dataset.r); }, function () { nation(); });
    if (kind === 'spots') reader(HG.$$('li[data-n]'), function (li) { if (live) spot(+li.dataset.n); });
    if (kind === 'region') {
      var rs = $('#rs'), on = function (e) { var a = e.target.closest && e.target.closest('a[data-s]'); if (!a) return; clearTimeout(later); later = setTimeout(function () { school(a.dataset.s); }, 260); };
      var off = function () { clearTimeout(later); later = setTimeout(function () { if (live && near) overview(reg); }, 700); };
      if (rs) { rs.addEventListener('mouseover', on); rs.addEventListener('focusin', on); rs.addEventListener('mouseleave', off); rs.addEventListener('focusout', off); }
    }
    var go = function () { soon(function () { loadLib().then(draw).catch(fail); }); };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();
})();

/* ===== 6. 같이 걷기 (/go/?p=학원&s=학교) ===== */
/* 길 하나를 실제로 걸을 때 쓰는 화면. 내 위치를 그 길 위의 가장 가까운 점에 올려, 사고 위험 상위 3% 구간
   30m 앞에서 한 번, 들어설 때 두 번, 신호 없는 횡단보도 20m 앞에서 한 번 진동과 소리로 알리고, 무슨 알림인지 말로도 읽어 준다(주머니에 넣고 걸어도, 아이도 같이 듣게).
   위치는 이 기기 안에서만 쓰고 어디에도 보내지 않는다.
   ‘미리 보기’는 같은 계산에 가상의 위치를 넣어, 걷지 않고도 알림이 어디서 울리는지 보여 준다.
   걸은 길은 기기에 기억한다 — 다음에 첫 화면을 열면 ‘이 길 다시 걷기’가 맨 위에 나오고(hg.last), 끝까지 걸으면 그 길의 ‘아이와 같이 걸어 봤다’에 표시한다(hg.todo).
   길의 좌표도 함께 기억한다(hg.route): 다음 주에 AI가 그 학원을 부르지 않아 자료가 빠졌거나 길 위에서 연결이 끊겨도, 기억해 둔 길로 계속 안내한다.
   화면에 알리는 상태 — 길 불러오는 중 · 실패(다시 시도) · 걸어갈 길 없음 · 위치 권한 거부 · 위치 부정확(오차 50m 넘음) · 길에서 40m 넘게 벗어남 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, root = $('#go'); if (!root) return;
  var B = HG.B, qs = new URLSearchParams(location.search), pid = qs.get('p') || root.dataset.p, sid = qs.get('s') || root.dataset.s;
  var board = $('#goBoard'), now = $('#goNow'), sub = $('#goSub'), road = $('#goRoad'), state = $('#goState');
  var bStart = $('#goStart'), bDemo = $('#goDemo'), bFlip = $('#goFlip'), pick = $('#goPick'), bSay = $('#goSay');
  var demoText = bDemo.textContent;                 /* 버튼의 처음 글자 */
  var pst = $('#pst'); if (pst) { pst.dataset.p = pid; pst.dataset.s = sid || ''; }      /* 넓은 화면의 무대(5 라)도 이 길로 */
  function tell(f) { root.dispatchEvent(new CustomEvent('hg:walk', { bubbles: true, detail: { r: which, f: back ? 1 - f : f, back: back } })); }      /* 걸어온 만큼(0~1)을 무대에 알린다 */
  function put(sel, text) { var e = $(sel); if (e) e.textContent = text; return e; }
  var NEAR = 30, AHEAD = 20, OFF = 40, FUZZY = 50, ZONE = 300;   /* m: 위험 구간을 미리 알리는 거리 · 신호 없는 횡단보도를 미리 알리는 거리 · 길에서 벗어났다고 보는 거리 · 믿지 않는 위치 오차 · 정문에서의 직선거리 표시 */
  var P, R, which = 'short', back = false;           /* 학원 자료 · 고른 학교의 길 · 최단경로/안전경로 · 하원길(학원 → 학교) */
  var kx, ky = 110540, pts, cum, lv, xs, total, hotAll, me, watch = null, timer = null, last = '', prev = 0, audio = null, lock = null;   /* xs: 신호 없는 횡단보도 [걸어온 거리 m, 건너는 길이 m] */
  var voice = !!(window.speechSynthesis && window.SpeechSynthesisUtterance), kept = false;
  var FAST = 8, spokeAt = 0;                         /* 미리 보기의 빠르기(실제 걸음의 8배) · 마지막으로 말을 시작한 때 */

  function say(t, err) { state.textContent = t; state.className = 'state' + (err ? ' err' : ''); }
  function show(kind, head, tail) { board.className = 'board ' + kind; now.textContent = head; sub.textContent = tail || ''; }
  function m5(d) { return Math.max(5, Math.round(d / 5) * 5); }

  /* 길을 미터 좌표로 바꾸고 한 줄로 편 띠를 그린다. 구간의 단계는 양 끝 점 가운데 큰 쪽 (site/sketch.py 의 _runs 와 같은 규칙) */
  function build() {
    var line = R[which].map(function (q) { return [q[0] * kx, q[1] * ky, q[2]]; }), px = P.lon * kx, py = P.lat * ky;
    var d0 = Math.hypot(line[0][0] - px, line[0][1] - py), d1 = Math.hypot(line[line.length - 1][0] - px, line[line.length - 1][1] - py);
    if (d0 < d1) line.reverse();                     /* 정문은 학원에서 먼 쪽 끝 */
    var gate = line[0];
    if (back) line.reverse();
    pts = line; cum = [0]; lv = [];
    for (var i = 1; i < pts.length; i++) {
      cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
      lv.push(Math.max(pts[i][2], pts[i - 1][2]));
    }
    /* 그려 둔 선은 모퉁이를 줄여 실제 걷는 거리보다 조금 짧다. 길 요약의 길이(R.m)에 맞춰 늘려서, 다른 화면과 같은 미터로 센다 */
    var sum = R.m && R.m[which === 'short' ? 0 : 1], raw = cum[cum.length - 1];
    if (sum && sum.len && raw) for (i = 0; i < cum.length; i++) cum[i] *= sum.len / raw;
    total = cum[cum.length - 1];
    /* 신호 없는 횡단보도: 자료(R.x)의 거리는 그려 둔 선 위에서 정문부터 잰 m 이다. 같은 비율로 늘리고, 하원길이면 학원에서부터의 거리로 뒤집는다. 예전에 기억해 둔 길(hg.route)에는 이 값이 없다 */
    var X = R.x && R.x[which === 'short' ? 0 : 1], f = raw ? total / raw : 1;
    xs = (X || []).filter(function (q) { return !q[2]; }).map(function (q) { var a = q[0] * f, n = Math.min(q[1], 30) * f; return back ? [total - a - n, n] : [a, n]; });   /* 긴 길 전체가 횡단 구간으로 적힌 자료는 시작하는 자리의 30m 까지만 (site/roadpaint.py 의 CROSS_MAX 와 같다) */
    var html = '', run = 0, hot = 0, runs = 0, far = null;
    for (i = 0; i < lv.length; i++) {
      var d = cum[i + 1] - cum[i]; run += d;
      if (lv[i] === 3) { hot += d; if (i === 0 || lv[i - 1] !== 3) runs++; }
      if (i === lv.length - 1 || lv[i + 1] !== lv[i]) { html += '<i class="l' + lv[i] + '" style="flex-grow:' + Math.max(1, Math.round(run)) + '"></i>'; run = 0; }
      var da = Math.hypot(pts[i][0] - gate[0], pts[i][1] - gate[1]), db = Math.hypot(pts[i + 1][0] - gate[0], pts[i + 1][1] - gate[1]);
      if ((da < ZONE) !== (db < ZONE) && far === null) far = cum[i] + d * Math.max(0, Math.min(1, (ZONE - da) / (db - da)));
    }
    if (far !== null && far > 1 && far < total - 1) {
      var at = 100 * far / total;
      html += '<u class="' + (at < 14 ? 'l' : at > 76 ? 'r' : '') + '" style="left:' + at.toFixed(1) + '%"><em>정문에서 300m</em></u>';
    }
    road.innerHTML = html + '<b class="me" style="left:0%"></b>'; me = $('.me', road);
    put('#goLane', (which === 'short' ? '최단경로' : '안전경로') + (back ? ' · 학원에서 학교로' : ' · 학교에서 학원으로'));
    put('#goEnd', Math.round(total) + 'm');
    var from = back ? P.name : R.name + ' 정문', to = back ? R.name + ' 정문' : P.name;
    if (put('#goWho', from + '에서 ' + to + '까지')) document.title = from + '에서 ' + to + '까지 같이 걷기 | 학원 가는 길';
    if (bFlip) bFlip.textContent = back ? '학교에서 학원으로' : '학원에서 학교로';
    last = ''; prev = 0; tell(0);
    hotAll = sum && sum.l3 ? sum.l3 : Math.round(hot);
    show('idle', bStart ? (back ? '학원 문 앞' : '정문') + '에서 ‘걷기 시작’을 누르세요' : '정문에서 학원까지 ' + Math.round(total) + 'm',
      runs ? '이 길에는 사고 위험 구간이 ' + runs + '곳, 모두 ' + hotAll + 'm 있습니다.' : '이 길에는 사고 위험 구간이 없습니다.');
  }

  /* 길 위에서 내게 가장 가까운 점: [걸어온 거리 m, 길에서 떨어진 거리 m]. 길이 겹치는 곳에서는 방금 있던 자리에 가까운 쪽을 고른다 */
  function locate(x, y) {
    var best = null;
    for (var i = 0; i < pts.length - 1; i++) {
      var ax = pts[i][0], ay = pts[i][1], dx = pts[i + 1][0] - ax, dy = pts[i + 1][1] - ay, L2 = dx * dx + dy * dy;
      var t = L2 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L2)) : 0;
      var off = Math.hypot(x - (ax + t * dx), y - (ay + t * dy)), s = cum[i] + t * (cum[i + 1] - cum[i]);
      var cost = off + Math.min(15, Math.abs(s - prev) * 0.05);
      if (!best || cost < best[2]) best = [s, off, cost];
    }
    return best;
  }

  /* 지금 자리에서 판에 쓸 말과 알림을 정한다. s = 걸어온 거리, off = 길에서 떨어진 거리, acc = 위치 오차 */
  function step(s, off, acc) {
    var kind, head, tail, words = '', i = 0;
    while (i < lv.length - 1 && cum[i + 1] <= s) i++;
    if (acc > FUZZY) { kind = 'fuzzy'; head = '위치가 정확하지 않습니다'; tail = '오차 ±' + Math.round(acc) + 'm. 하늘이 보이는 곳에서 잠시 기다리면 다시 알립니다.'; }
    else if (off > 500) { kind = 'off'; head = '지금은 이 길 근처가 아닙니다'; tail = '길에서 ' + (off / 1000).toFixed(off < 9950 ? 1 : 0) + 'km 떨어져 있습니다. 이 길에 오면 알리고, 지금은 ‘걷지 않고 미리 보기’로 볼 수 있습니다.'; }
    else if (off > OFF) { kind = 'off'; head = '길에서 ' + m5(off) + 'm 벗어났습니다'; tail = '이 길로 돌아오면 다시 알립니다.'; }
    else {
      prev = s; me.style.left = (100 * s / total).toFixed(1) + '%'; tell(s / total);
      var left = Math.round(total - s), x = null;
      for (var q = 0; q < xs.length; q++) if (s >= xs[q][0] - AHEAD && s < xs[q][0] + xs[q][1]) x = xs[q];   /* 신호 없는 횡단보도 20m 앞부터 다 건널 때까지 */
      if (total - s < 12) {
        kind = 'done'; head = '도착했습니다'; tail = hotAll ? '걸은 길 ' + Math.round(total) + 'm 가운데 사고 위험 구간이 ' + hotAll + 'm였습니다.' : Math.round(total) + 'm를 걷는 동안 사고 위험 구간은 없었습니다.'; words = '도착했습니다.';
      } else if (lv[i] === 3) {
        var e = i; while (e < lv.length - 1 && lv[e + 1] === 3) e++;
        kind = 'hot'; head = '여기는 사고 위험 구간입니다';
        tail = x ? '신호 없는 횡단보도가 있습니다. 멈춰서 좌우를 보고 건넙니다.' : '앞으로 ' + m5(cum[e + 1] - s) + 'm 이어집니다. 멈춰서 주변을 한 번 보고 갑니다.';
        words = '지금 사고 위험 구간입니다. 멈춰서 주변을 한 번 보고 갑니다.';
      } else if (x) {
        kind = 'cross'; head = s < x[0] - 2 ? m5(x[0] - s) + 'm 앞 신호 없는 횡단보도' : '신호 없는 횡단보도'; tail = '멈춰서 좌우를 보고 건넙니다.';
        words = '신호 없는 횡단보도입니다. 멈춰서 좌우를 보고 건넙니다.';
      } else {
        var n = i + 1; while (n < lv.length && lv[n] !== 3) n++;
        if (n >= lv.length) { kind = 'clear'; head = '남은 길에는 사고 위험 구간이 없습니다'; tail = '도착까지 ' + left + 'm.'; }
        else {
          var gap = cum[n] - s, f = n; while (f < lv.length - 1 && lv[f + 1] === 3) f++;
          if (gap <= NEAR) {
            kind = 'near'; head = m5(gap) + 'm 앞부터 사고 위험 구간'; tail = Math.round(cum[f + 1] - cum[n]) + 'm 이어집니다.';
            words = m5(gap) + '미터 앞부터 사고 위험 구간입니다. ' + Math.round(cum[f + 1] - cum[n]) + '미터 이어집니다.';
          }
          else { kind = 'ok'; head = '다음 위험 구간까지 ' + m5(gap) + 'm'; tail = (lv[i] === 2 ? '지금은 주의 구간. ' : '') + '도착까지 ' + left + 'm.'; }
        }
      }
    }
    show(kind, head, tail);
    if (kind !== last) {                             /* 알림은 상태가 바뀔 때만: 30m 앞 한 번, 들어설 때 두 번, 신호 없는 횡단보도 앞 한 번, 구간을 지나면 짧게 */
      if (kind === 'near') buzz([200], 660, 1);
      else if (kind === 'hot') buzz([300, 120, 300], 880, 2);
      else if (kind === 'cross') buzz([120], 520, 1);
      else if (last === 'hot' && (kind === 'ok' || kind === 'clear')) { buzz([80], 440, 1); words = '위험 구간을 지났습니다.'; }   /* 길 위에서 구간을 빠져나왔을 때만 */
      if (words) speak(words);
      last = kind;
    }
    return kind;
  }

  function sound() { try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { audio = null; } }
  function buzz(pattern, hz, times) {
    if (navigator.vibrate) navigator.vibrate(pattern);
    if (!audio) return;
    for (var k = 0; k < times; k++) {
      var o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + k * 0.28;
      o.frequency.value = hz; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.4, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
      o.connect(g); g.connect(audio.destination); o.start(t); o.stop(t + 0.22);
    }
  }

  /* 말로 알림: 진동과 소리만으로는 무슨 알림인지 알 수 없어, 같은 내용을 한 문장으로 읽는다. 끄면 기기에 기억한다 */
  function speak(t) {
    if (!voice || !bSay || !bSay.checked) return;
    try { speechSynthesis.cancel(); var u = new SpeechSynthesisUtterance(t); u.lang = 'ko-KR'; speechSynthesis.speak(u); spokeAt = Date.now(); } catch (e) { voice = false; }
  }
  if (bSay) {
    if (!voice) bSay.closest('p').hidden = true;
    else {
      if (HG.store('hg.say') === false) bSay.checked = false;
      bSay.addEventListener('change', function () { HG.store('hg.say', bSay.checked); if (!bSay.checked) speechSynthesis.cancel(); });
    }
  }

  function stop(keep) {
    if (watch !== null) { navigator.geolocation.clearWatch(watch); watch = null; }
    if (timer) { clearInterval(timer); timer = null; }
    if (lock) { lock.release().catch(function () {}); lock = null; }
    if (voice && !keep) speechSynthesis.cancel();
    if (bStart) bStart.textContent = '걷기 시작 · 내 위치 쓰기';
    bDemo.textContent = demoText;
    if (!keep) { last = ''; prev = 0; }
  }

  /* 끝까지 걸었으면 그 길의 ‘해 본 것’에 표시해 둔다: 학원 화면의 체크와 학교 목록의 ‘확인 n/3’에 그대로 나온다 */
  function walked() {
    var T = HG.store('hg.todo') || {}, k = pid + '.' + sid, a = T[k] || [];
    if (a.indexOf('walked') < 0) { a.push('walked'); T[k] = a; HG.store('hg.todo', T); }
    say('도착했습니다. 이 길의 ‘아이와 같이 걸어 봤다’에 표시해 두었습니다.');
  }

  if (bStart) bStart.addEventListener('click', function () {           /* 실제로 걷기 */
    if (watch !== null) { stop(); say('멈췄습니다.'); return; }
    stop();
    if (!navigator.geolocation) { say('이 브라우저는 위치를 쓸 수 없습니다. ‘걷지 않고 미리 보기’로 알림이 울리는 자리를 볼 수 있습니다.', true); return; }
    sound(); speak('걷기 알림을 시작합니다.');          /* 누른 자리에서 한 번 말해 두어야, 걷는 동안의 말이 막히지 않는다(아이폰) */
    if (navigator.wakeLock) navigator.wakeLock.request('screen').then(function (l) { lock = l; }).catch(function () {});
    say('위치를 받는 중입니다…'); bStart.textContent = '멈춤';
    board.scrollIntoView({ block: 'start' });               /* 걷는 동안에는 판이 화면 맨 위에 오게 */
    watch = navigator.geolocation.watchPosition(function (g) {
      var n = locate(g.coords.longitude * kx, g.coords.latitude * ky);
      if (!kept && n[1] <= 500) {                           /* 이 길 근처에서 걷기 시작했으면 기억한다: 첫 화면의 ‘이 길 다시 걷기’, 그리고 그 길 자체(다음 주에 이 학원이 AI 답에서 빠져도, 연결이 끊겨도 걷게) */
        kept = true; HG.store('hg.last', { p: pid, s: sid, from: R.name, to: P.name });
        HG.store('hg.route', { p: pid, s: sid, d: { name: P.name, lat: P.lat, lon: P.lon, week: P.week, url: P.url, qs: (P.qs || []).slice(0, 1), routes: [R] } });
      }
      say('위치 오차 ±' + Math.round(g.coords.accuracy) + 'm · 위치는 이 기기 안에서만 씁니다.' + (navigator.vibrate ? '' : ' 이 기기는 진동 대신 소리로 알립니다.'));
      if (step(n[0], n[1], g.coords.accuracy) === 'done') { stop(true); walked(); }
    }, function (e) {
      if (e.code === 1) { stop(); say('위치 권한이 꺼져 있습니다. 브라우저 설정에서 위치를 허용한 뒤 다시 누르거나, ‘걷지 않고 미리 보기’를 눌러 보세요.', true); }
      else say('위치를 잠시 받지 못했습니다. 하늘이 보이는 곳으로 나오면 이어서 알립니다.', true);   /* 신호가 잠깐 끊긴 것은 멈추지 않고 기다린다 */
    }, { enableHighAccuracy: true, maximumAge: 2000, timeout: 20000 });
  });

  bDemo.addEventListener('click', function () {            /* 걷지 않고 미리 보기: 같은 계산에 가상의 위치를 넣는다 */
    if (timer) { stop(); say('미리 보기를 멈췄습니다.'); return; }
    stop(); sound(); speak('미리 보기를 시작합니다.');    /* 말은 누른 그 자리에서 한 번 시작해 둔다 */
    if (P) { demo(); return; }
    bDemo.disabled = true; load(function () { bDemo.disabled = false; demo(); });   /* 길을 아직 못 받았으면 다시 받아 바로 따라간다 */
  });
  function demo() {
    var s = 0;
    say('미리 보기: 실제 걸음의 ' + FAST + '배 빠르기로 길을 따라갑니다. 진동과 소리, 말도 실제와 같은 자리에서 나고, 말하는 동안은 잠깐 멈춥니다.'); bDemo.textContent = '미리 보기 멈춤';
    board.scrollIntoView({ block: 'start' });
    timer = setInterval(function () {
      /* 알림을 말하는 동안에는 걸음을 멈춘다: 빠르게 따라가도 문장이 다음 알림에 잘리지 않게 (길어도 7초) */
      if (voice && bSay && bSay.checked && speechSynthesis.speaking && Date.now() - spokeAt < 7000) return;
      s = Math.min(total, s + 0.12 * FAST);                /* 초속 1.2m × 빠르기, 0.1초마다 */
      if (step(s, 0, 5) === 'done') {
        stop(true);
        say('미리 보기가 끝났습니다. 실제로 걸을 때는 정문에서 ‘걷기 시작’을 누르세요.');
      }
    }, 100);
  }

  if (bFlip) bFlip.addEventListener('click', function () { stop(); back = !back; build(); say(''); });

  function use(d) {                                        /* 받은(또는 기기에 기억해 둔) 학원 자료로 판과 띠를 채운다 */
    P = d; kx = 111320 * Math.cos(P.lat * Math.PI / 180);
    R = d.routes.filter(function (r) { return r.school === sid; })[0] || d.routes[0];
    if (!R) { show('idle', '이 학원에는 걸어갈 수 있는 초등학교가 없습니다', '정문에서 1.2km 안에 있는 학교만 길을 계산합니다.'); return false; }
    sid = R.school;
    if (pick) pick.innerHTML = '<button type="button" class="chip on" data-r="short">최단경로 ' + R.m[0].len + 'm</button>' +
      (R.safe ? '<button type="button" class="chip" data-r="safe">안전경로 ' + R.m[1].len + 'm</button>' : '');
    if (pick && R.safe) {
      pick.addEventListener('click', function (e) {
        var c = e.target.closest('[data-r]'); if (!c) return;
        HG.$$('.chip', pick).forEach(function (x) { x.classList.toggle('on', x === c); });
        stop(); which = c.dataset.r; build(); say('');
      });
    }
    var brand = $('#goBrand'), more = $('#goMore');
    if (brand && d.qs && d.qs[0]) brand.innerHTML = ' · 브랜드 페이지 <a href="https://www.genrank.com/ko-kr/e/' + encodeURIComponent(d.qs[0].brand) + '" rel="noopener">genrank.com/ko-kr/e/' + HG.esc(d.qs[0].brand) + '</a>';
    if (more) more.href = d.url + '#s-' + sid;
    var line = $('#goLine'); if (line) line.textContent = R.v || '';      /* 그 길의 한 줄: 얼마나 더 걸으면 위험 구간을 피하는지 (길바닥 그림과 같은 말) */
    [bStart, bDemo, bFlip].forEach(function (b) { if (b) b.disabled = false; });
    build();
    return true;
  }
  function load(then) {
    show('idle', '길을 불러오는 중입니다…', '');
    HG.getJSON(B + '/data/p/' + encodeURIComponent(pid) + '.json').then(function (d) {
      if (use(d) && then) then();
    }).catch(function (e) {
      /* 걷던 길은 기기에 기억해 둔다(hg.route). AI 답은 주마다 바뀌어서 이번 주에 이 학원이 빠졌거나, 길 위에서 연결이 끊겨도 그 길로 계속 안내한다 */
      var old = HG.store('hg.route');
      if (old && old.p === pid && old.s === sid && old.d && use(old.d)) {
        say((/HTTP 404/.test(String(e && e.message)) ? '이번 주 AI 답에는 이 학원이 없어 새 자료가 없습니다. ' : '연결이 없어 새 자료를 받지 못했습니다. ') +
          '지난번에 걸으며 기억해 둔 길(' + old.d.week + ' 주 측정)로 안내합니다.');
        if (then) then();
        return;
      }
      show('idle', '길을 불러오지 못했습니다', '연결을 확인해 주세요.');
      if (voice) speechSynthesis.cancel();
      state.className = 'state err'; state.innerHTML = '<button type="button" class="btn" id="goRetry">다시 시도</button>';
      $('#goRetry').addEventListener('click', function () { state.textContent = ''; state.className = 'state'; load(then); });
    });
  }
  load();
})();

/* ===== 7. 길바닥 그림 (.scene) — 화면을 내리면 아이가 그 길을 걷는다 ===== */
/* 정문에서 학원까지를 위에서 아래로 편 그림(site/roadpaint.py 가 그리고 templates/_walk.html 의 scene 이 놓는다). 첫 화면의 이번 주 길, 학원 페이지의 학교마다 하나씩 있다.
   그림을 움직이는 값은 그림과 함께 HTML 에 들어 있다(data-road): 길마다 아이를 세울 자리, 붉은 구간(위험 상위 3%), 신호 없는 횡단보도의 자리. 따로 받는 것이 없다.
   - 화면을 내리면: 화면 가운데쯤(46%)에 놓인 길의 자리로 아이가 걷는다. 아이 옆에는 걸음 수, 아래 안내판에는 다음 위험 구간까지 남은 거리.
     위험 구간 30m 앞에서 안내판이 노랗게, 들어서면 빨갛게 바뀌고, 신호 없는 횡단보도 앞(노란 발자국)에서는 ‘멈춤’. 화면을 한 번이라도 누른 뒤에는 그때마다 휴대폰이 진동한다
     (브라우저는 누른 적 없는 화면의 진동을 막는다).
   - ‘미리 걷기’: 정문에서 학원까지 실제 걸음의 16배 빠르기로 걸으며 화면이 아이를 따라 내려간다. 진동과 소리가 나고 무슨 알림인지 말로도 읽는다(말하는 동안은 멈춘다).
     손으로 화면을 움직이면 멈추고 그 자리부터 손으로 걷는다. 움직임을 줄여 달라는 기기에서는 화면을 가끔만 옮긴다.
   - 갈림길의 이름표(최단경로 · 안전경로)를 누르면 아이가 그 길로 옮겨 간다.
   - 먼저 묻기(.ask): 첫 화면의 길과, ‘어느 길이 좋을지 물어보기’로 받은 주소(?ask=1#s-학교)가 가리키는 학원 화면의 길은 ‘어느 길로 보낼까요?’부터 묻는다. 붉은 포장과 발자국은 가려 두고(style.css 의 .ask), 화면을 내리면 아이가 갈림길까지 걸어가 기다린다.
     이름표를 누르거나, 이름표가 화면 위쪽으로 지나가도록 더 내리거나, 미리 걷기로 갈림길에 닿으면 칠이 나타나며 답을 적는다. 한 번 답하면 그 세션에서는 다시 묻지 않는다.
     눌러 고른 때 깔리는 첫 붉은 구간이 안내판 아래에 가려 있으면 보일 만큼만 화면을 내려 준다(lift). 번호 표지가 아직 화면에 없으면 안내판은 내리라는 말부터 한다.
   거리는 두 가지 자로 센다: 그림의 자(그려 둔 선의 길이, len)와 화면에 적는 걷는 거리(m). 선은 모퉁이를 줄여 조금 짧아서, 적을 때는 m / len 을 곱한다. */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$, found = $$('.scene[data-road]'); if (!found.length) return;
  var NEAR = 30, AHEAD = 8, FAST = 16;               /* 위험 구간을 미리 알리는 거리 m · 신호 없는 횡단보도 앞 멈추는 자리(발자국)까지 m · 미리 걷기의 빠르기 */
  var voice = !!(window.speechSynthesis && window.SpeechSynthesisUtterance), bSay = $('[data-say]'), audio = null, spokeAt = 0, walking = null;   /* walking: 지금 미리 걷는 그림 */
  function m5(d) { return Math.max(5, Math.round(d / 5) * 5); }
  function sound() { try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { audio = null; } }
  function buzz(pattern, hz, times, quiet) {
    if (navigator.vibrate) try { navigator.vibrate(pattern); } catch (e) {}
    if (!audio || quiet) return;                     /* 화면을 내려 걷는 중에는 진동만 */
    for (var k = 0; k < times; k++) {
      var o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + k * 0.28;
      o.frequency.value = hz; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.4, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
      o.connect(g); g.connect(audio.destination); o.start(t); o.stop(t + 0.22);
    }
  }
  function speak(t) {
    if (!voice || !bSay || !bSay.checked) return;
    try { speechSynthesis.cancel(); var u = new SpeechSynthesisUtterance(t); u.lang = 'ko-KR'; speechSynthesis.speak(u); spokeAt = Date.now(); } catch (e) { voice = false; }
  }
  HG.speak = speak;                                  /* 9(집에서 먼저 걸어 보기)도 같은 칸(말로도 알려 주기)을 따른다 */
  function talking() { return voice && bSay && bSay.checked && speechSynthesis.speaking && Date.now() - spokeAt < 7000; }
  if (bSay) {
    if (!voice) bSay.closest('p').hidden = true;
    else {
      if (HG.store('hg.say') === false) bSay.checked = false;
      bSay.addEventListener('change', function () { HG.store('hg.say', bSay.checked); if (!bSay.checked) speechSynthesis.cancel(); });
    }
  }

  /* 길 L 위의 자리 g 에서 안내판에 쓸 말: [상태, 큰 글자, 작은 글자, 읽어 줄 문장]. 9(집에서 먼저 걸어 보기)도 같은 말을 쓴다 */
  function tellAt(L, g) {
    var k = L.m / L.len, left = Math.round((L.len - g) * k), h = null, nx = null, x = null, i;
    if ((L.len - g) * k < 12) return ['done', '도착했습니다', L.l3 ? '걸은 길 ' + L.m + 'm 가운데 사고 위험 구간이 ' + L.l3 + 'm였습니다.' : L.m + 'm를 걷는 동안 사고 위험 구간은 없었습니다.', '도착했습니다.'];
    for (i = 0; i < L.hot.length; i++) { if (g >= L.hot[i][0] && g < L.hot[i][1]) h = L.hot[i]; else if (L.hot[i][0] > g && !nx) nx = L.hot[i]; }
    for (i = 0; i < L.x.length; i++) if (g >= L.x[i][0] - AHEAD / k && g < L.x[i][0] + L.x[i][1]) x = L.x[i];
    if (h) return ['hot', '여기는 사고 위험 구간입니다', x ? '신호 없는 횡단보도가 있습니다. 멈춰서 좌우를 보고 건넙니다.' : '앞으로 ' + m5((h[1] - g) * k) + 'm 이어집니다. 멈춰서 주변을 한 번 보고 갑니다.',
      '지금 사고 위험 구간입니다. 멈춰서 주변을 한 번 보고 갑니다.'];
    if (x) return ['cross', '신호 없는 횡단보도', '노란 발자국에서 멈춰 좌우를 보고 건넙니다.', '신호 없는 횡단보도입니다. 멈춰서 좌우를 보고 건넙니다.'];
    if (!nx) return ['clear', '남은 길에는 사고 위험 구간이 없습니다', '도착까지 ' + left + 'm.', ''];
    var gap = (nx[0] - g) * k, len = Math.round((nx[1] - nx[0]) * k);
    if (gap <= NEAR) return ['near', m5(gap) + 'm 앞부터 사고 위험 구간', len + 'm 이어집니다.', m5(gap) + '미터 앞부터 사고 위험 구간입니다. ' + len + '미터 이어집니다.'];
    return ['ok', '다음 위험 구간까지 ' + m5(gap) + 'm', '도착까지 ' + left + 'm.', ''];
  }
  HG.tellAt = tellAt; HG.buzz = function (p, hz, k) { sound(); buzz(p, hz, k); };

  function make(el) {
    var SC; try { SC = JSON.parse(el.dataset.road); } catch (e) { return null; }
    var sheet = $('.sheet', el), kid = $('.kid', el), tag = $('b', kid), board = $('.board', el), now = $('b', board), sub = $('span', board), btn = $('[data-walk]', el);
    var state = el.nextElementSibling && el.nextElementSibling.classList.contains('state') ? el.nextElementSibling : null;
    var which = 'short', L = SC.short, last = '', auto = false, frame = 0, tick = 0, btnText = btn.textContent, me = { sync: sync, stop: stop };
    var body = $('svg', kid), plates = $$('.plate', el), painted = $$('.rp-zl', el);   /* 아이 그림 · 갈림길의 표지 · 길바닥에 적은 구간 길이 */
    var root = document.documentElement, card = el.closest('.walk');
    var linked = root.classList.contains('asking') && el.dataset.ask != null && !!card && card.id === decodeURIComponent(location.hash.slice(1));   /* ‘어느 길이 좋을지 물어보기’로 받은 주소가 가리키는 길 (스크립트가 도는 때에는 :target 이 아직 정해지지 않았을 수 있어 주소로 비교한다) */
    if (linked) el.classList.add('ask');
    var ask = el.classList.contains('ask') && !!SC.safe && el.dataset.ask != null, fork = ask ? +el.dataset.ask : 0;   /* 먼저 묻는 중 · 갈림길까지 그림의 자로 몇 m */
    if (!ask && plates.length && !$('.plate.on', el)) { plates[0].classList.add('on'); plates[0].setAttribute('aria-pressed', 'true'); }   /* 묻지 않는 그림(이미 답한 세션): 최단경로부터 */

    function emit(n, d) { try { el.dispatchEvent(new CustomEvent(n, { bubbles: true, detail: d })); } catch (e) {} }   /* 첫 화면의 지도(5 가)에게: 아이가 선 자리 · 답이 나온 때 */
    function tell(html) { if (state) { state.className = 'state'; state.innerHTML = html; } }
    var hold = 0;                                     /* 답을 적은 안내판은 이때까지 그대로 둔다(화면을 내리던 중에 답이 나와도 읽을 틈이 있게) */
    function show(kind, head, tail, keep) { if (!keep && Date.now() < hold) return; board.className = 'board ' + kind; now.textContent = head; sub.textContent = tail || ''; }
    function quiz(wait) {                              /* 묻는 중의 안내판. wait: 아이가 갈림길에 서서 기다리는 중 */
      var pr = plates[0].getBoundingClientRect();
      if (wait) show('idle', '어느 길로 보낼까요?', '1번이나 2번을 눌러 보세요. 화면을 더 내려도 답이 나옵니다.');
      else if (pr.bottom > window.innerHeight - board.offsetHeight) show('idle', '화면을 내리면 아이가 걷습니다', '갈림길에서 1번과 2번 중 하나를 골라 보세요.');   /* 번호 표지가 아직 안내판 아래에 있다(휴대폰 브라우저의 낮은 화면) */
      else show('idle', '1번과 2번, 어느 길로 보낼까요?', '하나를 눌러 보세요. 화면을 내리면 아이가 갈림길까지 먼저 걸어갑니다.');
    }
    /* 눌러 고른 뒤: 깔리는 첫 붉은 구간이 안내판 아래에 가려 있으면 보일 만큼만 화면을 내린다. 답을 적은 큰 글자가 화면 위로 나가지 않는 데까지. 움직임을 줄여 달라는 기기에서는 내리지 않는다 */
    function lift() {
      if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      var hots = $$('.rp-hot', el), say = $('.say', el), r = null, i, b;
      for (i = 0; i < hots.length; i++) { b = hots[i].getBoundingClientRect(); if (b.height > 0 && (!r || b.top < r.top)) r = b; }
      if (!r) return;
      var d = Math.min(Math.min(r.bottom, r.top + 150) - (window.innerHeight - board.offsetHeight - 12), say ? say.getBoundingClientRect().top - 12 : 1e9);
      if (d > 24) try { window.scrollBy({ top: Math.round(d), behavior: 'smooth' }); } catch (e) { window.scrollBy(0, Math.round(d)); }
    }
    /* 물음을 끝낸다. pick: 누른 길(short · safe), 없으면 아이가 갈림길에 닿아 저절로. 돌려주는 것: 그림 아래에 적을 한 줄 */
    function reveal(pick) {
      if (!ask) return '';
      ask = false; el.classList.remove('ask'); el.classList.add('told'); emit('hg:told', { pick: pick || '' });
      if (pick && navigator.vibrate) try { navigator.vibrate(30); } catch (e) {}      /* 고른 손끝에 짧게 한 번 */
      if (linked) root.classList.remove('asking');     /* 옆의 숫자 표와 할 일을 보인다 */
      else try { sessionStorage.setItem('hg.told', '1'); } catch (e) {}
      show('idle', pick === 'safe' ? '맞습니다. 2번이 안전경로입니다' : el.dataset.bad, pick === 'safe' ? el.dataset.ok : el.dataset.alt, true); hold = Date.now() + 3200;
      return el.dataset.gap +
        (linked ? ' <a href="' + (document.body.dataset.base || '') + '/#find">우리 아이 학교의 길도 찾아보기</a>' : '');
    }
    function rest() {                                 /* 정문에 서 있을 때의 안내판 */
      last = ''; place(0, 'idle');
      if (ask) { quiz(); return; }
      show('idle', '화면을 내리면 아이가 걷습니다', (which === 'short' ? '최단경로 ' : '안전경로 ') + L.m + 'm · 위험 구간 ' + (L.hot.length ? L.hot.length + '곳 ' + L.l3 + 'm' : '없음'));
    }
    /* 그림 위의 자리. spot(g): 선 위에서 g m 걸어간 곳의 그림 좌표 · here(): 화면 가운데쯤(46%)에 놓인 길의 자리를 선 위의 m 로 */
    function spot(g) {
      var at = L.at, i = 1;
      while (i < at.length - 1 && at[i][2] < g) i++;
      var a = at[i - 1], b = at[i], t = b[2] > a[2] ? Math.max(0, Math.min(1, (g - a[2]) / (b[2] - a[2]))) : 0;
      return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
    }
    /* 아이가 서는 화면 높이: 화면을 내리면 가운데쯤(46%). 맨 위에서 정문이 그보다 위에 보이는 넓은 화면에서는 정문에서 시작해, 내린 만큼 더 내려가 그 높이에 닿는다 */
    function here() {
      var at = L.at, r = sheet.getBoundingClientRect(), k = r.width / SC.w, d = window.pageYOffset;
      var line = Math.min(window.innerHeight * 0.46, r.top + d + SC.y0 * k + d);
      var y = Math.max(SC.y0, Math.min(SC.y1, (line - r.top) / k)), i = 1;
      while (i < at.length - 1 && at[i][1] < y) i++;
      var a = at[i - 1], b = at[i], t = b[1] > a[1] ? (y - a[1]) / (b[1] - a[1]) : 0;
      return a[2] + (b[2] - a[2]) * t;
    }
    function seen() { var r = sheet.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < window.innerHeight; }   /* 접혀 있거나 화면 밖이면 움직이지 않는다 */
    function place(g, kind) {                         /* 아이를 그 자리에 세우고, 옆의 이름표에 걸음 수나 알림을 적는다 */
      var xy = spot(g), s = g * L.m / L.len;
      kid.style.left = (100 * xy[0] / SC.w).toFixed(2) + '%'; kid.style.top = (100 * xy[1] / SC.h).toFixed(2) + '%';
      kid.classList.toggle('alt', Math.floor(s / 1.2) % 2 === 0);
      kid.dataset.k = kind;
      emit('hg:walk', { r: which, f: L.len ? g / L.len : 0, k: kind });
      tag.textContent = kind === 'hot' ? '위험 구간' : kind === 'near' ? '곧 위험 구간' : kind === 'cross' ? '멈춤' : kind === 'done' ? '도착' : s < 2 ? '' : Math.round(s / SC.step).toLocaleString('ko-KR') + '걸음';
      clear();
    }
    /* 겹치는 글자 비켜 주기: 아이나 아이 뒤의 이름표가 덮은 길바닥 글자, 아이가 밟고 선 갈림길 표지는 흐리게 하고, 아이를 지나보낸 표지에 이름표가 걸치는 동안은 이름표를 감춘다 */
    function clear() {
      var hit = function (a, b) { return a.width > 0 && b.width > 0 && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom; };
      var kb = body.getBoundingClientRect(), tb = tag.getBoundingClientRect(), over = false, i, r, on;
      for (i = 0; i < plates.length; i++) {
        r = plates[i].getBoundingClientRect(); on = hit(kb, r);
        plates[i].style.opacity = on ? 0.16 : '';
        if (!on && hit(tb, r)) over = true;
      }
      tag.style.visibility = over ? 'hidden' : '';
      for (i = 0; i < painted.length; i++) {           /* 갈림길 표지가 덮은 구간 글자는 감춘다(반만 보여 읽히지 않는다). 묻는 중에는 글자가 가려져 있다 */
        r = painted[i].getBoundingClientRect(); on = false;
        for (var j = 0; j < plates.length; j++) if (hit(plates[j].getBoundingClientRect(), r)) on = true;
        painted[i].style.opacity = on ? 0 : !ask && (hit(kb, r) || (!over && hit(tb, r))) ? 0.14 : '';
      }
    }
    function step(g, quiet) {                         /* 알림은 상태가 바뀔 때만: 30m 앞 한 번, 들어설 때 두 번, 신호 없는 횡단보도 앞 한 번, 구간을 지나면 짧게 */
      var a = tellAt(L, g), kind = a[0], words = a[3];
      show(kind, a[1], a[2]); place(g, kind);
      if (kind !== last) {
        if (kind === 'near') buzz([200], 660, 1, quiet);
        else if (kind === 'hot') buzz([300, 120, 300], 880, 2, quiet);
        else if (kind === 'cross') buzz([120], 520, 1, quiet);
        else if (last === 'hot' && (kind === 'ok' || kind === 'clear')) { buzz([80], 440, 1, quiet); words = '위험 구간을 지났습니다.'; }
        if (words && !quiet) speak(words);
        last = kind;
      }
      return kind;
    }
    function sync() {                                 /* 화면을 내리거나 길을 바꾼 뒤: 지금 화면의 자리로 */
      if (auto || !seen()) return;
      var g = here();
      if (ask) {                                       /* 묻는 중: 갈림길까지는 알림 없이 걷고, 아이는 갈림길에서 기다린다. 표지가 화면 위쪽(26%)으로 지나가면 답이 나온다 */
        var pr = plates[0].getBoundingClientRect(), w = Math.min(g, fork);
        if (g < fork || pr.top + pr.height / 2 >= window.innerHeight * 0.26) { if (w * L.m / L.len < 2) rest(); else { last = ''; place(w, 'idle'); quiz(g >= fork); } return; }
        tell(reveal());
      }
      if (g * L.m / L.len < 2) rest(); else step(g, true);
    }
    function follow(g) {                              /* 미리 걷기: 아이가 화면 가운데쯤에 머물게 화면을 내린다 */
      var r = sheet.getBoundingClientRect(), k = r.width / SC.w, top = r.top + window.pageYOffset, Y = top + spot(g)[1] * k, G = top + SC.y0 * k, A = window.innerHeight * 0.46;
      window.scrollTo(0, Math.max(0, Y - A >= A - G ? Y - A : (Y - G) / 2));
    }
    function hands(e) {                               /* 미리 걷는 중에 손으로 화면을 움직이면 멈추고 그 자리부터 손으로 걷는다 */
      if (e.type === 'keydown' && !/^(Arrow|Page|Home|End| $)/.test(e.key)) return;
      if (e.target && e.target.closest && e.target.closest('[data-walk]')) return;
      stop(); tell('미리 걷기를 멈췄습니다. 화면을 내리면 그 자리부터 걷습니다.');
    }
    function stop(keep) {
      if (frame) { cancelAnimationFrame(frame); frame = 0; }
      if (auto) { auto = false; ['wheel', 'touchstart', 'keydown'].forEach(function (ev) { window.removeEventListener(ev, hands); }); }
      if (walking === me) walking = null;
      if (voice && !keep) speechSynthesis.cancel();
      btn.textContent = btnText;
      if (!keep) last = '';
    }
    function walk() {                                 /* 화면이 그려질 때마다 걸은 시간만큼 나아간다: 초속 1.2m × 16 */
      var g = 0, t0 = 0, calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (walking && walking !== me) walking.stop();
      walking = me; auto = true; last = ''; btn.textContent = '멈춤';
      tell('미리 걷기: 실제 걸음의 ' + FAST + '배 빠르기입니다. 위험 구간 30m 앞과 들어설 때, 신호 없는 횡단보도 앞에서 진동과 소리가 나고, 말하는 동안은 잠깐 멈춥니다.');
      ['wheel', 'touchstart', 'keydown'].forEach(function (ev) { window.addEventListener(ev, hands, { passive: true }); });
      follow(0);
      frame = requestAnimationFrame(function go(t) {
        var dt = t0 ? Math.min(0.1, (t - t0) / 1000) : 0; t0 = t;
        if (!talking()) g = Math.min(L.len, g + 1.2 * FAST * dt * L.len / L.m);
        if (ask && g >= fork) { tell(reveal()); speak('2번 안전경로가 더 안전합니다.'); }
        var kind = ask ? (place(g, 'idle'), quiz(), 'ok') : step(g, false);
        if (!calm || ++tick % 30 === 0 || kind === 'done') follow(g);
        if (kind !== 'done') { frame = requestAnimationFrame(go); return; }
        frame = 0; stop(true);
        tell((which === 'short' && SC.safe ? '<button type="button" class="btn" data-again>안전경로로 다시 걷기</button>' : '') + '도착했습니다.' +
          (el.dataset.then === 'find' ? ' 이제 <a href="#find">우리 아이 학교의 길</a>을 찾아보세요.' : ' 실제로 걸을 때는 정문에서 아래의 ‘걸으면서 위험 구간 알림 받기’를 누르세요.'));
        var again = state && $('[data-again]', state);
        if (again) again.addEventListener('click', function () { choose('safe'); btn.click(); });
      });
    }
    function choose(r) {                              /* 걸을 길을 바꾼다(최단경로 · 안전경로). 묻는 중이었으면 그것이 답이다 */
      if (!SC[r]) return;
      var asked = ask, said = reveal(r);
      $$('[data-r]', el).forEach(function (x) { var on = x.dataset.r === r; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
      stop(); which = r; L = SC[r]; tell(said); if (seen()) sync(); else rest();
      if (asked) lift();
    }
    el.addEventListener('click', function (e) {
      var p = e.target.closest('[data-r]');
      if (p) { choose(p.dataset.r); return; }
      if (!e.target.closest('[data-walk]')) return;
      if (auto) { stop(); tell('미리 걷기를 멈췄습니다.'); sync(); return; }
      sound(); speak('미리 걷기를 시작합니다.');     /* 말과 소리는 누른 그 자리에서 한 번 시작해 둔다(아이폰) */
      walk();
    });
    return me;
  }
  window.HGask = 1;                                   /* 그림 옆의 한 줄 스크립트에게: 여기까지 왔으니 물음을 거두지 않아도 된다 (_walk.html 의 scene) */
  var all = found.map(make).filter(Boolean), move = 0;
  function onMove() { if (!move) move = requestAnimationFrame(function () { move = 0; all.forEach(function (s) { s.sync(); }); }); }
  window.addEventListener('scroll', onMove, { passive: true }); window.addEventListener('resize', onMove);
  document.addEventListener('toggle', onMove, true);        /* 접어 둔 길을 펼쳤을 때 */
  /* 학원 페이지: 학교마다 길이 접혀 있다. 주소의 #s-학교 가 가리키는 길을 펼쳐서 보여 준다(학교 목록에서 넘어왔을 때, 위쪽의 학교 이름을 눌렀을 때) */
  function unfold() {
    var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id);
    if (t && t.tagName === 'DETAILS' && !t.open) { t.open = true; t.scrollIntoView(); }
  }
  window.addEventListener('hashchange', unfold); unfold();
  onMove();
})();

/* ===== 8. 길 전부를 한 장에 ===== */
/* 첫 화면의 ‘길 N개를 걸어 보았습니다’(#walks). 학교마다 다른 정문을 한 점에 겹쳐 놓고, 이번 주에 계산한 길 전부를 실제 방향과 거리 그대로 한꺼번에 걷는다.
   노란 점 = 걷고 있는 길, 붉은 선 = 사고 위험 상위 3% 구간. 어느 길이 붉은 구간에 처음 들어설 때마다 옆에 적힌 수가 하나 는다(끝값은 HTML 에 적힌 수와 같다).
   자료(data/walks.json, 만드는 곳은 site/walksheet.py)는 그림이 가까워지면 받고, 그림이 절반쯤 보이면 걷기 시작한다. 움직임을 줄인 기기에서는 다 걸은 모습을 바로 그린다.
   받지 못하면 그림 자리를 접고 글만 남긴다 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG && HG.$, box = HG && $('#walks'), pic = box && $('.w-pic', box); if (!pic) return;
  var ink = $('.w-ink', pic), dots = $('.w-dots', pic), num = $('.w-n b', box), again = $('.w-again', box), g = ink.getContext && ink.getContext('2d'), o = g && dots.getContext('2d'); if (!g || !window.Path2D) { pic.hidden = true; return; }
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var PACE = 135, REACH = 930;                         /* 1초에 걷는 거리 m(실제 걸음의 120배쯤) · 그림의 짧은 쪽 절반에 담는 거리 m */
  var W = null, raf = 0, now = 0, k = 1, cx = 0, cy = 0, dpr = 1, last = num.textContent;
  function read(d) {
    var at = {}, X = [], Y = [], S = [], H = [], from = [], first = [], far = 0, i;
    for (i = 0; i < d.abc.length; i++) at[d.abc.charAt(i)] = i;
    d.walks.split(' ').forEach(function (w) {
      var x = 0, y = 0, s = 0, hit = -1, j, a, dx, dy;
      from.push(X.length); X.push(0); Y.push(0); S.push(0); H.push(0);
      for (j = 0; j < w.length; j += 2) {
        a = at[w.charAt(j)]; dx = (a % 43 - 21) * d.unit; dy = (at[w.charAt(j + 1)] - 21) * d.unit;
        if (a >= 43 && hit < 0) hit = s;
        x += dx; y += dy; s += Math.sqrt(dx * dx + dy * dy);
        X.push(x); Y.push(y); S.push(s); H.push(a >= 43 ? 1 : 0);
      }
      if (hit >= 0) first.push(hit);
      far = Math.max(far, s);
    });
    from.push(X.length); first.sort(function (a, b) { return a - b; });
    return { X: new Float32Array(X), Y: new Float32Array(Y), S: new Float32Array(S), H: new Uint8Array(H), from: from, n: from.length - 1, first: first, far: far, at: new Int32Array(from.length - 1) };
  }
  function size() {
    var w = pic.clientWidth, h = pic.clientHeight; dpr = Math.min(window.devicePixelRatio || 1, 2);
    while (dpr > 1 && w * h * dpr * dpr > 7e6) dpr -= 0.25;
    [ink, dots].forEach(function (c) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); });
    g.setTransform(dpr, 0, 0, dpr, 0, 0); o.setTransform(dpr, 0, 0, dpr, 0, 0);
    cx = w * (parseFloat(getComputedStyle(pic).getPropertyValue('--cx')) || 50) / 100; cy = h / 2; k = Math.min(w, h) / 2 / REACH;      /* 넓은 화면에서는 정문이 오른쪽에 있고 왼쪽에 글이 온다(--cx) */
    HG.$$('.w-r', pic).forEach(function (e) { e.style.top = (cy - +e.dataset.m * k) + 'px'; });
  }
  /* 바닥: 정문에서 300m 마다 동그라미 하나. 300m 는 어린이보호구역을 정하는 기준 거리다 */
  function ground() {
    g.clearRect(0, 0, pic.clientWidth, pic.clientHeight);
    g.save(); g.strokeStyle = '#f4f4f0'; g.lineWidth = 1; g.globalAlpha = 0.45; g.setLineDash([3, 6]);
    [300, 600, 900].forEach(function (m) { g.beginPath(); g.arc(cx, cy, m * k, 0, 2 * Math.PI); g.stroke(); });
    g.restore();
  }
  /* 모두가 s0 에서 s1 까지 걷는 만큼만 선을 잇는다. show: 지금 선 자리에 점을 찍는다 */
  function step(s0, s1, show) {
    var cold = new Path2D(), hot = new Path2D(), X = W.X, Y = W.Y, S = W.S, H = W.H, i, a, z, t, x, y, px, py, on, L, red = [], yel = [], end = [];
    for (i = 0; i < W.n; i++) {
      a = W.at[i]; z = W.from[i + 1] - 1; if (a >= z) continue;
      L = S[a + 1] - S[a]; t = L ? Math.max(0, (s0 - S[a]) / L) : 0;
      px = cx + (X[a] + (X[a + 1] - X[a]) * t) * k; py = cy - (Y[a] + (Y[a + 1] - Y[a]) * t) * k;
      for (;;) {
        on = H[a + 1] ? hot : cold; L = S[a + 1] - S[a];
        if (S[a + 1] <= s1) { x = cx + X[a + 1] * k; y = cy - Y[a + 1] * k; on.moveTo(px, py); on.lineTo(x, y); px = x; py = y; a++; if (a >= z) { end.push(x, y); break; } }
        else { t = L ? (s1 - S[a]) / L : 1; x = cx + (X[a] + (X[a + 1] - X[a]) * t) * k; y = cy - (Y[a] + (Y[a + 1] - Y[a]) * t) * k; on.moveTo(px, py); on.lineTo(x, y); (H[a + 1] ? red : yel).push(x, y); break; }
      }
      W.at[i] = a;
    }
    g.globalAlpha = 0.36; g.strokeStyle = '#d4d6d8'; g.lineWidth = 0.9; g.stroke(cold);
    g.globalAlpha = 1; g.strokeStyle = '#de2016'; g.lineWidth = 1.3; g.stroke(hot);
    g.globalAlpha = 0.85; g.fillStyle = '#ffd400'; for (i = 0; i < end.length; i += 2) g.fillRect(end[i] - 1, end[i + 1] - 1, 2, 2);      /* 닿은 학원 */
    g.globalAlpha = 1;
    if (!show) return;
    o.clearRect(0, 0, pic.clientWidth, pic.clientHeight);
    o.fillStyle = '#ffd400'; for (i = 0; i < yel.length; i += 2) o.fillRect(yel[i] - 1.3, yel[i + 1] - 1.3, 2.6, 2.6);
    o.fillStyle = '#ff5a4d'; for (i = 0; i < red.length; i += 2) o.fillRect(red[i] - 1.5, red[i + 1] - 1.5, 3, 3);
  }
  function count(s) {
    var lo = 0, hi = W.first.length; while (lo < hi) { var mid = (lo + hi) >> 1; if (W.first[mid] < s) lo = mid + 1; else hi = mid; }
    var word = String(lo).replace(/\B(?=(\d{3})+$)/g, ','); if (word !== num.textContent) num.textContent = word;
  }
  function upto(s) { size(); ground(); W.at.fill(0); W.from.forEach(function (f, i) { if (i < W.n) W.at[i] = f; }); for (var a = 0; a < s; a += 9) step(a, Math.min(s, a + 9), false); now = s; }
  function end() { cancelAnimationFrame(raf); raf = 0; o.clearRect(0, 0, pic.clientWidth, pic.clientHeight); num.textContent = last; again.style.visibility = calm ? 'hidden' : 'visible'; box.classList.add('walked'); }
  function walk() {
    upto(0); again.style.visibility = 'hidden'; box.classList.remove('walked');
    var t0 = 0, s = 0, was = 0;
    raf = requestAnimationFrame(function go(t) {
      if (!t0) { t0 = was = t; }
      var dt = Math.min(60, t - was) / 1000; was = t;
      var s1 = Math.min(W.far, s + dt * PACE * Math.min(1, 0.25 + (t - t0) / 900));      /* 첫 걸음은 천천히 */
      step(s, s1, true); count(s1); s = now = s1;
      if (s < W.far) raf = requestAnimationFrame(go); else end();
    });
  }
  function got(d) {
    W = read(d); box.classList.add('on');
    if (calm || !window.IntersectionObserver) { upto(W.far); end(); return; }
    size(); ground();
    var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); walk(); } }, { threshold: 0.45 });
    io.observe(pic);
  }
  function load() { HG.getJSON(box.dataset.src).then(got).catch(function () { pic.hidden = true; box.classList.add('off'); }); }
  again.addEventListener('click', walk);
  var wide = 0; window.addEventListener('resize', function () { if (!W || pic.clientWidth === wide) return; wide = pic.clientWidth; if (raf) { cancelAnimationFrame(raf); raf = 0; upto(W.far); end(); } else if (box.classList.contains('walked')) upto(W.far); else { size(); ground(); } });
  if (window.IntersectionObserver) { var near = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { near.disconnect(); load(); } }, { rootMargin: '900px 0px' }); near.observe(pic); }
  else load();
})();

/* ===== 9. 집에서 먼저 걸어 보기 (.feel) — 제자리에서 걸으면 동네 모형 속 아이가 그 길을 걷는다 ===== */
/* 아이가 혼자 가기 전에 집에서 해 보는 연습이다. 휴대폰을 들고 제자리에서 걸으면 모형 속 아이가 정문에서 학원까지 걷는다(제자리 한 걸음에 길 위의 열 걸음).
   사고 위험 구간에 들어서면 휴대폰이 진동하고, 신호 없는 횡단보도 앞에서는 아이가 멈춘다. 휴대폰을 왼쪽, 오른쪽으로 돌리면 모형도 따라 돌아가고, 두 쪽을 다 살펴야 건너간다.
   차례는 어린이 교통안전수칙(교육부 · 경찰청 · 도로교통공단)의 횡단보도 건너기와 같다: 멈춘다 · 좌우를 살핀다 · 차가 멈췄는지 본다 · 손을 들고 건넌다. 차는 연습을 위해 넣은 것이다.
   - 걸음: 움직임 센서(devicemotion). 중력 쪽(위아래) 흔들림만 골라 고르게 편 값이 문턱을 넘을 때마다 한 걸음이고, 0.3초 안에 다시 넘은 것은 같은 걸음으로 본다. 문턱은 그 사람의 걸음 세기를 따라간다.
   - 좌우: 방향 센서(deviceorientation). 휴대폰이 보는 쪽의 방위를 구해, 멈춘 때보다 22도 넘게 돌면 그쪽을 본 것이다.
   - 센서가 없거나 허락하지 않으면 화면을 두드리거나 스페이스바로 걷고, 좌우 표지를 누르거나 화살표 글쇠로 살핀다. ‘저절로 걷기’를 누르면 혼자 걸어 간다.
   - 모형은 첫 화면의 지도와 같은 것(5)이다. 받는 동안과 받지 못한 때에는 앞으로 뻗은 길만 그린다(flat): 걷고 살피는 일은 똑같이 된다.
   센서 값은 이 화면에서만 쓰고 저장하거나 보내지 않는다. */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, K = HG.mapkit, all = HG.$$('.feel'); if (!all.length) return;
  if (!window.HTMLDialogElement) { all.forEach(function (b) { b.hidden = true; }); return; }
  var PACE = 5, LOOK = 22, HOT = '#de2016', PAVE = '#d4d6d8', ROAD = '#26282c', SIGN = '#ffd400';
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, hand = window.matchMedia && matchMedia('(pointer:coarse)').matches && 'DeviceMotionEvent' in window;
  var dlg = null, el = {}, from, SC, L, X, R, pts, which, m = null, ready = false, turn = 0, raf = 0, was = 0, hint = 0, cv, cx;
  var saw, more, close, g, G, n, ph, brg, view, xi, held, seenL, car, done, auto, next, kind, turned, turnBack, sense, head, base;
  /* 뒤에서 본 아이. 길바닥 그림의 아이와 같은 노란 가방(30 덮개) · 검은 머리 · 흰 신 */
  var KID = '<svg viewBox="0 0 60 100"><defs><g id="rhk"><g class="f a"><rect x="17.5" y="60" width="11" height="28" rx="4" fill="#5b6472"/><rect x="15.5" y="83" width="14" height="9" rx="4.5" fill="#fff"/></g><g class="f b"><rect x="31.5" y="60" width="11" height="28" rx="4" fill="#5b6472"/><rect x="30.5" y="83" width="14" height="9" rx="4.5" fill="#fff"/></g>' +
    '<g class="u"><rect class="h a" x="5" y="36" width="10" height="28" rx="5" fill="#f4f4f0"/><rect class="h b" x="45" y="36" width="10" height="28" rx="5" fill="#f4f4f0"/><rect x="11" y="31" width="38" height="35" rx="9" fill="#ffd400"/><circle cx="30" cy="17" r="15.5" fill="#1b1b1b"/></g></g></defs>' +
    '<ellipse cx="30" cy="92" rx="23" ry="7" fill="#000" opacity=".5"/><g stroke="#f4f4f0" stroke-width="8" stroke-linejoin="round"><use href="#rhk"/></g><g stroke="#000" stroke-width="2.4"><use href="#rhk"/></g>' +
    '<g class="u"><circle cx="30" cy="48.5" r="10.8" fill="#fff" stroke="#de2016" stroke-width="3.8"/><text x="30" y="52.8" font-size="12" font-weight="900" text-anchor="middle">30</text></g></svg>';

  function build() {
    dlg = document.createElement('dialog'); dlg.className = 'reh'; dlg.tabIndex = -1; dlg.setAttribute('aria-labelledby', 'rhNow');
    dlg.innerHTML = '<canvas aria-hidden="true"></canvas><div class="rh-map" aria-hidden="true"></div><div class="rh-kid" aria-hidden="true">' + KID + '<b></b></div>' +
      '<div class="rh-top"><div class="rh-pick" role="group" aria-label="걸어 볼 길 고르기"><button type="button" data-r="short" aria-pressed="false">최단경로 <b></b></button><button type="button" data-r="safe" aria-pressed="false">안전경로 <b></b></button></div><button type="button" class="btn rh-x">닫기</button></div>' +
      '<div class="rh-look" hidden><button type="button" data-l="-1"><i>←</i>왼쪽</button><button type="button" data-l="1"><i>→</i>오른쪽</button></div><div class="rh-end" hidden></div>' +
      '<div class="board idle"><p role="status"><b id="rhNow"></b> <span></span></p> <button type="button" class="btn" data-auto>저절로 걷기</button></div>';
    document.body.appendChild(dlg);
    ['map', 'kid', 'look', 'end', 'pick'].forEach(function (k) { el[k] = $('.rh-' + k, dlg); });
    el.tag = $('b', el.kid); el.board = $('.board', dlg); el.now = $('b', el.board); el.sub = $('span', el.board); el.auto = $('[data-auto]', dlg); el.svg = $('svg', el.kid); cv = $('canvas', dlg); cx = cv.getContext('2d');
    $('.rh-x', dlg).addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('close', shut);
    dlg.addEventListener('pointerdown', function (e) { if (!e.target.closest('button,a')) step(); });
    dlg.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); peek(e.key === 'ArrowLeft' ? -1 : 1); }
      else if ((e.key === ' ' && !e.target.closest('button,a')) || e.key === 'ArrowUp') { e.preventDefault(); if (!e.repeat || Date.now() - hint > 240) { hint = Date.now(); step(); } }
    });
    dlg.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      if (b.dataset.r) start(b.dataset.r); else if (b.dataset.l) peek(+b.dataset.l); else if (b === el.auto) self(!auto);
    });
    window.addEventListener('resize', size);
  }
  function size() { if (!dlg || !dlg.open) return; var k = Math.min(2, window.devicePixelRatio || 1); cv.width = dlg.clientWidth * k; cv.height = dlg.clientHeight * k; cx.setTransform(k, 0, 0, k, 0, 0); if (m) m.resize(); }

  /* 누른 단추 옆의 그림(.scene)이 그 길이다. 구간 자리는 그림의 값(data-road)에서, 좌표는 첫 화면이면 #locdata, 학원 화면이면 data/p/{학원}.json 에서 읽는다 */
  function open(btn) {
    if (!dlg) build();
    from = btn.closest('.scene') || $('.scene', btn.closest('.walk') || document); more = btn.dataset.more || ''; HG.buzz([10], 440, 0); SC = JSON.parse(from.dataset.road); R = null; pts = null; sense = false; head = base = null;
    HG.$$('[data-r]', el.pick).forEach(function (b) { var x = SC[b.dataset.r]; b.hidden = !x; if (x) $('b', b).textContent = x.m + 'm'; });
    dlg.classList.remove('on', 'off'); dlg.showModal(); dlg.focus(); size(); start('short');
    var id = ++turn, w = btn.closest('.walk'), pid = w && ($('#pst') || document.body).dataset.p, sid = w && w.id.slice(2);
    (w ? HG.getJSON(HG.B + '/data/p/' + pid + '.json').then(function (d) { var r = d.routes.filter(function (x) { return x.school === sid; })[0]; return { d: d, r: r, name: d.name, gate: r.name.replace(/등학교$/, '') + ' 정문' }; })
      : Promise.resolve().then(function () { var d = JSON.parse($('#locdata').textContent), b = $('#loc'); return { d: d, r: d, name: b.dataset.name, gate: b.dataset.gate }; }))
      .then(function (x) { if (id !== turn) return; R = x; pts = R.r[which] || R.r.short; return K.load(); }).then(function () { if (id === turn && R) model(id); })
      .catch(function () { if (id === turn) lost(); });
    if (hand) {
      var may = function (E) { return E && typeof E.requestPermission === 'function' ? E.requestPermission() : Promise.resolve('granted'); };   /* 아이폰은 물어보고 허락을 받는다 */
      Promise.all([may(window.DeviceMotionEvent), may(window.DeviceOrientationEvent)]).then(function (s) {
        if (id !== turn || s.indexOf('denied') >= 0) return tapOnly(id);
        window.addEventListener('devicemotion', feel); window.addEventListener('deviceorientation', face);
        hint = setTimeout(function () { if (!n && !auto) el.sub.textContent = '움직임이 잡히지 않으면 화면을 두드려 주세요.'; }, 6000);
      }, function () { tapOnly(id); });
    }
  }
  function lost() { if (dlg.classList.contains('off')) return; dlg.classList.add('off'); if (!n) el.sub.textContent = HG.NOTE.rehFail; }      /* 모형을 받지 못했다: 앞으로 뻗은 길만 그리며 계속한다 */
  function tapOnly(id) { if (id === turn && !n) say('idle', '화면을 두드릴 때마다 한 걸음 걷습니다', '움직임 센서를 허락하면 걸음을 저절로 셉니다.'); }
  function shut() {
    turn++; cancelAnimationFrame(raf); raf = 0; clearTimeout(hint); window.removeEventListener('devicemotion', feel); window.removeEventListener('deviceorientation', face);
    if (window.speechSynthesis) try { speechSynthesis.cancel(); } catch (e) {}
    if (m) { try { m.remove(); } catch (e) {} m = null; } ready = false; el.map.innerHTML = '';
    var b = from && ($('.feel', from) || $('.feel', from.parentNode)); if (b) b.focus();
  }
  function start(r) {                                /* 정문에 다시 선다 */
    which = SC[r] ? r : 'short'; L = SC[which]; X = []; L.x.forEach(function (x) { var z = X[X.length - 1]; if (z && x[0] - z[0] - z[1] < 8) z[1] = x[0] + x[1] - z[0]; else X.push([x[0], x[1]]); }); if (R) pts = R.r[which] || R.r.short;
    g = G = n = ph = view = xi = close = 0; brg = null; saw = ''; held = seenL = done = false; car = null; turned = 0; turnBack = 0; kind = ''; was = 0; next = 0; self(false);
    HG.$$('[data-r]', el.pick).forEach(function (b) { var on = b.dataset.r === which, x = SC[b.dataset.r]; b.setAttribute('aria-pressed', on); if (x) $('b', b).textContent = on ? '걷는 중' : x.m + 'm'; });
    el.look.hidden = el.end.hidden = true; dlg.dataset.k = 'idle'; if (ready) layers();
    var first = SC.safe ? (which === 'short' ? '최단경로부터 걸어 봅니다. ' : '이번에는 안전경로입니다. ') : '';
    if (hand) say('idle', '휴대폰을 들고 제자리에서 걸어 보세요', first + '제자리 한 걸음이 길 위의 열 걸음입니다. 화면을 두드려도 됩니다.');
    else say('idle', '스페이스바를 누르면 한 걸음 걷습니다', first + '제자리 한 걸음이 길 위의 열 걸음입니다. 화면을 눌러도 됩니다.');
    if (!raf) raf = requestAnimationFrame(loop);
  }
  function self(on) { auto = on; next = 0; if (el.auto) el.auto.textContent = on ? '멈춤' : '저절로 걷기'; }
  function say(k, a, b) { el.board.className = 'board ' + k; el.now.textContent = a; el.sub.textContent = b || ''; dlg.dataset.k = k; }
  function real(d) { return d * L.m / L.len; }                                 /* 그림의 자 → 걷는 거리(m) */
  function limit() { return xi < X.length ? Math.max(0, X[xi][0] - 3) : L.len; }   /* 여기까지만 갈 수 있다: 아직 살피지 않은 횡단보도 앞, 또는 학원 */
  function step() {
    if (done) return;
    if (held) { if (navigator.vibrate) try { navigator.vibrate(20); } catch (e) {} el.look.classList.remove('nudge'); void el.look.offsetWidth; el.look.classList.add('nudge'); return; }   /* 아직 살피지 않았다: 걸어도 나아가지 않는다 */
    n++; G = Math.min(limit(), G + PACE * L.len / L.m);
  }
  /* 신호 없는 횡단보도 앞. 차는 첫 번째에는 왼쪽에서, 다음에는 오른쪽에서 온다(번갈아) */
  function hold() {
    held = true; seenL = false; base = head; car = { side: xi % 2 ? 1 : -1, t: -1 }; dlg.classList.toggle('sense', sense);
    el.look.hidden = false; mark(); HG.buzz([200, 80, 200], 660, 2); HG.speak('멈춥니다. 왼쪽을 보세요.');
    say('cross', '멈춤. 왼쪽을 보세요', sense ? '휴대폰을 왼쪽으로 돌리면 동네도 따라 돌아갑니다.' : '왼쪽 표지' + (hand ? '를' : '나 ← 글쇠를') + ' 누르세요.');
  }
  function mark() {      /* 지금 볼 쪽은 노란 표지, 본 쪽은 검은 표지 */
    var b = HG.$$('button', el.look); b[0].className = seenL ? 'ok' : 'now'; b[1].className = seenL ? 'now' : ''; 
  }
  function peek(d) { turned = d * 62; turnBack = performance.now() + 1100; }     /* 표지를 누르거나 화살표로: 그쪽을 보고 돌아온다 */
  function looking(now) {
    var d = turned || (sense ? Math.max(-80, Math.min(80, off(head - base))) : 0), side = seenL ? 1 : -1;
    if (d * side < LOOK) return;
    if (car.side === side && car.t < 0) { car.t = 0; say('cross', '차가 옵니다. 멈출 때까지 기다립니다', '차는 연습을 위해 넣은 것입니다.'); }      /* 그쪽을 보면 차가 다가와 정지선에 선다 */
    if (car.side === side && car.t < 1) { turnBack = now + 500; return; }
    if (!seenL) { seenL = true; mark(); HG.buzz([60], 520, 1); HG.speak('이제 오른쪽을 보세요.'); say('cross', '이제 오른쪽을 보세요', car.side < 0 ? '왼쪽 차가 멈췄습니다.' : '왼쪽에는 차가 없습니다.'); return; }
    held = false; xi++; el.look.hidden = true; HG.buzz([60, 60, 60], 780, 1); HG.speak('손을 들고 건너세요.');
    say('go', '손을 들고 건너세요', (car.side > 0 ? '오른쪽 차가 멈췄습니다. ' : '오른쪽에는 차가 없습니다. ') + '제자리에서 걸으면 건너갑니다.'); kind = 'go';
  }
  function off(a) { return ((a % 360) + 540) % 360 - 180; }
  function end() {
    done = true; self(false); var two = SC.safe && SC.short, w = from.closest('.walk') || $('#example .walk'), a = w && $('a[href*="/go/"]', w);
    HG.buzz([80, 60, 80], 880, 2); HG.speak('도착했습니다.'); say('done', '도착했습니다', L.m + 'm를 걸었습니다.');
    el.end.innerHTML = '<p class="verdict">' + (which === 'safe' ? '안전경로' : '최단경로') + '</p><p class="gain">사고 위험 구간 <b>' + L.l3 + 'm</b></p><p class="gain">신호 없는 횡단보도 <b>' + L.x.length + '번</b></p>' +
      (which === 'safe' && more ? '<p class="gain">최단경로보다 <b>' + (+more) + 'm</b> 더 걸었습니다</p>' : '') +
      (two ? '<button type="button" class="btn" data-r="' + (which === 'safe' ? 'short' : 'safe') + '">' + (which === 'safe' ? '최단경로로 걸어 보기' : '안전경로로 걸어 보기') + '</button>' : '') +
      '<a class="btn" href="' + HG.B + '/go/' + (a ? a.getAttribute('href').replace(/^[^?]*/, '') : '') + '">밖에서 아이와 같이 걷기</a>' +
      (w ? '<button type="button" class="btn" data-send>' + (two && $('[data-quiz]', w) ? '가족에게 어느 길이 좋을지 물어보기' : '가족에게 이 길 보내기') + '</button>' : '');
    var out = $('[data-send]', el.end); if (out) out.addEventListener('click', function (e) { e.stopPropagation(); HG.sendWalk(out, w); });      /* 막아 두지 않으면 학교 화면의 ‘이 결과 보내기’(3)도 같은 이름으로 받는다 */
    el.end.hidden = false;
  }

  /* 한 장씩: 걸은 만큼 다가가고, 살피는 쪽으로 돌고, 차를 움직인다 */
  function loop(now) {
    raf = requestAnimationFrame(loop);
    var dt = was ? Math.min(0.1, (now - was) / 1000) : 0; was = now;
    if (auto && !done && now > next) {
      if (!held) { step(); next = now + 420; }
      else { peek(seenL ? 1 : -1); next = now + 700; }
    }
    if (turnBack && now > turnBack) { turnBack = 0; turned = 0; }
    g += (G - g) * (1 - Math.exp(-dt * 5)); ph += (n - ph) * (1 - Math.exp(-dt * 9)); if (G - g < 0.05) g = G;
    if (car && car.t >= 0 && car.t < 1) car.t = Math.min(1, car.t + dt / 2.1);
    if (held) looking(now);
    else if (!done && n && xi < X.length && g >= limit() - 0.2) hold();
    if (!done && g >= L.len - 0.3) end();
    if (sense && !held && head !== null) base += off(head - base) * (1 - Math.exp(-dt / 1.4));      /* 걷는 동안에는 지금 보는 쪽이 앞이 된다 */
    var want = sense && head !== null && base !== null ? Math.max(-75, Math.min(75, off(head - base))) : turned; if (turned) want = turned;
    view += (want - view) * (1 - Math.exp(-dt * (calm ? 60 : 8)));
    var x = X[held ? xi : xi - 1], by = held || (x && xi && g < x[0] + x[1] + 4) ? 1 : 0; close += (by - close) * (1 - Math.exp(-dt * (calm ? 60 : 3)));      /* 횡단보도에서는 가까이 다가가 내려다본다 */
    if (!held && !done && n) board();
    draw(now);
  }
  function board() {                                 /* 안내판: 길바닥 그림과 같은 말(7 의 HG.tellAt). 횡단보도를 건너는 동안에는 ‘손을 들고’ */
    var x = xi && X[xi - 1], a;
    if (x && g < x[0] + x[1]) return;
    a = HG.tellAt(L, g); if (a[0] === 'done' || a[0] === 'cross') return;
    if (a[0] !== kind) { if (a[0] === 'hot') HG.buzz([300, 120, 300], 880, 2); else if (a[0] === 'near') HG.buzz([200], 660, 1); if (a[3]) HG.speak(a[3]); kind = a[0]; }
    if (el.now.textContent !== a[1]) say(a[0], a[1], a[2]);
  }
  function kidAt(x, y, h) {
    var sw = Math.cos(Math.PI * ph), up = Math.abs(Math.sin(Math.PI * ph)), set = function (q, v) { HG.$$(q, el.svg).forEach(function (e) { e.setAttribute('transform', 'translate(0,' + v.toFixed(2) + ')'); }); };
    el.kid.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)'; el.kid.style.setProperty('--h', h.toFixed(1) + 'px');
    set('.u', -3.4 * up); set('.f.a', -6 * Math.max(0, sw)); set('.f.b', -6 * Math.max(0, -sw)); set('.h.a', -5 * Math.max(0, -sw)); set('.h.b', -5 * Math.max(0, sw));
    el.tag.textContent = g > 1 ? Math.round(real(g) / SC.step).toLocaleString('ko-KR') + '걸음' : '';
  }
  function draw() {
    var w = dlg.clientWidth, h = dlg.clientHeight, kh = Math.max(84, Math.min(190, h * 0.15)) * (1 - 0.2 * close);
    if (ready && pts) {
      var f = g / L.len, k = 1 / L.len, here = K.along(pts, f, R.d.lat), a = K.along(pts, Math.max(0, f - 10 * k), R.d.lat), c = K.along(pts, Math.min(1, f + 22 * k), R.d.lat), kx = Math.cos(R.d.lat * Math.PI / 180);
      var b = Math.atan2((c[0] - a[0]) * kx, c[1] - a[1]) * 180 / Math.PI; if (brg === null) brg = b; else brg += off(b - brg) * 0.07;
      var t = (brg + view) * Math.PI / 180, ahead = 6 + 9 * Math.abs(view) / 62, zoom = 17.75 + 1.4 * close + Math.log2(Math.min(w, h * 0.6) / 390);
      var see = [g, brg + view, zoom, w, h].map(function (v) { return v.toFixed(2); }).join();
      if (see !== saw) { saw = see; m.jumpTo({ center: [here[0] + Math.sin(t) * ahead / (111320 * kx), here[1] + Math.cos(t) * ahead / 110540], bearing: brg + view, zoom: zoom, pitch: 62 - 15 * close, padding: { top: Math.round(h * 0.2), bottom: 0, left: 0, right: 0 } }); }
      if (car && car.t !== car.was) { car.was = car.t; m.getSource('car').setData(carAt()); }
      var q = m.project(here); kidAt(q.x, q.y, kh); return;
    }
    flat(w, h, kh);
  }
  /* 모형이 오기 전: 앞으로 뻗은 길 하나(소실점 하나짜리 그림). 붉은 구간과 횡단보도는 제 거리에 놓인다 */
  function flat(w, h, kh) {
    var W = Math.min(w, h * 0.75), H = h * 0.33, C = (h * 0.7 - H) * 9, F = W * 0.62, sx = w / 2 - Math.tan(view * Math.PI / 180) * F, s, y = function (z) { return H + C / z; };
    var slab = function (s0, s1, half, col) { var z0 = Math.max(2.2, s0 - g + 9), z1 = s1 - g + 9; if (z1 <= 2.2) return; var a = half * F / z0, b = half * F / z1; cx.fillStyle = col; cx.beginPath(); cx.moveTo(sx - a, y(z0)); cx.lineTo(sx + a, y(z0)); cx.lineTo(sx + b, y(z1)); cx.lineTo(sx - b, y(z1)); cx.fill(); };
    cx.fillStyle = ROAD; cx.fillRect(0, 0, w, h);
    for (s = Math.floor((g + 110) / 5) * 5; s > g - 9; s -= 5) if (s >= 0 && s < L.len) slab(s, Math.min(L.len, s + 4.8), 2.6, which === 'safe' ? SIGN : PAVE);
    L.hot.slice().reverse().forEach(function (x) { if (x[0] < g + 110) slab(x[0], Math.min(x[1], g + 110), 2.6, HOT); });
    L.x.forEach(function (x) { if (x[0] > g + 110) return; slab(x[0], x[0] + x[1], 5.2, ROAD); for (var i = 0; i + 0.9 <= x[1]; i += 1.8) slab(x[0] + i, x[0] + i + 0.9, 4.8, '#fff'); });
    kidAt(w / 2, h * 0.7, kh * 1.15);
  }

  /* 동네 모형. 걷는 길은 낮은 보도, 붉은 구간은 붉은 보도, 신호 없는 횡단보도는 흰 줄로 땅에 그린다 */
  function poly(p, c, prop) { var kx = 111320 * Math.cos(R.d.lat * Math.PI / 180), q = p.map(function (v) { return [c[0] + v[0] / kx, c[1] + v[1] / 110540]; }); q.push(q[0]); return { type: 'Feature', properties: prop, geometry: { type: 'Polygon', coordinates: [q] } }; }
  function box(c, d, a0, a1, b0, b1, prop) { var u = [d[0], d[1]], v = [d[1], -d[0]]; return poly([[a0, b0], [a1, b0], [a1, b1], [a0, b1]].map(function (p) { return [u[0] * p[0] + v[0] * p[1], u[1] * p[0] + v[1] * p[1]]; }), c, prop); }   /* d: 걷는 쪽, 그 오른쪽이 v */
  function dirAt(s) { var a = K.along(pts, Math.max(0, s - 3) / L.len, R.d.lat), b = K.along(pts, Math.min(L.len, s + 3) / L.len, R.d.lat), x = (b[0] - a[0]) * Math.cos(R.d.lat * Math.PI / 180) * 111320, y = (b[1] - a[1]) * 110540, l = Math.hypot(x, y) || 1; return [x / l, y / l]; }
  function fc(f) { return { type: 'FeatureCollection', features: f || [] }; }
  function carAt() {                                 /* 차: 그쪽 차로를 달려와 횡단보도 앞에 선다. 왼쪽 차는 가까운 차로, 오른쪽 차는 먼 차로. 아이 그림이 실제보다 크므로 차도 1.5배로 그린다 */
    var x = X[held ? xi : xi - 1]; if (!car || car.t < 0 || !x) return fc();
    var c = K.along(pts, (x[0] + x[1] / 2) / L.len, R.d.lat), d = dirAt(x[0] + x[1] / 2), e = 1 - Math.pow(1 - car.t, 2.2), s = car.side, near = 7.5 + 34 * (1 - e), lane = s < 0 ? -x[1] * 0.22 : x[1] * 0.22;
    var A = function (p, q, b0, b1, prop) { return box(c, d, lane + p, lane + q, s < 0 ? -near - b1 : near + b0, s < 0 ? -near - b0 : near + b1, prop); };
    return fc([A(-1.9, 1.9, 0, 8.6, { b: 0.6, h: 2.9, c: '#ffffff' }), A(-1.65, 1.65, 2.3, 7.8, { b: 2.9, h: 4.7, c: '#15171a' }), A(-1.65, -0.8, -0.16, 0.1, { b: 1.4, h: 2.3, c: SIGN }), A(0.8, 1.65, -0.16, 0.1, { b: 1.4, h: 2.3, c: SIGN })]);
  }
  function layers() {
    var lat = R.d.lat, rib = K.ribbons(pts, which === 'safe' ? SIGN : PAVE, lat, 4.6), bars = [];
    L.x.forEach(function (x) { var c = K.along(pts, x[0] / L.len, lat), d = dirAt(x[0] + x[1] / 2); bars.push(box(c, d, -0.5, x[1] + 0.5, -5.4, 5.4, { h: 0.9, c: ROAD })); for (var i = 0; i + 0.9 <= x[1]; i += 1.8) bars.push(box(c, d, i, i + 0.9, -4.8, 4.8, { h: 1.0, c: '#ffffff' })); });
    m.getSource('way').setData(rib.base); m.getSource('hot').setData(rib.hot); m.getSource('zeb').setData(fc(bars)); m.getSource('car').setData(fc());
  }
  function model(id) {
    var gate = pts[0], dest = pts[pts.length - 1], own;
    try { own = m = K.map({ container: el.map, style: K.style(true), center: [gate[0], gate[1]], zoom: 17.5, pitch: 62, interactive: false, pixelRatio: Math.min(2, window.devicePixelRatio || 1) }); } catch (e) { return lost(); }
    m.on('error', function () { if (id === turn && !ready) lost(); });
    m.on('load', function () {
      if (id !== turn || m !== own) return;
      m.addSource('cells', { type: 'geojson', data: K.cells(R.d, { 3: 0.5, 2: 0.3 }, 2) });
      m.addLayer({ id: 'cells', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.94 } }, 'bld-shade');
      [['way', ['get', 'c'], 0.8], ['hot', HOT, 0.85], ['zeb', ['get', 'c'], ['get', 'h']], ['car', ['get', 'c'], ['get', 'h']]].forEach(function (x) {
        m.addSource(x[0], { type: 'geojson', data: fc() });
        m.addLayer({ id: x[0], type: 'fill-extrusion', source: x[0], paint: Object.assign({ 'fill-extrusion-color': x[1], 'fill-extrusion-height': x[2] }, x[0] === 'car' ? { 'fill-extrusion-base': ['get', 'b'] } : {}) });
      });
      ['road-name', 'poi'].forEach(function (q) { if (m.getLayer(q)) m.setLayoutProperty(q, 'visibility', 'none'); });
      K.sign(m, dest, HG.esc(R.name), 'dest'); K.sign(m, gate, HG.esc(R.gate), 'gate'); ready = true; layers(); dlg.classList.add('on');
    });
  }

  /* 센서 */
  var pace = null;
  function feel(e) {
    var a = e.acceleration, q = e.accelerationIncludingGravity, v;
    if (!q || q.x === null || q.x === undefined) return;
    pace = pace || { rest: null, m: 0, top: 2, up: false, last: 0 };
    if (a && a.x !== null && a.x !== undefined) { var gx = q.x - a.x, gy = q.y - a.y, gz = q.z - a.z, J = Math.hypot(gx, gy, gz) || 1; v = (a.x * gx + a.y * gy + a.z * gz) / J; }
    else { var s = Math.hypot(q.x, q.y, q.z); pace.rest = pace.rest === null ? s : pace.rest + (s - pace.rest) * 0.06; v = s - pace.rest; }
    pace.m += (v - pace.m) * 0.4; pace.top = Math.max(pace.m, pace.top * 0.996);
    var hi = Math.max(0.8, pace.top * 0.45), t = e.timeStamp || Date.now();
    if (!pace.up && pace.m > hi) { pace.up = true; if (t - pace.last > 300) { pace.last = t; if (!auto) step(); } }
    else if (pace.up && pace.m < hi * 0.5) pace.up = false;
  }
  function face(e) {                                 /* 휴대폰이 보는 쪽(북쪽 0도, 오른쪽으로 돌면 커진다). 화면 뒤쪽과 위쪽을 땅에 비춘 것을 더해, 눕혀 들든 세워 들든 같은 쪽을 가리키게 한다 */
    if (e.alpha === null || e.alpha === undefined) return;
    var r = Math.PI / 180, sa = Math.sin(e.alpha * r), ca = Math.cos(e.alpha * r), sb = Math.sin(e.beta * r), cb = Math.cos(e.beta * r), sc = Math.sin(e.gamma * r), cc = Math.cos(e.gamma * r);
    head = Math.atan2(-(ca * sc + sa * sb * cc) - sa * cb, -(sa * sc - ca * sb * cc) + ca * cb) / r; if (base === null) base = head; sense = true;
  }
  all.forEach(function (b) { b.addEventListener('click', function () { open(b); }); });
  /* 첫 화면의 짧은 영상(#try): 화면에 들어온 동안만 돈다. 움직임을 줄여 달라는 기기에서는 단추를 눌러야 돈다 */
  var film = $('.try-v'); if (!film) return;
  if (calm || !('IntersectionObserver' in window)) { film.controls = true; return; }
  new IntersectionObserver(function (e) { if (e[0].isIntersecting) { var q = film.play(); if (q && q.catch) q.catch(function () { film.controls = true; }); } else film.pause(); }, { threshold: 0.35 }).observe(film);
})();
