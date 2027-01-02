/* 학원 가는 길 app.js: 브라우저에서 실행되는 코드 전체입니다. API 키는 없습니다. 여기서 읽는 JSON은 GenRank.com API 응답을 서버에서 받아 매주 계산해 둔 결과입니다(pipeline/weekly.py).
   맨 앞은 빈 결과, 느린 응답, 요청 실패를 화면에 안내하는 코드입니다(NOTE: 안내 문구, HG.told: 안내 방법). 파일 구성은 그 아래에 있습니다. */
(function () {
  'use strict';
  var HG = window.HG = { B: document.body.dataset.base || '', WEEK: document.body.dataset.week };
  var NOTE = HG.NOTE = {
    wait: '학교 목록을 불러오는 중입니다…',
    slow: '학교 목록을 불러오는 데 시간이 걸리고 있습니다. 잠시만 기다려 주세요…',   /* 느린 응답: 3.5초 뒤 */
    fail: '학교 목록을 불러오지 못했습니다. 인터넷 연결을 확인해 주세요.',   /* 실패: 15초가 지나거나 연결이 끊기면 [다시 시도] 버튼과 함께 표시 */
    none: function (q, wa) { return '“' + q + '”' + wa + ' 일치하는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 입력해 보세요.'; }   /* 빈 결과 */
  };
  /* 불러오는 중, 지연(3.5초 뒤), 실패를 같은 방식으로 안내합니다. box에 문구를 표시하고, 실패하면 [다시 시도] 버튼(id)을 붙여 again을 다시 실행합니다 */
  HG.told = function (url, box, words, again, id, slowMs) {
    box.className = 'state'; box.textContent = words.wait;
    var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
    return HG.getJSON(url).then(function (d) { clearTimeout(slow); return d; }, function (e) {
      clearTimeout(slow); box.className = 'state err';
      box.innerHTML = words.fail + '<span class="act"><button type="button" class="btn" id="' + id + '">다시 시도</button>' + (words.more || '') + '</span>';
      HG.$('#' + id).onclick = again;
      throw e;
    });
  };
  HG.getJSON = function (url, ms) {      /* 15초 제한 fetch: 지연과 실패를 화면에 안내하기 위해 사용. 연결이 잠깐 끊긴 것이면 0.7초 뒤에 한 번 더 받음 */
    var ctl = new AbortController(), t = setTimeout(function () { ctl.abort(); }, ms || 15000), ask = function () { return fetch(url, { signal: ctl.signal }); };
    return ask().catch(function (e) { if (ctl.signal.aborted) throw e; return new Promise(function (ok) { setTimeout(ok, 700); }).then(ask); }).then(function (r) {
      clearTimeout(t);
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  };

  /* 파일 구성
   1. 공통       15초 제한 fetch, 안내 문구(HG.NOTE: 빈 결과, 느린 응답, 요청 실패, 위치 오류)와 안내 방법(HG.told: 불러오는 중 → 지연 → 실패와 다시 시도), localStorage,
                 측정 주가 9일 넘게 지나면 맨 위에 안내, 없는 주소(지난주에만 있던 학원, 학교, 질문)에서는 이번 주 페이지로 안내
   2. 학교 검색   학교 이름, 학원 이름, AI에게 한 질문, 지역과 과목 검색. “송도 해송초”처럼 지역을 함께 입력하면 그 지역의 학교를 먼저 표시. AI에게 받은 답변을 붙여넣으면 답변에 나온 학원을 아이 학교에서 가는 길의 위험 구간이 짧은 순서로 정리.
                 다시 방문하면 저장한 학교에 새로 추천된 학원과 지난번에 함께 걸은 길을 먼저 표시.
                 안내하는 상황: 불러오는 중, 지연(3.5초 뒤 “시간이 걸리고 있습니다”), 실패(“다시 시도” 버튼), 일치하는 학교나 학원 없음(빈 결과),
                 걸어갈 수 있는 학원 없음(추천 학원이 있는 가까운 학교 표시), 위치 권한 거부, 5km 이내에 학교 없음(지역 목록으로 연결)
   3. 준비하기    문의할 내용 복사, 공유, 이 경로만 인쇄, 준비 체크리스트(학교 목록에 ‘준비 2/3’ 표시)
   4. 목록 정리   과목, 정렬, 성인 대상 제외, 새로 추천된 곳. 조건에 맞는 학원이 없으면 안내. 학교 저장
   5. 지도        실제 동네의 3D 지도: 50m 위험 격자를 서 있는 칸으로 세우고, 비교 막대에서 고른 경로를 굵게 표시. 지도를 받지 못하면 안내하고, 약도와 표는 그대로 표시
   6. 아이와 함께 걷기   실제로 걸을 때 사고 위험 구간(보행 사고 위험 상위 3%) 30m 앞, 구간에 들어설 때, 신호등 없는 횡단보도 앞에서 진동과 음성으로 알림. 위치 권한 거부, 위치 부정확, 경로 이탈도 안내
   7. 경로 비교   최단경로와 안전경로를 같은 축척의 막대로 비교. 경로를 고르면 첫 화면의 모형과 지도에서도 그 길이 굵어지고, 얼마나 더 걸어 무엇을 줄이는지 음성으로 들을 수 있음
   8. 첫 화면의 그림   안전경로가 나오기까지(GenRank.com API → 공공데이터 → 50m 격자 → 두 경로)를 모형 위에 한 겹씩, 이번 주 최단경로 전체를 한 장에
   9. 아이 눈높이로 걸어 보기   자녀 보행로 체험 시뮬레이션. 실제 도로와 건물을 옮긴 3D 공간을 아이 눈높이에서 걸어감(제자리 걸음을 동작 센서로 인식). 길에는 50m 격자의 보행 위험도를 겹쳐 표시.
                 신호등 없는 횡단보도에서는 휴대폰을 아이 눈높이까지 내리면 보이던 차가 주차된 차에 가려지고, 좌우로 돌려 확인해야 건널 수 있음(방향 센서)
                 그 순간을 어른 눈높이와 아이 눈높이로 비교한 그림으로 만들어 가족에게 공유(‘이 장면 공유하기’)
   10. 아이 눈높이   횡단보도 앞에 선 사람의 눈으로 본 거리를 눈높이에 맞춰 원근법으로 그림. 시속 30km로 달려오는 차가 보이는 순간 화면을 누르면, 어른(150cm)과 아이가 몇 초나 차이 나는지 알려 줌.
                 ‘운전자 눈’을 누르면 같은 횡단보도를 운전석에서 보고, 주차된 차에 가려진 아이를 찾아볼 수 있음. ‘10m 비우면’을 누르면 주차된 차가 10m 뒤로 옮겨 가고, 가려졌던 차가 보임
                 학원 페이지에서는 그 경로에 있는 신호등 없는 횡단보도를 하나씩, 실제 건물과 함께 보여 줌
   11. Safari의 줄바꿈   문장 부호가 들어간 낱말이 두 줄로 나뉘지 않게 함(Safari에서만 실행) */

  /* ===== 1. 공통 ===== */
  /* 모든 페이지에서 사용하는 공통 기능입니다.
     브라우저에는 API 키가 없습니다. 여기서 읽는 JSON은 GenRank.com API 응답(학원 이름, 추천한 AI 수, 측정 주)을 pipeline/에서 받아 학교 정문에서 가는 경로까지 계산해 둔 결과입니다.
     - HG.getJSON : 15초 제한 fetch(지연과 실패를 화면에 안내)
     - HG.NOTE    : 안내 문구(빈 결과, 느린 응답, 요청 실패, 위치 오류), HG.told : 불러오는 중, 지연, 실패를 같은 방식으로 안내
     - HG.store   : localStorage(저장한 학교, 준비 체크리스트). 사용할 수 없으면 null
     - 측정 주가 9일 넘게 지나면 화면 맨 위에 안내
     - 입력창을 누르면 화면에 없는 글자를 위한 글꼴 조각 목록을 받음 */
  HG.$ = function (s, r) { return (r || document).querySelector(s); };
  HG.$$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  HG.day = function (w) { return String(w || '').replace(/^\d+-0?(\d+)-0?(\d+)$/, '$1월 $2일'); };      /* 2026-12-27 → 12월 27일 */
  HG.n = function (v) { return Math.round(v).toLocaleString('ko-KR'); };      /* 1132 → 1,132 */
  HG.icon = function (n) { return '<svg class="i" aria-hidden="true"><use href="#i-' + n + '"/></svg>'; };      /* 아이콘 모음은 base.html 맨 끝에 있음 */
  HG.esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  /* 2D로 그린 거리의 해상도: 한 장에 45ms가 넘게 걸리는 일이 이어지면 한 단계 낮춤. 3D는 street3d/street.js가 기기의 속도에 맞춰 스스로 조절함 */
  HG.tune = function () {
    var late = 0; return function (dt, fine) { late = dt > 0.045 ? late + 1 : Math.max(0, late - 0.25); if (late < 12) return fine; late = 0; return Math.min(fine, 1.25); };
  };
  HG.store = function (k, v) {
    try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; }
  };
  /* 동작 센서(devicemotion). HG.rising은 휴대폰의 위쪽 가속도(m/s²)이고, 중력을 뺀 가속도를 주지 않는 기기에서는 null입니다.
     HG.lift는 휴대폰을 위아래로 움직인 높이(m)를 어림합니다. 위쪽 가속도를 두 번 더하고, 오차가 쌓이지 않게 조금씩 0으로 되돌립니다. null을 넣으면 0부터 다시 시작합니다 */
  HG.rising = function (e) {
    var a = e.acceleration, q = e.accelerationIncludingGravity; if (!a || !q || a.x === null || a.x === undefined) return null;
    var x = q.x - a.x, y = q.y - a.y, z = q.z - a.z; return (a.x * x + a.y * y + a.z * z) / (Math.hypot(x, y, z) || 1);
  };
  HG.lift = function () {
    var was = 0, skew = 0, vel = 0, pos = 0;
    return function (e) {
      if (!e) return vel = pos = 0;
      var up = HG.rising(e) || 0, t = e.timeStamp || performance.now(), dt = was ? Math.max(0, Math.min(0.06, (t - was) / 1000)) : 0; was = t;
      skew += (up - skew) * (1 - Math.exp(-dt / 5)); up -= skew;      /* 가만히 있어도 0이 아닌 센서의 치우침을 뺌 */
      vel = (vel + up * dt) * Math.exp(-dt / 0.8); return pos = (pos + vel * dt) * Math.exp(-dt / 1.1);
    };
  };
  /* 저장해 둔 목록(pids, names)에 있던 학원인지 확인합니다. 번호나 이름이 같으면 같은 학원으로 봅니다 */
  HG.had = function (saved) {
    var seen = {}, flat = function (s) { return '=' + String(s || '').replace(/[^0-9a-z가-힣]/gi, '').toLowerCase(); };
    (saved.pids || []).forEach(function (p) { seen[p] = 1; if (saved.names && saved.names[p]) seen[flat(saved.names[p])] = 1; });
    return function (pid, name) { return !!(seen[pid] || (name && seen[flat(name)])); };
  };
  /* 나머지 안내 문구: 위치 오류, 걸어갈 수 있는 학원이 없는 학교, 지도, 새 측정 결과가 늦을 때.
     GenRank.com API 응답을 다 받지 못한 주의 안내(받은 건수와 HTTP 코드)는 화면을 만들 때 넣습니다: site/templates/base.html의 p.notice */
  Object.assign(NOTE, {
    nonePasted: '입력한 글에서 초등학교나 이번 주 AI 추천 학원을 찾지 못했습니다. 학교 이름 앞부분만 입력해 보세요.',
    bare: '걸어서 1.2km 이내에 위치가 확인된 이번 주 AI 추천 학원이 없습니다. ',    /* 학원이 없는 학교: 추천 학원이 있는 가까운 학교를 대신 표시 */
    where: '위치를 확인하지 못했습니다. 위치 사용을 허용하거나 학교 이름으로 검색해 주세요.',
    far: '5km 이내에 AI 추천 학원이 있는 초등학교가 없습니다. ',
    filter: '선택한 조건에 맞는 학원이 없습니다. 과목과 AI를 ‘전체’로 바꾸거나 ‘성인 대상’ 제외를 해제해 보세요.',
    mapFail: function (rest) { return '지도를 불러오지 못했습니다. ' + rest + ' 그대로 볼 수 있습니다. '; },      /* [다시 시도] 버튼과 함께 표시(lostMap) */
    rehFail: '도로와 건물을 불러오지 못해 경로와 위험도만 표시합니다. 연습은 그대로 할 수 있습니다.',          /* 집에서 미리 걸어 보기 */
    stale: function (week) { return '현재 표시된 AI 답변은 ' + HG.day(week) + ' 주 측정 결과입니다. 새 측정 결과는 아직 반영되지 않았습니다.'; }
  });
  /* 글꼴: type.css에는 대부분의 화면에 나오는 글자가, type-more.css에는 이름에 가끔 나오는 글자가 들어 있습니다(site/typecut.py).
     type-more.css가 먼저 필요하지 않은 화면에서는 화면이 표시된 뒤에 받아 둡니다(검색 결과와 저장한 학교의 이름에 사용).
     검색창에는 사이트에 없는 글자도 입력할 수 있으므로, 입력창을 처음 누를 때 나머지 글자의 글꼴 조각 목록(fonts.css)을 받습니다. type.css보다 앞에 넣어, 겹치는 글자는 type.css를 그대로 사용합니다. */
  window.addEventListener('load', function () {
    setTimeout(function () {
      var own = HG.$('#type'), more; if (!own || HG.$('#type-more')) return;
      more = document.createElement('link'); more.id = 'type-more'; more.rel = 'stylesheet'; more.href = HG.B + '/assets/type-more.css'; own.parentNode.insertBefore(more, own.nextSibling);
    }, 300);
  });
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
     질문(/q/과목--지역/): 이번 주에 재지 않은 질문. 질문 전부와 그 지역으로 잇는다 */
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
        lost.textContent = '찾으시는 학원(‘' + gone.slice(0, -hit.length - 1).replace(/-/g, ' ') + '’)은 이번 주(' + HG.day(HG.WEEK) + ' 주 측정) AI 답변에 나오지 않았습니다. AI 답변은 매주 바뀌기 때문에 지난주에 추천된 학원이 이번 주에는 나오지 않을 수 있습니다.';
        lead('<a class="btn pri" href="' + HG.B + '/r/' + hit + '/">' + HG.esc(regs[hit]) + ' 추천 학원 보기</a>');
      } else if (sid) {
        HG.getJSON(HG.B + '/data/schools.json').then(function (d) {
          var me = d.schools.filter(function (s) { return s[0] === sid; })[0]; if (!me) return;      /* [번호, 이름, 시군구, 위도, 경도, 학원 수] */
          lost.textContent = '이번 주(' + HG.day(HG.WEEK) + ' 주 측정)에는 ' + me[1] + '에서 걸어서 1.2km 이내에 위치가 확인된 AI 추천 학원이 없습니다. AI 답변은 매주 바뀌기 때문에 지난주에 있던 학교 페이지가 이번 주에는 없을 수 있습니다.';
          var kx = 111320 * Math.cos(me[3] * Math.PI / 180);
          var near = d.schools.filter(function (s) { return s[5]; }).map(function (s) { return { s: s, d: Math.hypot((s[4] - me[4]) * kx, (s[3] - me[3]) * 110540) }; })
            .filter(function (x) { return x.d <= 10000; }).sort(function (a, b) { return a.d - b.d; }).slice(0, 3);
          if (near.length) lead(near.map(function (x, i) {
            return '<a class="btn' + (i ? '' : ' pri') + '" href="' + HG.B + '/s/' + x.s[0] + '/">' + HG.esc(x.s[1]) + ' · ' + (x.d >= 1000 ? (x.d / 1000).toFixed(1) + 'km' : Math.round(x.d) + 'm') + ' · ' + x.s[5] + '곳</a>';
          }).join(' '));
        }).catch(function () {});
      } else if (asked) {
        var rg = asked.split('--')[1];
        lost.textContent = '이번 주(' + HG.day(HG.WEEK) + ' 주 측정)에는 GenRank.com이 이 질문을 측정하지 않았거나 주소가 바뀌었습니다.';
        lead('<a class="btn pri" href="' + HG.B + '/q/">AI에게 한 질문 모두 보기</a>' + (regs[rg] ? ' <a class="btn" href="' + HG.B + '/r/' + rg + '/">' + HG.esc(regs[rg]) + ' 추천 학원 보기</a>' : ''));
      }
    } catch (e) {}
  }
  /* 오래된 측정 주 안내: 주간 갱신이 9일 넘게 반영되지 않은 경우 */
  var el = HG.$('#stale');
  if (el && HG.WEEK) {
    var days = (Date.now() - new Date(HG.WEEK + 'T00:00:00+09:00').getTime()) / 864e5;
    if (days > 9.5) { el.hidden = false; el.textContent = NOTE.stale(HG.WEEK); }
  }
})();

/* ‘지역으로 찾기’에서 가리킨 지역의 이름과 숫자를 옆에 표시. ‘계산 방법’의 목차에서는 지금 읽는 항목을 굵게 표시 */
(function () {
  'use strict';
  var HG = window.HG, bk = HG.$('.blocks'), bn = HG.$('.b-now'), toc = HG.$$('.toc a');
  if (bk && bn) ['mouseover', 'focusin'].forEach(function (ev) {
    bk.addEventListener(ev, function (e) {
      var a = e.target.closest('a'), v = a && a.dataset.v.split('|'), was = HG.$('.on', bk); if (!v) return;
      if (was) was.classList.remove('on'); a.classList.add('on');
      bn.innerHTML = '<b>' + HG.esc(a.textContent.trim()) + '</b>위치가 확인된 AI 추천 학원 ' + (+v[0]) + '곳 중 <span class="nb">' + HG.esc(v[1]) + '%는</span> 학원 앞에 사고 위험 상위 3% 지점이 있습니다. 같은 지역 학원 전체는 <span class="nb">' + HG.esc(v[2]) + '%입니다.</span>';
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

/* ===== 2. 학교 검색과 상태 안내 (첫 화면) ===== */
/* 검색창 하나로 학교 이름, AI가 추천한 학원 이름, AI에게 한 질문(“일산 미술학원”), 지역과 과목 이름을 찾고, AI에게 받은 답변도 통째로 붙여넣을 수 있음.
   내 위치에서 가까운 학교를 찾고, 다시 방문하면 저장한 학교에 새로 추천된 학원과 지난번에 함께 걸은 길을 먼저 표시.
   안내하는 상황: 불러오는 중, 지연(3.5초), 실패(다시 시도 버튼), 일치하는 학교나 학원 없음,
   걸어갈 수 있는 학원 없음(추천 학원이 있는 가까운 학교 표시), 위치 권한 거부, 5km 이내에 학교 없음(지역 목록으로 연결) */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, esc = HG.esc, B = HG.B, NOTE = HG.NOTE;
  var q = $('#q'); if (!q) return;
  $('.wipe').addEventListener('click', function () { q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true })); q.focus(); });      /* 입력한 내용 지우기 */
  var state = $('#findState'), hits = $('#hits'), DATA = null, loading = null, placesP = null, enter = false;
  var HINT = state.textContent;      /* 처음 안내 문구는 HTML에 있는 그대로 사용(site/templates/home.html) */
  /* 좁은 화면에서는 ‘내 위치’ 버튼 때문에 예시 문구가 잘리므로 학교 이름 하나만 표시 */
  var fit = function () { if (q.clientWidth) q.placeholder = q.clientWidth < 250 ? '예: 둔산초' : '예: 둔산초, 일산 미술학원'; };
  fit(); window.addEventListener('resize', fit);
  var norm = function (s) { return s.replace(/\s+/g, '').replace(/초등학교$/, '초').toLowerCase(); };
  /* 입력하는 중인 글자: “둔산초등학교”를 입력하는 동안 지나가는 “둔사”, “둔산ㅊ”, “둔산초등”과 “오마초”의 “오맟”에서도 결과가 사라지지 않도록, 글자를 자음과 모음으로 풀어 글자의 경계(.)와 관계없이 비교 */
  var CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ', JUNG = 'ㅏ,ㅐ,ㅑ,ㅒ,ㅓ,ㅔ,ㅕ,ㅖ,ㅗ,ㅗㅏ,ㅗㅐ,ㅗㅣ,ㅛ,ㅜ,ㅜㅓ,ㅜㅔ,ㅜㅣ,ㅠ,ㅡ,ㅡㅣ,ㅣ'.split(','), JONG = ',ㄱ,ㄲ,ㄱㅅ,ㄴ,ㄴㅈ,ㄴㅎ,ㄷ,ㄹ,ㄹㄱ,ㄹㅁ,ㄹㅂ,ㄹㅅ,ㄹㅌ,ㄹㅍ,ㄹㅎ,ㅁ,ㅂ,ㅂㅅ,ㅅ,ㅆ,ㅇ,ㅈ,ㅊ,ㅋ,ㅌ,ㅍ,ㅎ'.split(',');
  var spell = function (s, mark) { return s.split('').map(function (c) { var n = c.charCodeAt(0) - 0xAC00; return mark + (n >= 0 && n < 11172 ? CHO[n / 588 | 0] + JUNG[n % 588 / 28 | 0] + JONG[n % 28] : c); }).join(''); };
  var half = function (v) { var re = new RegExp('\\.' + spell(v, '').split('').map(function (c) { return c.replace(/[^0-9a-zㄱ-ㅣ]/, '\\$&'); }).join('\\.?')); return function (x) { return re.test(x.j || (x.j = spell(x.full || x.k, '.'))); }; };
  /* 학원 이름과 붙여넣은 글을 비교할 때는 띄어쓰기, 괄호, 점을 제외 */
  var flat = function (s) { return s.replace(/[\s·\-()（）\[\]'’‘“”".,:*#]/g, '').toLowerCase(); };
  var COMMON = /^(미술|수학|영어|음악|피아노|태권도|어)?(학원|교습소|도장|체육관)?$/;      /* 과목 단어로만 된 이름은 다른 단어와 혼동되므로 붙여넣은 글에서는 찾지 않음 */
  var wa = function (w) { var c = w.trim().slice(-1); return c >= '가' && c <= '힣' ? ((c.charCodeAt(0) - 0xAC00) % 28 ? '과' : '와') : '와(과)'; };      /* 받침에 맞는 조사 */
  var far = function (d) { return d >= 1000 ? (d / 1000).toFixed(1) + 'km' : Math.round(d) + 'm'; };
  function say(text, err) { state.className = err ? 'state err' : 'state'; state.textContent = text; }

  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (loading) return loading;
    /* 불러오는 중, 지연(3.5초), 실패(다시 시도)는 HG.told가 검색창 아래에 안내 */
    loading = HG.told(B + '/data/schools.json', state, { wait: NOTE.wait, slow: NOTE.slow, fail: NOTE.fail, more: '<a class="btn" href="' + B + '/r/">지역 목록에서 찾기</a>' }, run, 'retry').then(function (d) {
      DATA = d.schools.map(function (s) {
        var full = flat(s[1]), core = full.replace(/^(서울|부산|대구|인천|광주|대전|울산|세종)/, '');      /* 글에서는 ‘대전둔산초등학교’를 ‘둔산초등학교’로 쓰는 경우가 많음 */
        return { id: s[0], name: s[1], where: s[2], lat: s[3], lon: s[4], n: s[5], k: norm(s[1]), full: full, core: core !== full && core.length >= 5 ? core : '' };
      });
      return DATA;
    }, function (e) { loading = null; throw e; });
    return loading;
  }
  /* 학교 이름 외에 검색할 수 있는 항목: AI가 추천한 학원 이름, AI에게 한 질문, 지역, 과목.
     학교 목록과 따로 받으므로 실패해도 학교 검색은 가능하고, 다음에 입력할 때 다시 받음 */
  function loadPlaces() {
    if (!placesP) placesP = HG.getJSON(B + '/data/places.json').then(function (d) {
      var stem = function (w) { return flat(w).replace(/(학원|장)$/, ''); }, key = function (w) { return flat(w).replace(/(.{2,})[구시군]$/, '$1'); };
      return {
        places: d.places.map(function (p) {
          /* core: ‘창조의아침미술학원 일산캠퍼스’ → ‘창조의아침미술학원’(AI 답변에서는 지점 이름이 다르게 나오는 경우가 많음). rk: 지역 이름의 마지막 단어, ‘경기 일산’ → ‘일산’ */
          var core = flat(p[0].replace(/[（(].*$/, '').replace(/\s+\S*(캠퍼스|브랜치|지점|분원|센터|점|관)$/, ''));
          return { name: p[0], url: B + '/e/' + encodeURIComponent(p[1]) + '/', where: p[2], leaf: p[3], ai: p[4], pid: p[5], k: flat(p[0]), core: core, rk: key(p[2].split(' ').pop()) };
        }),
        /* GenRank.com이 AI에게 한 질문: “일산 미술학원 추천해 줘” → 지역 ‘일산’ + 과목 ‘미술’(음악학원은 ‘피아노’로 질문) */
        qs: (d.qs || []).map(function (q) {
          var w = q[1].split(' '), kind = w.pop();
          return { url: B + '/q/' + q[0] + '/', name: '“' + q[1] + ' 추천해 줘”', tag: 'AI에게 한 질문', right: '학원 ' + q[2] + '곳', label: q[3], kind: kind, rk: key(w.join('')), stems: [stem(kind)].concat(kind === '피아노학원' ? ['음악'] : []) };
        }),
        regions: (d.regions || []).map(function (g) { return { url: B + '/r/' + g[0] + '/', name: g[1], tag: '지역', right: '학교 ' + g[2] + '곳', k: flat(g[1]), at: g[3] || [] }; }),      /* at: 그 지역 학교들의 시·군·구 주소 */
        leaves: (d.leaves || []).map(function (l) { return { url: B + '/c/' + l[0] + '/', name: l[1], tag: '과목', right: 'AI 추천 학원 ' + l[2] + '곳', keys: [l[1]].concat(l[3] || []).map(flat) }; })
      };
    }).catch(function () { placesP = null; return { places: [], qs: [], regions: [], leaves: [] }; });
    return placesP;
  }
  function around(la, lo) {          /* 현재 위치에서 가까운 순서(거리 d, m) */
    var kx = 111320 * Math.cos(la * Math.PI / 180);
    return DATA.map(function (s) { return Object.assign({}, s, { d: Math.hypot((s.lon - lo) * kx, (s.lat - la) * 110540) }); })
      .sort(function (a, b) { return a.d - b.d; });
  }
  function row(s) {
    if (s.tag) return '<li><a href="' + s.url + '"><span><b>' + esc(s.name) + '</b> <small>' + s.tag + '</small></span><small>' + s.right + '</small></a></li>';      /* 질문, 지역, 과목 */
    if (s.url) return '<li><a href="' + s.url + '"><span><b>' + esc(s.name) + '</b> <small>학원 · ' + esc(s.where) + ' · ' + esc(s.leaf) + '</small></span><small>AI ' + s.ai + '개가 추천</small></a></li>';
    var href = s.n ? B + '/s/' + s.id + '/' : '#';
    return '<li><a href="' + href + '"' + (s.n ? '' : ' data-empty="' + esc(s.id) + '"') + '><span><b>' + esc(s.name) + '</b> <small>' + esc(s.where) + (s.d ? ' · ' + far(s.d) : '') + '</small></span><small>' + (s.n ? 'AI 추천 학원 ' + s.n + '곳' : '가까운 추천 학원 없음') + '</small></a></li>';
  }
  function show(list, note) { hits.innerHTML = list.map(row).join(''); say(note); }

  /* 붙여넣은 AI 답변을 가는 길 기준으로 정리.
     답변에서 찾은 학원마다 경로 데이터(data/p/…json)를 읽어, 걸어갈 수 있는 초등학교를 모음.
     저장한 학교가 있으면 그 학교부터, 없으면 걸어갈 수 있는 학원이 가장 많은 학교부터 표시하고, 다른 학교는 눌러서 선택.
     정렬 기준: 최단경로의 사고 위험 구간이 짧은 순서, 같으면 거리가 짧은 순서. AI가 추천한 순서가 아니라 이 사이트에서 계산한 순서임을 표시.
     안내하는 상황: 불러오는 중, 경로를 받지 못함(다시 시도), 걸어갈 수 있는 초등학교 없음 */
  var orderBox = $('#order'), orderSeq = 0, orderFor = '', orderSchool = '';      /* orderSchool: 예시 답변을 눌렀을 때 먼저 선택할 학교(첫 화면 예시 경로의 학교) */
  function lane(r, longest) {      /* 최단경로의 막대: 학교 페이지의 목록과 같은 모양(site/compare.py의 lanes). r.x 신호등 없는 횡단보도, r.b 확인이 필요한 큰길의 자리 */
    var line = r.short, kx = 111320 * Math.cos(line[0][1] * Math.PI / 180), runs = [], all = 0, at = function (m) { return ' style="left:' + (100 * Math.min(1, m / (all || 1))).toFixed(1) + '%"></u>'; };
    for (var i = 1; i < line.length; i++) {
      var d = Math.hypot((line[i][0] - line[i - 1][0]) * kx, (line[i][1] - line[i - 1][1]) * 110540), lv = Math.max(line[i][2], line[i - 1][2]); all += d;
      if (runs.length && runs[runs.length - 1][0] === lv) runs[runs.length - 1][1] += d; else runs.push([lv, d]);
    }
    return '<span class="bar" style="--w:' + (100 * Math.min(1, r.m[0].len / Math.max(1, longest))).toFixed(1) + '%" aria-hidden="true">' +
      runs.map(function (q) { return '<i' + (q[0] > 1 ? ' class="l' + q[0] + '"' : '') + ' style="flex-grow:' + Math.max(1, Math.round(q[1])) + '"></i>'; }).join('') +
      ((r.x || [])[0] || []).filter(function (x) { return !x[2]; }).map(function (x) { return '<u' + at(x[0] + x[1] / 2); }).join('') +
      ((r.b || [])[0] || []).map(function (x) { return '<u class="b"' + at((x[0] + x[1]) / 2); }).join('') + '</span>';
  }
  function order(list) {
    if (!orderBox) return;
    var key = list.map(function (p) { return p.pid; }).join(',');
    if (!list.length) { orderSeq++; orderFor = ''; orderBox.hidden = true; orderBox.innerHTML = ''; return; }
    if (key === orderFor) return;            /* 같은 학원이면 다시 받지 않음(글자를 더 입력해도 목록이 깜빡이지 않음) */
    var seq = ++orderSeq; orderFor = key;
    orderBox.hidden = false;
    orderBox.innerHTML = '<p class="state">학원까지 가는 길을 불러오는 중입니다…</p>';
    Promise.all(list.map(function (p) {
      return HG.getJSON(B + '/data/p/' + p.pid + '.json').then(function (d) { return { p: p, d: d }; }, function () { return { p: p, d: null }; });
    })).then(function (got) {
      if (seq !== orderSeq) return;          /* 그동안 입력한 글이 바뀌었으면 결과를 버림 */
      var lost = got.filter(function (g) { return !g.d; }).length;
      if (lost === got.length) {
        orderFor = '';
        orderBox.innerHTML = '<p class="state err">학원까지 가는 길을 불러오지 못했습니다. 인터넷 연결을 확인하거나, 아래 목록에서 학원을 선택해 주세요.<span class="act"><button type="button" class="btn" id="orderRetry">다시 시도</button></span></p>';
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
        orderBox.innerHTML = '<p class="state">답변에 나온 학원 ' + got.length + '곳은 걸어서 1.2km 이내에 초등학교가 없거나 보행로를 찾지 못했습니다. 아래 목록에서 학원을 누르면 학원 앞 위험도를 볼 수 있습니다.</p>';
        return;
      }
      var sv = HG.store('hg.school'), sum = function (id) { return S[id].items.reduce(function (t, x) { return t + x.m.len; }, 0); };
      ids.sort(function (a, b) { return S[b].items.length - S[a].items.length || sum(a) - sum(b); });      /* 걸어갈 수 있는 학원이 많은 학교부터, 같으면 거리가 짧은 학교부터 */
      var pick = S[orderSchool] ? orderSchool : sv && S[sv.id] ? sv.id : ids[0];
      if (ids.indexOf(pick) > 4) { ids.splice(ids.indexOf(pick), 1); ids.unshift(pick); }
      function draw() {
        var it = S[pick].items.slice().sort(function (x, y) { return x.m.l3 - y.m.l3 || x.m.len - y.m.len; });
        var longest = Math.max.apply(null, it.map(function (x) { return x.m.len; }));
        var here = {}; it.forEach(function (x) { here[x.p.pid] = 1; });
        var out = got.filter(function (g) { return !here[g.p.pid]; });
        orderBox.innerHTML =
          '<p class="oh"><b>답변에 나온 학원 ' + got.length + (it.length > 1 ? '곳을 위험 구간이 짧은 순서로 정리했습니다' : '곳까지 가는 길입니다') + '</b></p>' +
          '<p class="regs" role="group" aria-label="출발할 학교 선택"><b>출발할 학교를 선택하세요</b>' + ids.slice(0, 5).map(function (id) {
            return '<button type="button" data-sid="' + id + '" aria-pressed="' + (id === pick) + '"' + (id === pick ? ' class="on"' : '') + '>' + esc(S[id].name.replace(/초등학교$/, '초')) + ' <small>' + S[id].items.length + '곳</small></button>';
          }).join('') + '</p>' +
          '<ol class="hits ord">' + it.map(function (x, i) {
            var m = x.m;
            return '<li><a href="' + x.p.url + '#s-' + pick + '"><b>' + (i + 1) + '. ' + esc(x.p.name) + '</b>' + lane(x.r, longest) + '<em' + (x.r.m[1] ? '' : ' class="no"') + '>' + esc(x.r.v) + '</em>' +
              '<small><span class="nb">최단경로 ' + m.min + '분 · ' + HG.n(m.len) + 'm</span> · <span class="nb">사고 위험 구간 ' + (m.l3 ? '<b>' + m.l3 + 'm</b>' : '없음') + '</span> · <span class="nb">횡단보도 ' + m.cross + '곳' + (m.unsig ? '(신호등 없는 곳 ' + m.unsig + '곳)' : '') + '</span>' + (x.r.round ? ' · 지도상 멀리 돌아가는 경로' : '') + '</small></a></li>';
          }).join('') + out.map(function (g) {
            return '<li class="off"><a href="' + g.p.url + '"><b>' + esc(g.p.name) + '</b><small>' + (g.d ? esc(S[pick].name) + ' 정문에서 1.2km가 넘습니다' : '경로를 불러오지 못했습니다') + '</small></a></li>';
          }).join('') + '</ol>' +
          '<p class="src">' + esc(S[pick].name) + ' 정문에서 걸어갈 때 사고 위험 구간이 짧은 순서입니다. AI가 추천한 순서가 아니라 이 사이트에서 계산한 순서입니다. 출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · ' + HG.WEEK.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$1년 $2월 $3일') + ' 주 측정에 나온 학원만 검색됩니다. 입력한 글은 외부로 전송되지 않습니다.</p>';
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
      /* 입력한 글이 12자 이상이면 AI 답변을 붙여넣은 것으로 보고, 글에 나온 학교와 학원 이름을 찾음 */
      var X = r[1], f = flat(raw), pasted = f.length >= 12, inText = 0, where = '', top = [], byWord = false;
      /* 띄어 쓴 단어마다 학교 이름(k)과 지역(w, at)으로 비교. ‘도담초에서’와 ‘도담초등학교’는 ‘도담초’로, ‘노원구’는 ‘노원’으로, ‘상계동’은 ‘상계’로도 비교 */
      var toks = raw.trim().split(/\s+/).map(flat).filter(function (t) { return t.length >= 2; }).map(function (t) {
        var c = /^(.{2,}?초)(등학교)?(에서|에|의|은|는|이|가|로|까지|부터|앞|옆|근처|정문)?$/.exec(t), w = t.replace(/(.{2,})[구시군]$/, '$1');
        return { t: t, k: c ? c[1] : t, school: !!c, dong: /..동$/.test(t) ? t.slice(0, -1) : '', w: w,
                 at: [].concat.apply([], X.regions.filter(function (g) { return g.k.indexOf(w) >= 0; }).map(function (g) { return g.at; })) };
      });
      var named = toks.some(function (t) { return t.school; });
      var isName = function (s, t) { return s.k.indexOf(t.k) >= 0 || (!!t.dong && s.k.indexOf(t.dong) >= 0); };
      var isPlace = function (s, t) { return s.where.indexOf(t.w) >= 0 || t.at.some(function (w) { return s.where.indexOf(w) === 0; }); };
      /* 이름과 지역이 많이 맞는 학교부터: “송도 해송초”를 입력하면 이름이 같은 부산 해송초보다 인천 송도의 해송초를 먼저 표시 */
      var fits = function (s) { return toks.reduce(function (n, t) { return n + isName(s, t) + isPlace(s, t); }, 0); };
      var byName = function (a, b) { return fits(b) - fits(a) || (b.n > 0) - (a.n > 0) || a.name.length - b.name.length; };
      var m = r[0].filter(function (s) { return s.k.indexOf(v) >= 0 || (pasted && (f.indexOf(s.full) >= 0 || (s.core && f.indexOf(s.core) >= 0))); }).sort(byName);
      var a = f.length < 2 ? [] : X.places.filter(function (p) {
        p.here = pasted && f.indexOf(p.rk) >= 0;                           /* 붙여넣은 글에 학원의 지역 이름이 있는지 확인 */
        if (p.k.indexOf(f) >= 0) return true;
        if (!pasted || COMMON.test(p.core)) return false;
        if ((p.k.length >= 4 && f.indexOf(p.k) >= 0) || (p.here && p.core.length >= 4 && f.indexOf(p.core) >= 0)) { inText++; return true; }
        return false;
      });
      /* 붙여넣은 글에 지역 이름이 있으면 그 지역 학원만 남김(이름이 같은 다른 지역 지점 제외) */
      if (inText && a.some(function (p) { return p.here; })) {
        a = a.filter(function (p) { return p.here; }); inText = a.length;
        if (a.every(function (p) { return p.rk === a[0].rk; })) where = a[0].rk + ' ';
      }
      a.sort(function (x, y) { return y.ai - x.ai || x.name.length - y.name.length; });
      if (f.length >= 2) {
        /* AI에게 한 질문: 지역과 과목이 함께 있으면(“일산 미술학원 추천해 줘”) 그 질문의 페이지. ‘부산 해운대 미술학원’은 더 좁은 지역(해운대)의 질문만 표시 */
        var asked = X.qs.filter(function (x) { return f.indexOf(x.rk) >= 0 && x.stems.some(function (t) { return f.indexOf(t) >= 0; }); });
        top = asked.filter(function (x) { return !asked.some(function (y) { return y !== x && y.kind === x.kind && y.label !== x.label && (' ' + y.label + ' ').indexOf(' ' + x.label + ' ') >= 0; }); }).slice(0, 2);
        var each = toks.map(function (t) { return t.w; });
        if (!pasted && !top.length && !(a.length && each.length > 1)) {     /* 질문이 아니면 단어별로 지역과 과목 이름을 비교(“제주 태권도”, “강남”). 여러 단어가 학원 이름 하나와 일치하면(“아임파인아트 미술”) 비교하지 않음 */
          var regs = X.regions.filter(function (g) { return each.some(function (t) { return g.k.indexOf(t) >= 0; }); });
          top = (regs.length > 2 ? [{ url: B + '/r/', name: toks.filter(function (t) { return t.at.length; }).map(function (t) { return t.t; }).join(' ') + ' 지역 ' + regs.length + '곳', tag: '지역 목록', right: '목록에서 선택' }] : regs)
            .concat(X.leaves.filter(function (l) { return each.some(function (t) { return l.keys.some(function (k) { return k.indexOf(t) === 0; }); }); }));
        }
      }
      byWord = named && toks.length > 1 && m.length > 0;
      if (!m.length && !a.length && (pasted || toks.length > 1)) {      /* “둔산초 미술학원”처럼 여러 단어를 입력하면 단어별로 학교 이름과 비교. ‘○○초’가 있으면 그 단어만, 없으면 긴 글이나 지역, 질문이 아닐 때 모든 단어를 비교 */
        var words = toks.filter(function (t) { return named ? t.school : !(pasted || top.length); });
        m = r[0].filter(function (s) { return words.some(function (t) { return s.k.indexOf(t.k) >= 0; }); }).sort(byName); byWord = m.length > 0;
      }
      if (!m.length && !pasted && !top.some(function (t) { return t.stems || t.tag === '과목'; })) {      /* “노원 상계”, “일산 오마”, “대치동”: 지역과 학교 이름의 일부나 동 이름을 입력하면, 단어가 모두 맞는 학교 */
        var part = toks.filter(function (t) { return !t.at.length; });
        if (part.length && (toks.length > part.length || part.some(function (t) { return t.dong; })))
          m = r[0].filter(function (s) { return part.some(function (t) { return isName(s, t); }) && toks.every(function (t) { return isName(s, t) || isPlace(s, t); }); }).sort(byName);
        byWord = m.length > 0;
      }
      if (!m.length && !a.length && !top.length && !pasted && toks.length) {      /* 마지막 단어를 아직 입력하는 중일 때: 앞의 단어는 모두 맞고, 마지막 단어는 입력한 데까지 맞는 학교와 학원 */
        var rest = toks.slice(), typing = rest.pop(), nameTo = half(norm(typing.k)), placeTo = half(typing.t);
        m = r[0].filter(function (s) { return nameTo(s) && rest.every(function (t) { return isName(s, t) || isPlace(s, t); }); }).sort(byName);
        a = X.places.filter(function (p) { return placeTo(p) && rest.every(function (t) { return p.k.indexOf(t.t) >= 0 || flat(p.where).indexOf(t.w) >= 0; }); }).sort(function (x, y) { return y.ai - x.ai || x.name.length - y.name.length; });
      }
      if (!m.length && !a.length && !top.length) {
        hits.innerHTML = ''; order([]);
        say(pasted ? NOTE.nonePasted : NOTE.none(raw, wa(raw)));      /* 빈 결과 */
        return;
      }
      var room = 8 - top.length, ms = m.slice(0, room - Math.min(a.length, inText ? 6 : 3)), ps = a.slice(0, room - ms.length), cut = ms.length < m.length || ps.length < a.length;
      var parts = [], nq = top.filter(function (t) { return t.stems; }).length, only = inText && (a.length || m.length);      /* 붙여넣은 답변에서는 학원과 학교 수만 안내 */
      if (nq && !only) parts.push('AI에게 한 질문 ' + nq + '개');
      var nl = top.filter(function (t) { return t.tag === '과목'; }).length, ng = top.length - nq - nl;
      if (ng && !only) parts.push('지역 ' + ng + '곳');
      if (nl && !only) parts.push('과목 ' + nl + '개');
      if (a.length && inText) parts.push(where + '학원 ' + a.length + '곳');
      if (m.length) parts.push('학교 ' + m.length + '곳');
      if (a.length && !inText) parts.push('학원 ' + a.length + '곳');
      var found = parts.join(', ');
      var kinds = byWord ? top.filter(function (t) { return !t.stems; }) : [];      /* “둔산초 미술학원”, “송도 해송초”: 학교 먼저, 과목과 지역은 그다음 */
      show(top.filter(function (t) { return kinds.indexOf(t) < 0; }).concat(inText ? ps.concat(ms) : ms.concat(kinds, ps)),      /* 붙여넣은 답변에서는 학원 먼저 */
        (parts.length === 1 && m.length && cut ? '학교 ' + m.length + '곳 중 ' + ms.length + '곳을 보여 드립니다.' : (inText ? '입력한 글에서 ' : '') + found + (/개$/.test(found) ? '를' : '을') + ' 찾았습니다.' + (cut ? ' 그중 ' + ((only ? 0 : top.length) + ms.length + ps.length) + '개를 보여 드립니다.' : '')) +
        (cut && !inText ? ' 이름을 더 자세히 입력해 보세요.' : ''));
      order(inText ? a.slice(0, 8) : []);      /* 붙여넣은 답변의 학원을 위험 구간 순서로 정리 */
      if (enter) { enter = false; open1(); }
    }).catch(function () {});
  }
  q.addEventListener('input', function () { orderSchool = ''; enter = false; run(); });
  /* 엔터: 결과가 하나면 바로 열고, 여러 개면 첫 결과로 초점을 옮김(한 번 더 누르면 열림). 아직 받는 중이면 결과가 나온 뒤에 실행.
     한글을 조합하는 중에 누른 엔터는 조합이 끝난 뒤에 처리. 위아래 화살표로 결과 사이를 이동 */
  function open1() { var a = HG.$$('a', hits); if (a.length === 1) a[0].click(); else if (a.length) a[0].focus(); return a.length; }
  function press() { if (!open1()) enter = norm(q.value).length >= 2; }
  q.addEventListener('keydown', function (e) {
    if (e.code === 'Enter' || e.code === 'NumpadEnter' || e.key === 'Enter') {
      if (e.isComposing) q.addEventListener('compositionend', function () { setTimeout(function () { if (document.activeElement === q) press(); }, 40); }, { once: true }); else { e.preventDefault(); press(); }
    } else if (e.key === 'ArrowDown' && !e.isComposing && hits.children.length) { e.preventDefault(); $('a', hits).focus(); }
  });
  hits.addEventListener('keydown', function (e) {
    var a = HG.$$('a', hits), i = a.indexOf(document.activeElement); if (i < 0 || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
    e.preventDefault(); (e.key === 'ArrowDown' ? a[Math.min(a.length - 1, i + 1)] : i ? a[i - 1] : q).focus();
  });
  /* ‘예시 답변으로 체험하기’: 이번 주 AI가 추천한 학원 이름으로 만든 문장을 검색창에 넣어 바로 결과를 보여 줌 */
  var sample = $('#sample');
  if (sample) sample.addEventListener('click', function () {
    orderSchool = sample.dataset.school || ''; orderFor = '';
    q.value = sample.dataset.text; run();
    $('#find').scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  });
  /* ‘복사한 AI 답변 붙여넣기’: AI 앱에서 복사한 답변을 버튼 한 번으로 입력. 읽은 글은 기기 안에서만 비교함.
     클립보드 읽기를 지원하지 않는 브라우저에서는 버튼을 숨기고, 허용하지 않았거나 복사한 글이 없으면 안내 */
  var pasteBtn = $('#paste');
  if (pasteBtn) {
    if (!navigator.clipboard || !navigator.clipboard.readText) pasteBtn.hidden = true;
    else pasteBtn.addEventListener('click', function () {
      navigator.clipboard.readText().then(function (t) {
        t = (t || '').replace(/\s+/g, ' ').trim();
        if (t.length < 2) { hits.innerHTML = ''; order([]); say('복사한 내용이 없습니다. AI의 답변을 복사한 뒤 다시 눌러 주세요.'); return; }
        orderSchool = ''; q.value = t.slice(0, 4000); run();
        $('#find').scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }, function () {
        say('붙여넣기가 허용되지 않았습니다. 입력창을 길게 눌러 붙여넣어 주세요.', true); q.focus();
      });
    });
  }
  q.addEventListener('focus', function () { load().catch(function () {}); loadPlaces(); }, { once: true });
  /* 걸어갈 수 있는 학원이 없는 학교를 누르면 추천 학원이 있는 가까운 학교를 표시 */
  hits.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-empty]'); if (!a || !DATA) return;
    e.preventDefault();
    var me = DATA.filter(function (s) { return s.id === a.dataset.empty; })[0]; if (!me) return;
    var near = around(me.lat, me.lon).filter(function (s) { return s.n && s.d <= 10000; }).slice(0, 4);
    var why = me.name + ': ' + NOTE.bare;
    if (near.length) { show(near, why + '추천 학원이 있는 가까운 학교 ' + near.length + '곳입니다.'); return; }
    hits.innerHTML = ''; state.className = 'state';
    state.innerHTML = esc(why) + '10km 이내에도 추천 학원이 있는 학교가 없습니다. <a href="' + B + '/r/">지역 목록</a>에서 찾아보세요.';
  });

  /* 내 위치에서 가까운 학교(좌표는 외부로 전송하지 않음) */
  $('#near').addEventListener('click', function () {
    if (!navigator.geolocation) { say('이 브라우저에서는 위치를 사용할 수 없습니다. 학교 이름으로 검색해 주세요.', true); return; }
    say('위치를 확인하는 중입니다…');
    navigator.geolocation.getCurrentPosition(function (pos) {
      load().then(function () {
        var all = around(pos.coords.latitude, pos.coords.longitude);
        var m = all.filter(function (s) { return s.n && s.d <= 5000; }).slice(0, 5);
        if (!m.length) {
          hits.innerHTML = ''; state.className = 'state';
          state.innerHTML = NOTE.far + '<a href="' + B + '/r/">지역 목록</a>에서 찾아보세요.';
          return;
        }
        if (!all[0].n) m = [all[0]].concat(m.slice(0, 4));      /* 가장 가까운 학교에 추천 학원이 없으면 그 사실도 함께 표시 */
        show(m, '가까운 초등학교 ' + m.length + '곳입니다. 위치 정보는 이 기기에서만 사용했습니다.');
      }).catch(function () {});
    }, function () { say(NOTE.where, true); }, { timeout: 8000 });
  });

  /* 첫 화면의 ‘학교 저장하기’: 학교 페이지의 저장하기(4)와 같은 내용을 저장. 다시 누르면 저장을 취소 */
  (function () {
    var keep = $('[data-keep]'); if (!keep) return;
    var label = keep.innerHTML, kept = function () { var s = HG.store('hg.school'); return s && s.id === keep.dataset.keep; };
    var paint = function () { var on = kept(); keep.classList.toggle('done', !!on); keep.setAttribute('aria-pressed', String(!!on)); keep.innerHTML = on ? HG.icon('check') + '저장했습니다' : label; }; paint();
    keep.addEventListener('click', function () {
      if (kept()) { try { localStorage.removeItem('hg.school'); } catch (e) {} return paint(); }
      HG.getJSON(B + '/data/s/' + keep.dataset.keep + '.json').then(function (d) {
        var names = {}; d.places.forEach(function (p) { names[p[0]] = p[1]; }); HG.store('hg.school', { id: keep.dataset.keep, name: d.name, week: d.week, pids: Object.keys(names), names: names }); paint(); if (!kept()) keep.textContent = '이 브라우저에서는 저장할 수 없습니다';
      }, function () { keep.textContent = '저장하지 못했습니다. 다시 눌러 주세요'; });
    });
  })();

  /* 다시 방문한 사용자: 서비스 설명 바로 아래(학교 검색보다 위)에 저장한 학교의 이번 주 변화와 지난번에 함께 걸은 길을 표시.
     화면이 밀리지 않도록 <head>의 짧은 스크립트가 html.back으로 자리를 미리 확보 */
  var sv = HG.store('hg.school'), lastWalk = HG.store('hg.last'), box = $('#saved');
  if (box && (sv || lastWalk)) {
    var html = '';
    if (sv) html += '<b>저장한 학교: <a href="' + B + '/s/' + sv.id + '/">' + esc(sv.name) + '</a></b><p class="state" id="svState">이번 주 추천 학원과 비교하는 중입니다…</p>' +
      '<p class="act"><a class="btn pri" href="' + B + '/s/' + sv.id + '/">이번 주 학원 보기</a><a class="btn" href="' + B + '/s/' + sv.id + '/next.ics">캘린더에 추가</a></p>';
    if (lastWalk && lastWalk.p) html += '<p class="last">지난번에 함께 걸은 길: <a href="' + B + '/go/?p=' + encodeURIComponent(lastWalk.p) + '&amp;s=' + encodeURIComponent(lastWalk.s) + '">' +
      esc(lastWalk.from) + ' 정문에서 ' + esc(lastWalk.to) + '까지 다시 걷기</a></p>';
    box.innerHTML = html;
    if (sv) HG.getJSON(B + '/data/s/' + sv.id + '.json').then(function (d) {
      var had = HG.had(sv), fresh = d.places.filter(function (p) { return !had(p[0], p[1]); });
      $('#svState').textContent = d.week === sv.week ? '아직 새 측정 결과가 나오지 않았습니다(현재 ' + HG.day(sv.week) + ' 주 측정). 새 결과가 나오면 새로 추천된 학원을 여기에서 알려 드립니다. 현재 걸어갈 수 있는 추천 학원은 ' + d.places.length + '곳입니다.'
        : (fresh.length ? '저장한 뒤 새로 추천된 학원 ' + fresh.length + '곳: ' + fresh.slice(0, 4).map(function (p) { return p[1]; }).join(', ') + (fresh.length > 4 ? ' 외' : '') : '저장한 뒤 새로 추천된 학원이 없습니다. 현재 걸어갈 수 있는 추천 학원은 ' + d.places.length + '곳입니다.');
    }).catch(function (e) {
      var st = $('#svState');
      if (!/HTTP 404/.test(String(e && e.message))) { st.className = 'state err'; st.textContent = '이번 주 추천 학원을 불러오지 못했습니다. 학교 이름을 눌러 직접 확인해 주세요.'; return; }
      /* 저장한 학교의 페이지가 이번 주에 없는 경우(걸어갈 수 있는 추천 학원이 모두 바뀐 주). 끊어진 링크 대신 추천 학원이 있는 가까운 학교를 안내 */
      var had = (sv.pids || []).length, act = $('.act', box);
      $('b', box).textContent = '저장한 학교: ' + sv.name;
      st.textContent = '이번 주(' + HG.day(HG.WEEK) + ' 주 측정)에는 ' + sv.name + '에서 걸어갈 수 있는 AI 추천 학원이 없습니다.' +
        (had ? ' 저장한 주(' + HG.day(sv.week) + ' 주 측정)에는 ' + had + '곳이 있었습니다.' : '') + ' AI 답변은 매주 바뀌므로 다음 측정에서 다시 나올 수 있습니다.';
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

/* ===== 3. 준비하기 (경로별) ===== */
/* 결과를 본 뒤 바로 이어서 할 수 있는 일.
   버튼은 경로 비교 바로 아래에 있음(site/templates/_walk.html의 nexts와 after 매크로).
   1. .feel        아이 눈높이로 걸어 보기 → 아래 9
   2. [data-copy]  학원에 그대로 보낼 수 있는 문의 글(site/sketch.py의 inquiry)을 이 경로의 주소와 함께 복사하고, 복사한 글을 버튼 아래에 표시
   3. a[href^="https://map.kakao.com/link/to/"]  카카오맵 길찾기(링크이므로 스크립트 없음)
   4. [data-share] 이 경로 공유하기: 얼마나 더 걸으면 위험 구간을 피할 수 있는지와 주소(공유 기능이 없으면 주소 복사)
      [data-print] 이 경로만 인쇄: 경로 비교, 살펴볼 곳, 확인할 점, 비교 표를 인쇄
   5. .todo        준비 체크리스트 → 이 기기에 저장(hg.todo), 학교 목록에 ‘준비 2/3’ 표시 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$;

  function walkUrl(art) {            /* 복사하거나 공유할 때 넣는 주소: 학원 페이지에서 그 경로가 있는 위치 */
    if (art && art.dataset.url) return new URL(art.dataset.url, location.href).href;
    return location.origin + location.pathname + (art ? '#' + art.id : '');
  }
  function copy(text) { return navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject(); }
  function send(b, text, url) {                              /* 이 경로 공유하기: 결과 한 줄과 주소 */
    if (navigator.share) navigator.share({ title: text, text: text, url: url }).catch(function () {});
    else copy(url).then(function () { b.textContent = '링크를 복사했습니다'; }, function () { b.textContent = url; });
  }
  function line(art) { var q = $('[data-share]', art) || $('.trip [data-share]'); return q ? q.dataset.share : ''; }      /* 경로의 결과 한 줄. 첫 화면에서는 공유 버튼이 경로 비교(.trip) 안에 있음 */
  HG.sendWalk = function (b, art) { var t = line(art); if (t) send(b, t, walkUrl(art)); };      /* 아이 눈높이로 걸어 보기(9)를 마친 뒤 공유 */

  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-copy-text]');             /* 안전시설이 먼저 필요한 곳: 민원 문구 복사(학교 페이지) */
    if (c) {
      copy(c.dataset.copyText).then(function () { c.textContent = '복사했습니다. 민원 게시판에 붙여넣어 주세요'; },
        function () { c.textContent = '복사하지 못했습니다'; });
      return;
    }
    var s = e.target.closest('[data-send]');                  /* 학교 페이지: 이 학교의 결과를 주소와 함께 공유 */
    if (s) {
      var here = location.origin + location.pathname;
      if (navigator.share) navigator.share({ title: document.title, text: s.dataset.send, url: here }).catch(function () {});
      else copy(s.dataset.send + ' ' + here).then(function () { s.textContent = '내용과 링크를 복사했습니다'; }, function () { s.textContent = here; });
      return;
    }
    var b = e.target.closest('[data-copy],[data-share],[data-print]'); if (!b) return;
    var art = b.closest('.walk') || $('#example .walk'), url = walkUrl(art);        /* 첫 화면의 그림 아래 버튼은 표가 있는 영역(#example)의 버튼과 같은 기능 */

    if (b.hasAttribute('data-copy')) {                       /* 2. 문의할 내용 복사 */
      var box = b.closest('.nexts') || b.parentNode, say = $('.sent', box) || box.appendChild(document.createElement('p'));
      say.className = 'sent'; say.textContent = b.dataset.copy + '\n\n가는 길: ' + decodeURI(url); var tip = document.createElement('b'); say.prepend(tip);
      copy(b.dataset.copy + '\n\n가는 길: ' + url).then(function () { b.innerHTML = HG.icon('check') + '복사했습니다'; tip.textContent = '학원에 보낼 메시지에 붙여넣으세요'; },
        function () { tip.textContent = '아래 글을 길게 눌러 복사하세요'; });

    } else if (b.hasAttribute('data-share')) send(b, b.dataset.share, url);            /* 4. 공유하기 */
    else {                                                 /* 4. 이 경로만 인쇄 */
      var sec = art.closest('section'), shape = $('details.shape', art), ways = ['pointerdown', 'keydown'];
      if (shape) shape.open = true;                          /* 인쇄할 때는 접혀 있는 비교 표를 펼쳐서 출력 */
      art.dataset.head = line(art);      /* A4 한 장: 맨 위에 경로와 결과(첫 화면), 맨 아래에 주소와 출처 */
      art.dataset.foot = decodeURI(url) + '\n학원 추천: GenRank.com · 보행로: © OpenStreetMap contributors · 경로와 위험 구간은 이 사이트에서 계산';
      document.body.classList.add('printing'); art.classList.add('print-me'); if (sec) sec.classList.add('print-sec');
      window.print();
      ways.forEach(function (w) { addEventListener(w, back, true); });      /* 휴대폰은 인쇄 미리보기가 늦게 만들어지므로, 화면을 다시 누를 때 원래대로 돌림 */
      function back() {
        document.body.classList.remove('printing'); art.classList.remove('print-me'); if (sec) sec.classList.remove('print-sec');
        ways.forEach(function (w) { removeEventListener(w, back, true); });
      }
    }
  });

  /* 5. 준비 체크리스트 (이 기기에만 저장) */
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
  /* 학교 목록: 확인한 경로에 ‘준비 n/3’ 표시 */
  $$('li[data-key]').forEach(function (li) {
    var n = (TODO[li.dataset.key] || []).length; if (!n) return;
    var t = document.createElement('span'); t.className = 'done'; t.textContent = n >= 3 ? '준비 완료' : '준비 ' + n + '/3';
    $('.nm', li).after(t);
  });
  /* 학원 페이지의 ‘출발할 학교를 선택하세요’에서 저장한 학교를 초록 테두리로 표시(화면이 밀리지 않도록 순서는 그대로 유지) */
  var sv = HG.store('hg.school'), mine = sv && $('.jump a[data-sid="' + sv.id + '"]');
  if (mine) { mine.classList.add('mine'); mine.title = '저장한 학교'; }
})();

/* ===== 4. 목록 정리 (학교 페이지) ===== */
/* 조건에 따라 학원 목록을 바꿈.
   과목, AI(이번 주 그 AI가 추천한 학원만. 고른 AI는 기기에 저장해 다른 학교에서도 유지), 정렬(가까운 순, 위험 구간이 짧은 순, AI 추천이 많은 순),
   성인 대상 제외, 새로 추천된 곳, 4주 연속 추천된 곳.
   조건에 맞는 학원이 없으면 안내. ‘이 학교 저장하기’는 이번 주 목록을 기기에 저장해 다음 주에 새로 추천된 학원만 알려 줌 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$;
  var rows = $('#rows'), filters = $('#filters'); if (!rows || !filters) return;
  filters.hidden = false;
  var items = $$('li', rows), leaf = '', count = $('#count'), ai = $('#ai');
  var mine = HG.store('hg.ai');                              /* 지난번에 고른 AI가 이 학교 주변에서도 학원을 추천했을 때만 다시 적용 */
  if (mine && $$('option', ai).some(function (o) { return o.value === mine; })) ai.value = mine;
  function apply() {
    var key = $('#sort').value, hide = $('#adult').checked, who = ai.value, n = 0, off = 0;
    items.sort(function (a, b) { return key === 'ai' ? b.dataset.ai - a.dataset.ai || a.dataset.len - b.dataset.len : a.dataset[key] - b.dataset[key] || a.dataset.len - b.dataset.len; });
    items.forEach(function (li) {
      var ok = (!leaf || (leaf === '@new' ? li.dataset.new === '1' : leaf === '@steady' ? li.dataset.steady === '1' : li.dataset.leaf.split(' ').indexOf(leaf) >= 0))
        && (!who || li.dataset.m.split(' ').indexOf(who) >= 0);
      if (ok && hide && li.dataset.adult === '1') { ok = false; off++; }
      li.hidden = !ok; if (ok) n++; rows.appendChild(li);
    });
    count.className = 'state';
    if (!n) count.textContent = off ? '조건에 맞는 학원 ' + off + '곳은 모두 성인 대상으로 보입니다. ‘성인 대상’ 제외를 해제하면 볼 수 있습니다.' : HG.NOTE.filter;
    else count.textContent = (who ? '이번 주 ‘' + ai.options[ai.selectedIndex].dataset.name + '’ 추천 ' : '') + '학원 ' + n + '곳이 있습니다.'
      + (off ? ' 성인 대상으로 보이는 ' + off + '곳은 제외했습니다.' : !hide && n === items.length && items.every(function (li) { return li.dataset.adult === '1'; }) ? ' 모두 성인 대상으로 보입니다.' : '');
    var prev = '';                                           /* 바로 위의 학원과 경로가 같으면 막대와 설명을 생략(같은 건물의 학원) */
    items.forEach(function (li) { if (li.hidden) return; li.classList.toggle('same', !!li.dataset.sig && li.dataset.sig === prev); prev = li.dataset.sig || ''; });
    try { document.dispatchEvent(new CustomEvent('hg:rows')); } catch (e) {}   /* 학교 페이지의 지도(5 다)에 목록이 바뀌었음을 알림 */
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
    save.textContent = '저장한 학교 (누르면 이번 주 결과로 갱신)';
    var since = $('#since');
    if (since && cur.week && cur.week !== HG.WEEK) {          /* 다시 방문한 사용자: 저장한 주와 이번 주를 비교 */
      var had = HG.had(cur), now = names(), here = HG.had({ pids: Object.keys(now), names: now }), fresh = [], gone = [];
      items.forEach(function (li) {
        if (had(li.dataset.pid, now[li.dataset.pid])) return;
        fresh.push(now[li.dataset.pid]);
        var t = document.createElement('b'); t.className = 'fresh'; t.textContent = '새로 추천됨'; $('.meta', li).prepend(t, ' · ');
      });
      (cur.pids || []).forEach(function (p) { var n = cur.names && cur.names[p] || ''; if (!here(p, n)) gone.push(n); });
      var list = function (a) { var n = a.filter(Boolean); return n.length ? '(' + n.slice(0, 4).join(', ') + (a.length > 4 ? ' 외' : '') + ')' : ''; };
      since.hidden = false;
      since.textContent = '저장한 주(' + HG.day(cur.week) + ' 주 측정)와 비교하면 새로 추천된 학원은 ' + (fresh.length ? fresh.length + '곳' + list(fresh) + '입니다.' : '없습니다.') +
        ' 이번 주 추천에서 빠진 학원은 ' + (gone.length ? gone.length + '곳' + list(gone) + '입니다.' : '없습니다.');
    }
  }
  save.addEventListener('click', function () {
    HG.store('hg.school', { id: save.dataset.sid, name: save.dataset.name, week: HG.WEEK, pids: items.map(function (li) { return li.dataset.pid; }), names: names() });
    save.textContent = HG.store('hg.school') ? '저장했습니다' : '이 브라우저에서는 저장할 수 없습니다';
  });
})();

/* ===== 5. 지도: 실제 경로와 위험 격자 ===== */
/* 지도는 네 곳에 있고 모양은 하나. OpenFreeMap이 제공하는 OpenStreetMap 벡터 타일을 첫 화면의 동네 모형과 같은 흰 모형처럼 표시.
   가. 아이 눈높이로 걸어 보기(9)의 ‘위에서 보기’: 전체 화면 지도에서 아이 뒤를 따라감. 여기의 스타일, 경로, 표지판을 함께 사용.
   다. 학교 페이지(.fanbox): 정문에서 가는 모든 경로와 AI 추천 학원. 약도를 먼저 보여 주고 지도가 준비되면 바꿈.
   라. 학원 페이지(#pst): 펼친 학교의 두 경로와 위험 격자. 비교 막대에서 고른 경로가 앞으로 나옴. 질문 페이지와 아이와 함께 걷기(/go/)의 미리 보기에서도 사용.
   마. 목록 화면(지역, 과목, 질문, 넓은 화면): 읽고 있는 항목의 지역으로 이동 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, B = HG.B, getJSON = HG.getJSON;
  var lib = null;
  var LAND = '#eceff0', HOT = '#e0332a', WARM = '#f2a03c', SAFE = '#00a067', WAY = '#3b4854', INK = '#14202b', MODEL = '#ffffff', GOAL = '#ffc53d', NAME = '#56636e';
  var FINE = window.matchMedia('(min-width:720px)').matches;      /* 넓은 화면에서는 건물과 경로의 가장자리를 매끄럽게 표시 */
  /* 화면이 모두 표시된 뒤 여유가 있을 때 시작. 바쁜 화면에서도 0.9초 안에는 시작 */
  /* 화면을 처음 만지거나 내리거나 글자판을 누를 때 한 번만 실행 */
  function touched(f) { var ev = ['pointerdown', 'touchstart', 'keydown', 'scroll', 'mousemove'], once = function () { ev.forEach(function (n) { window.removeEventListener(n, once); }); f(); }; ev.forEach(function (n) { window.addEventListener(n, once, { passive: true }); }); }
  function soon(f) { if (window.requestIdleCallback) window.requestIdleCallback(function () { f(); }, { timeout: 900 }); else setTimeout(f, 300); }
  /* 도로와 건물(OpenFreeMap): 하나라도 받지 못하면 지도와 3D 거리가 통째로 빠지므로, 직접 받아서 MapLibre에 건네줌(mapOf의 transformRequest가 주소의 앞부분을 ofm으로 바꾸면 serve를 부름)
     - 첫 화면 예시의 동네(<footer data-omt>)는 사이트에 함께 넣어 둔 타일(inputs/omt)을 먼저 사용. 지도 서버가 응답하지 않아도 예시는 그대로 걸어 볼 수 있음
     - 연결이 잠깐 끊기면 0.6초 뒤와 2초 뒤에 다시 받음. 지명의 글꼴을 받지 못하면 지명만 빼고 지도를 그림 */
  var OFM = 'https://tiles.openfreemap.org/', plan = null;
  function get(url, signal, json) {
    var wait = [600, 2000];
    return new Promise(function (ok, no) {
      (function go() {
        fetch(url, { signal: signal }).then(function (r) {
          if (r.status === 404 && !json) return new ArrayBuffer(0);      /* 바다처럼 내용이 없는 타일 */
          if (!r.ok) throw new Error('HTTP ' + r.status);
          return json ? r.json() : r.arrayBuffer();
        }).then(ok, function (e) { if ((signal && signal.aborted) || !wait.length) no(e); else setTimeout(go, wait.shift()); });
      })();
    });
  }
  function planet() { return plan || (plan = get(OFM + 'planet', undefined, true).then(function (d) { return d.tiles[0]; }, function (e) { plan = null; throw e; })); }      /* 이번 주 지도의 타일 주소 */
  function own(at) {
    var list = $('[data-omt]'); if (!list || list.dataset.omt.split(' ').indexOf(at) < 0 || !window.DecompressionStream) return Promise.reject();
    return fetch(B + '/assets/omt/' + at + '.bin').then(function (r) { if (!r.ok) throw 0; return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); });
  }
  function serve(q, stop) {
    var p = q.url.split('.org/')[1], t = p.split('/');
    if (p === 'planet') return Promise.resolve({ data: { tiles: [OFM + 'tile/{z}/{x}/{y}'], minzoom: 0, maxzoom: 14 } });
    return (t[0] === 'tile' ? own(t.slice(1).join('-')).catch(function () { return planet().then(function (u) { return get(u.replace('{z}', t[1]).replace('{x}', t[2]).replace('{y}', t[3]), stop.signal); }); })
      : get(OFM + p, stop.signal).catch(function () { return new ArrayBuffer(0); }))
      .then(function (d) { return { data: d }; }, function (e) { throw stop.signal.aborted ? new Error('AbortError') : e; });
  }
  function loadLib() {
    if (window.maplibregl) return Promise.resolve();
    if (lib) return lib;
    /* 지도 라이브러리(MapLibre GL JS 4.7.1): 함께 배포한 파일(<body data-ml>, site/render.py의 vendor_map)을 사용. 두 번 받지 못하거나 파일이 없으면 unpkg에서 받음 */
    lib = new Promise(function (ok, no) {
      var cdn = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl', own = document.body.dataset.ml ? B + '/assets/vendor/maplibre-gl' : '';
      var from = function (u, bad) {
        var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = u + '.css'; l.onerror = function () { l.onerror = null; l.href = u + '.css'; }; document.head.appendChild(l);
        var s = document.createElement('script'); s.src = u + '.js';
        s.onload = function () { maplibregl.addProtocol('ofm', serve); ok(); }; s.onerror = function () { l.remove(); s.remove(); bad(); }; document.head.appendChild(s);
      };
      var give = function () { lib = null; no(new Error('lib')); };
      if (own) from(own, function () { setTimeout(function () { from(own, function () { from(cdn, give); }); }, 800); }); else from(cdn, give);
    });
    return lib;
  }
  /* 지도를 움직이는 방법은 모두 같음. 마우스 휠과 한 손가락은 화면 스크롤에 쓰고, 지도는 끌거나 + − 버튼으로(휴대폰은 두 손가락으로) 움직임.
     cooperativeGestures를 마우스에도 적용하면 지도 위에서 스크롤할 때마다 화면이 어두워지고 안내가 나와서 터치 기기에만 적용. 안내 문구는 한국어로 바꿈 */
  var TOUCH = window.matchMedia('(pointer: coarse)').matches;
  var KO = { 'CooperativeGesturesHandler.MobileHelpText': '두 손가락으로 지도를 움직이세요', 'CooperativeGesturesHandler.WindowsHelpText': 'Ctrl 키를 누른 채 스크롤하면 지도를 확대할 수 있습니다', 'CooperativeGesturesHandler.MacHelpText': '⌘ 키를 누른 채 스크롤하면 지도를 확대할 수 있습니다',
    'NavigationControl.ZoomIn': '지도 확대', 'NavigationControl.ZoomOut': '지도 축소', 'NavigationControl.ResetBearing': '북쪽을 위로', 'AttributionControl.ToggleAttribution': '지도 출처', 'Map.Title': '지도', 'Marker.Title': '표시', 'Popup.Close': '닫기' };
  function mapOf(o) {
    var m = new maplibregl.Map(Object.assign({ antialias: FINE, attributionControl: false, maxPitch: 70, cooperativeGestures: TOUCH, scrollZoom: TOUCH, locale: KO, transformRequest: function (u) { return { url: u.indexOf(OFM) ? u : 'ofm' + u.slice(5) }; },
      localIdeographFontFamily: '"HG Sans","Apple SD Gothic Neo","Malgun Gothic",sans-serif' }, o)), late = 0;
    /* Safari에서는 경로나 위험 구간을 지도에 넣은 뒤 마지막 화면이 그려지지 않을 때가 있어, 데이터가 다 들어오면 한 번 더 그림 */
    m.on('sourcedata', function () { clearTimeout(late); late = setTimeout(function () { m.triggerRepaint(); }, 350); });
    return m;
  }
  /* 지도가 처음 표시되기 전에 오류가 나면 8초를 기다려 보고, 그때까지 표시되지 않으면(ok) 실패로 처리(f). 타일 하나를 받지 못한 정도라면 지도는 표시됨 */
  function broken(m, ok, f) { var t = 0; m.on('error', function () { if (!t && !ok()) t = setTimeout(function () { if (!ok()) f(); }, 8000); }); }
  /* 범위가 여백(p) 안에 들어오는 카메라. MapLibre의 cameraForBounds와 같은 식이지만, 걷는 동안 지도에 남은 여백(padding)의 영향을 받지 않고 이동하면서 그 여백을 없앰 */
  var FLAT = { top: 0, bottom: 0, left: 0, right: 0 };
  function merc(q) { var t = Math.sin(q[1] * Math.PI / 180); return [(q[0] + 180) / 360, 0.5 - Math.log((1 + t) / (1 - t)) / (4 * Math.PI)]; }
  function lnglat(q) { return [q[0] * 360 - 180, Math.atan(Math.sinh(Math.PI * (1 - 2 * q[1]))) * 180 / Math.PI]; }
  function frame(el, bb, p, brg, pitch, max) {
    var a = merc([bb.getWest(), bb.getNorth()]), z = merc([bb.getEast(), bb.getSouth()]), A = brg * Math.PI / 180, c = Math.cos(A), s = Math.sin(A), x = z[0] - a[0], y = z[1] - a[1];
    var k = Math.min((el.clientWidth - p.left - p.right) / Math.abs(x * c + y * s), (el.clientHeight - p.top - p.bottom) / Math.abs(y * c - x * s), 512 * Math.pow(2, max || 22)); if (!(k > 0)) return null;
    var ox = (p.left - p.right) / 2 / k, oy = (p.top - p.bottom) / 2 / k;
    return { center: lnglat([(a[0] + z[0]) / 2 - ox * c + oy * s, (a[1] + z[1]) / 2 - ox * s - oy * c]), zoom: Math.log(k / 512) / Math.LN2, bearing: brg, pitch: pitch, padding: FLAT };
  }
  /* 지점(pts)과 표지판(els)이 모두 여백(p) 안에 들어오는 가장 가까운 카메라. 비스듬히 볼 때의 원근과 표지판의 실제 크기를 반영해, 화면에 투영한 범위가 맞을 때까지 배율과 중심을 고침.
     els: [위치, 요소]의 목록. 표지판은 위치의 10px 위에 놓임(mark) */
  function enclose(el, pts, els, p, brg, pitch, max) {
    var W = el.clientWidth, H = el.clientHeight, A = brg * Math.PI / 180, c = Math.cos(A), s = Math.sin(A), K = Math.cos(pitch * Math.PI / 180), S = Math.sin(pitch * Math.PI / 180);
    var far = 1.5 * H, L = p.left, R = W - p.right, T = p.top, D = H - p.bottom, top = 512 * Math.pow(2, max || 22), u0 = 9, u1 = -9, v0 = 9, v1 = -9;
    if (R - L < 80 || D - T < 80 || !pts.length) return null;
    var M = pts.map(merc), G = els.map(function (e) { return { at: merc(e[0]), w: e[1].offsetWidth / 2, up: e[1].offsetHeight + 10 }; });
    M.forEach(function (q) { var u = q[0] * c + q[1] * s, v = q[1] * c - q[0] * s; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); });
    var k = Math.min((R - L) / Math.max(u1 - u0, 1e-9), (D - T) / K / Math.max(v1 - v0, 1e-9), top), mu = (u0 + u1) / 2, mv = (v0 + v1) / 2, at = [mu * c - mv * s, mu * s + mv * c];
    for (var n = 0; n < 14; n++) {
      var x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, near = false;
      var put = function (q, w, up, dn) {
        var x = (q[0] - at[0]) * k, y = (q[1] - at[1]) * k, u = x * s - y * c, f = far / (far + u * S), X = W / 2 + (x * c + y * s) * f, Y = H / 2 - u * K * f; if (far + u * S < 200) near = true;
        x0 = Math.min(x0, X - w); x1 = Math.max(x1, X + w); y0 = Math.min(y0, Y - up); y1 = Math.max(y1, Y + dn);
      };
      M.forEach(function (q) { put(q, 5, 5, 5); }); G.forEach(function (g) { put(g.at, g.w, g.up, 4); });
      if (near) { k *= 0.6; continue; }      /* 카메라 바로 앞까지 온 지점이 있으면 멀리서 다시 계산 */
      var dx = (x0 + x1 - L - R) / 2, dy = (y0 + y1 - T - D) / 2, k2 = Math.min(top, k * Math.max(0.5, Math.min(2, (R - L) / (x1 - x0), (D - T) / (y1 - y0))));
      if (Math.abs(k2 / k - 1) < 0.004 && Math.abs(dx) < 1 && Math.abs(dy) < 1) break;
      at = [at[0] + (dx * c - dy / K * s) / k, at[1] + (dx * s + dy / K * c) / k]; k = k2;
    }
    return { center: lnglat(at), zoom: Math.log(k / 512) / Math.LN2, bearing: brg, pitch: pitch, padding: FLAT };
  }
  /* 그 카메라로 보았을 때의 자리: [경도, 위도] → 화면의 [x, y](px). enclose와 같은 식. 카메라 바로 앞이나 뒤에 있으면 null */
  function plane(el, o) {
    var W = el.clientWidth, H = el.clientHeight, A = o.bearing * Math.PI / 180, c = Math.cos(A), s = Math.sin(A), K = Math.cos(o.pitch * Math.PI / 180), S = Math.sin(o.pitch * Math.PI / 180), far = 1.5 * H, k = 512 * Math.pow(2, o.zoom), at = merc(o.center);
    return function (q) { var p = merc(q), x = (p[0] - at[0]) * k, y = (p[1] - at[1]) * k, u = x * s - y * c, f = far / (far + u * S); return far + u * S < 120 ? null : [W / 2 + (x * c + y * s) * f, H / 2 - u * K * f]; };
  }
  /* 학원이 있는 건물을 첫 화면의 모형, 시뮬레이션의 거리와 같은 노란색으로 칠함. o: 학원의 [경도, 위도]. 그 점이 들어 있는 건물, 없으면 12m 안에서 가장 가까운 건물.
     타일에서는 높이가 같은 건물 여러 채가 하나로 묶여 있어, 그중 한 채의 모양만 0.4m 넓혀 흰 건물 위에 덧씌움. 타일을 받은 뒤에야 찾을 수 있으므로 지도가 멈출 때마다 확인하고, 찾으면 끝냄 */
  function gild(m, o) {
    var kx = 111320 * Math.cos(o[1] * Math.PI / 180), ky = 110540, src = m.getSource('goal'), none = { type: 'FeatureCollection', features: [] };
    if (!src) { m.addSource('goal', { type: 'geojson', data: none }); src = m.getSource('goal'); m.addLayer({ id: 'goal', type: 'fill-extrusion', source: 'goal', paint: { 'fill-extrusion-color': GOAL, 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-vertical-gradient': true } }, 'road-name'); }
    else src.setData(none);
    if (m.gold) m.off('idle', m.gold);
    m.on('idle', m.gold = function () {
      var near = 12, best = null, tall = 9;
      m.querySourceFeatures('omt', { sourceLayer: 'building' }).forEach(function (f) {
        var g = f.geometry; (g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []).forEach(function (rings) {
          var P = rings[0].map(function (q) { return [(q[0] - o[0]) * kx, (q[1] - o[1]) * ky]; }), within = false, d = 1e9;
          for (var i = 1; i < P.length; i++) {
            var a = P[i - 1], b = P[i], x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, -(a[0] * x + a[1] * y) / l)) : 0;
            if ((a[1] > 0) !== (b[1] > 0) && a[0] - a[1] * x / y > 0) within = !within; d = Math.min(d, Math.hypot(a[0] + x * t, a[1] + y * t));
          }
          if (within) d = 0; if (d < near) { near = d; best = P; tall = f.properties.render_height || 9; }
        });
      });
      if (!best) return; m.off('idle', m.gold); m.gold = null;
      var Q = best.slice(0, -1), n = Q.length, area = 0, dir = function (a, b) { var l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[1] - a[1]) / l, (a[0] - b[0]) / l]; };
      Q.forEach(function (q, i) { var w = Q[(i + 1) % n]; area += q[0] * w[1] - w[0] * q[1]; });
      var out = Q.map(function (q, i) { var u = dir(Q[(i + n - 1) % n], q), v = dir(q, Q[(i + 1) % n]), k = (area > 0 ? 0.4 : -0.4) / Math.max(0.5, 1 + u[0] * v[0] + u[1] * v[1]); return [o[0] + (q[0] + (u[0] + v[0]) * k) / kx, o[1] + (q[1] + (u[1] + v[1]) * k) / ky]; });
      src.setData({ type: 'Feature', properties: { h: 0.4 * tall + 0.3 }, geometry: { type: 'Polygon', coordinates: [out.concat([out[0]])] } });
    });
  }
  function move(m, cam, ms) { if (!cam) return; if (ms) m.flyTo(Object.assign({ duration: ms }, cam)); else m.jumpTo(cam); }
  /* 지도 스타일: 첫 화면의 동네 모형과 같은 색. 밝은 회색 땅에 흰 찻길과 흰 건물, 공원과 숲은 초록.
     model이면 건물을 흰 모형처럼 세우고(높이는 실제의 0.4배. 그대로 세우면 아파트 사이의 길이 가려짐), 같은 모양을 바닥에 비스듬히 깔아 그림자로 사용 */
  function style(model) {
    var name = ['coalesce', ['get', 'name:ko'], ['get', 'name']];
    var bld = model ? [
      { id: 'bld-shade', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14,
        paint: { 'fill-color': '#7d8d99', 'fill-opacity': 0.42, 'fill-translate-anchor': 'map', 'fill-translate': ['interpolate', ['exponential', 2], ['zoom'], 14, ['literal', [1, 1.3]], 16, ['literal', [4, 5.2]], 18, ['literal', [16, 21]]] } },
      { id: 'bld', type: 'fill-extrusion', source: 'omt', 'source-layer': 'building', minzoom: 14,
        paint: { 'fill-extrusion-color': MODEL, 'fill-extrusion-height': ['*', 0.4, ['coalesce', ['get', 'render_height'], 9]], 'fill-extrusion-base': ['*', 0.4, ['coalesce', ['get', 'render_min_height'], 0]], 'fill-extrusion-vertical-gradient': true } }
    ] : [{ id: 'bld', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14, paint: { 'fill-color': '#dde2e5', 'fill-outline-color': '#cdd4d9' } }];
    var line = function (id, col, k) {      /* 찻길: 회색 테두리 위에 흰 길. 산책로는 가는 흙색 선 */
      var kind = ['get', 'class'], w = function (big, mid, path, other) { return ['match', kind, ['motorway', 'trunk', 'primary'], big * k, ['secondary', 'tertiary'], mid * k, ['path', 'track'], path * k, other * k]; };
      return { id: id, type: 'line', source: 'omt', 'source-layer': 'transportation', filter: ['all', ['==', ['geometry-type'], 'LineString'], ['!', ['in', kind, ['literal', ['rail', 'transit', 'ferry']]]]], layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': ['match', kind, ['path', 'track'], k > 1 ? '#dfd5c2' : '#efe7d8', col], 'line-width': ['interpolate', ['exponential', 1.6], ['zoom'], 12, w(1.8, 1.2, 0.3, 0.5), 16, w(15, 10, 1.8, 5.5), 18, w(44, 28, 5, 15)] } };
    };
    var s = { version: 8, glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
      sources: { omt: { type: 'vector', url: 'https://tiles.openfreemap.org/planet' } },
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': LAND } },
        { id: 'green', type: 'fill', source: 'omt', 'source-layer': 'landcover', paint: { 'fill-color': '#cfdfbd' } },
        { id: 'park', type: 'fill', source: 'omt', 'source-layer': 'park', paint: { 'fill-color': '#cfdfbd' } },
        { id: 'water', type: 'fill', source: 'omt', 'source-layer': 'water', paint: { 'fill-color': '#bcd5e4' } },
        line('road-case', '#d3dade', 1.16), line('road', '#ffffff', 1),
        { id: 'road-name', type: 'symbol', source: 'omt', 'source-layer': 'transportation_name', minzoom: 15,
          layout: { 'symbol-placement': 'line', 'text-field': name, 'text-font': ['Noto Sans Regular'], 'text-size': 12.5 },
          paint: { 'text-color': NAME, 'text-halo-color': '#ffffff', 'text-halo-width': 1.6 } },
        { id: 'poi', type: 'symbol', source: 'omt', 'source-layer': 'poi', minzoom: 15.2,
          filter: ['in', ['get', 'class'], ['literal', ['school', 'park', 'railway', 'hospital', 'town_hall', 'library', 'college']]],
          layout: { 'text-field': name, 'text-font': ['Noto Sans Regular'], 'text-size': 11.5, 'text-max-width': 7 },
          paint: { 'text-color': '#4c6a4a', 'text-halo-color': '#ffffff', 'text-halo-width': 1.5 } }
      ] };
    var at = 0; while (at < s.layers.length && s.layers[at].id !== 'road-name') at++;
    Array.prototype.splice.apply(s.layers, [at, 0].concat(bld));      /* 건물은 찻길보다 위, 이름보다 아래 */
    if (model) s.light = { anchor: 'map', color: '#fff8ec', intensity: 0.3, position: [1.3, 300, 40] };
    return s;
  }
  /* 격자 한 칸(50m)을 지도 좌표의 사각형으로 변환. d: data/p/{학원}.json(cx, cy: 학원이 있는 격자 안에서의 위치, m) */
  function cellsOf(d, H, least) {
    var kx = 111320 * Math.cos(d.lat * Math.PI / 180), ky = 110540, C = { 3: HOT, 2: WARM, 1: "#f4d58a" };
    return { type: 'FeatureCollection', features: d.cells.filter(function (c) { return c[2] >= least; }).map(function (c) {
      var x0 = (c[0] * 50 - d.cx) / kx + d.lon, y0 = (c[1] * 50 - d.cy) / ky + d.lat, x1 = x0 + 50 / kx, y1 = y0 + 50 / ky;
      return { type: 'Feature', properties: { h: H[c[2]], c: C[c[2]] }, geometry: { type: 'Polygon', coordinates: [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]] } };
    }) };
  }
  function ln(pts) { return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: pts.map(function (p) { return [p[0], p[1]]; }) } }; }
  function hotOf(pts) {                               /* 경로 중 위험 상위 3% 격자를 지나는 구간 */
    var o = [];
    for (var i = 0; i + 1 < pts.length; i++) if (Math.max(pts[i][2], pts[i + 1][2]) === 3) o.push(ln([pts[i], pts[i + 1]]));
    return { type: 'FeatureCollection', features: o };
  }
  /* 경로를 폭 w(m)의 띠로 변환(모서리는 이어 붙임) */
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
  /* 경로 하나를 이루는 띠: 바탕(col)과, 위험 상위 3% 격자를 지나는 구간의 더 넓은 빨간 띠(hot: 길을 고르면 나타남) */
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
  /* 경로의 시작점에서 f(0~1)만큼 간 위치 */
  function along(pts, f, lat) {
    var kx = Math.cos((lat || pts[0][1]) * Math.PI / 180), seg = [], total = 0, i;
    for (i = 0; i + 1 < pts.length; i++) { var L = Math.hypot((pts[i + 1][0] - pts[i][0]) * kx, pts[i + 1][1] - pts[i][1]); seg.push(L); total += L; }
    var want = Math.max(0, Math.min(1, f)) * total; i = 0;
    while (i < seg.length - 1 && want > seg[i]) { want -= seg[i]; i++; }
    var t = seg[i] ? Math.min(1, want / seg[i]) : 0;
    return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t];
  }
  function lostMap(el, rest, again) {      /* 지도를 받지 못하면 그 자리에 안내와 [다시 시도] 버튼을 표시 */
    el.removeAttribute('role'); el.innerHTML = '<p class="state err">' + HG.NOTE.mapFail(rest) + '<button type="button" class="btn">다시 시도</button></p>';
    $('button', el).onclick = function () { el.setAttribute('role', 'img'); el.innerHTML = ''; again(); };
  }
  function sign(m, p, html, cls, opt) {               /* 지도 위의 표지판(정문, 학원, 번호) */
    var el = document.createElement(opt && opt.btn ? 'button' : 'div');
    if (opt && opt.btn) { el.type = 'button'; el.setAttribute('aria-label', opt.btn); }
    el.className = 'mk ' + cls; el.innerHTML = html;
    new maplibregl.Marker({ element: el, anchor: (opt && opt.anchor) || 'bottom', offset: (opt && opt.offset) || [0, -10] }).setLngLat([p[0], p[1]]).addTo(m);
    return el;
  }
  /* 읽고 있는 항목: 화면 위에서 40% 위치에 있는 항목. 다른 항목을 가리키면 그 항목. 0.25초 이상 머물면 set을 호출하고 now로 표시 */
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
    if (!top || window.scrollY >= 40) { cur = rows[0]; cur.classList.add('now'); }      /* 처음에는 첫 항목으로 시작. top이 있으면 화면 맨 위에서는 어느 항목도 고르지 않음 */
  }
  HG.mapkit = { load: loadLib, map: mapOf, style: style, cells: cellsOf, line: ln, hot: hotOf, along: along, band: band, ribbons: ribbons, sign: sign, gild: gild };

  /* --- 다. 학교 화면의 지도 --- */
  /* 정문에서 AI 추천 학원까지 가는 모든 경로(data/s/{학교}.json의 lines)를 실제 지도에 표시. 위험 상위 3% 구간은 빨간색, 학원은 점과 이름, 정문은 흰 동그라미.
     학원을 누르면 그 경로가 굵어지고 정보(이름, 추천한 AI 수, 위험 구간)가 나타나며, 아래 목록도 그 학원으로 이동. 목록에서 과목이나 AI를 고르면 지도에도 적용.
     처음에는 약도(SVG)를 보여 주고, 지도가 준비되면 같은 크기의 지도로 바꿈. 지도를 받지 못하면 약도를 그대로 사용 */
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
        .setHTML('<b>' + HG.esc(a.textContent) + '</b><span>이번 주 AI ' + (+li.dataset.ai) + '개가 추천 · ' + (l3 ? '위험 구간 ' + l3 + 'm' : '위험 구간 없음') + '</span><a href="' + HG.esc(a.getAttribute('href')) + '">이 경로 보기</a>').addTo(m);
      if (fromMap) {
        try { li.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } catch (e) { li.scrollIntoView(); }
        li.classList.add('hit'); setTimeout(function () { li.classList.remove('hit'); }, 1800);
      }
    }
    function draw(d) {
      var b = new maplibregl.LngLatBounds(), ways = [], hots = [], doors = [], gate = [d.gate[1], d.gate[0]], all = [gate];
      b.extend(gate);
      d.lines.forEach(function (l) {
        var pid = l[0], line = l[1], li = lis[pid], i; if (!line.length || !li) return;
        line.forEach(function (p) { b.extend([p[0], p[1]]); all.push([p[0], p[1]]); });
        ways.push({ type: 'Feature', properties: { pid: pid }, geometry: { type: 'LineString', coordinates: line.map(function (p) { return [p[0], p[1]]; }) } });
        for (i = 0; i + 1 < line.length; i++) if (Math.max(line[i][2], line[i + 1][2]) === 3)
          hots.push({ type: 'Feature', properties: { pid: pid }, geometry: { type: 'LineString', coordinates: [[line[i][0], line[i][1]], [line[i + 1][0], line[i + 1][1]]] } });
        var e = line[line.length - 1];
        doors.push({ type: 'Feature', properties: { pid: pid, name: $('.nm', li).textContent, ai: +li.dataset.ai }, geometry: { type: 'Point', coordinates: [e[0], e[1]] } });
      });
      if (!ways.length) return;
      var fc = function (f) { return { type: 'FeatureCollection', features: f }; }, west = b.getWest(), span = (b.getEast() - west) || 1;
      doors.forEach(function (f) { var x = (f.geometry.coordinates[0] - west) / span; f.properties.side = x > 0.78 ? 'e' : x < 0.22 ? 'w' : ''; });      /* 동쪽 끝의 학원은 이름을 왼쪽에, 서쪽 끝의 학원은 오른쪽에 표시(지도 밖으로 잘리지 않도록) */
      /* 넓은 화면: 지도가 왼쪽 전체를 사용하고 목록은 오른쪽에서 스크롤. 첫 화면처럼 비스듬히 내려다봄.
         좁은 화면: 같은 지도를 바로 위에서 내려다봄 */
      var st = window.matchMedia('(min-width:1000px)').matches && window.CSS && CSS.supports && CSS.supports('selector(:has(*))');
      var padS = st ? { top: 70, bottom: 150, left: 80, right: 80 } : { top: 48, bottom: 40, left: 56, right: 56 }, view = st ? { pitch: 50, bearing: -18 } : { pitch: 0, bearing: 0 };
      try {
        m = mapOf({ container: el, style: style(true), bounds: b, fitBoundsOptions: { padding: padS, pitch: view.pitch, bearing: view.bearing }, pitch: view.pitch, bearing: view.bearing, maxPitch: st ? 70 : 0 });
      } catch (e) { m = null; return; }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right');
      /* 확대 버튼은 위쪽 두 모서리 중 학원이 적은 쪽에 배치(이름을 가리지 않도록) */
      var south = b.getSouth(), tall = (b.getNorth() - south) || 1, up = function (e) { return doors.filter(function (f) { var c = f.geometry.coordinates, x = (c[0] - west) / span; return (c[1] - south) / tall > 0.6 && (e ? x > 0.6 : x < 0.4); }).length; };
      m.addControl(new maplibregl.NavigationControl({ showCompass: false }), up(true) > up(false) ? 'top-left' : 'top-right');
      var dead = false, ready = false;
      broken(m, function () { return ready || dead; }, function () { dead = true; fig.classList.remove('live'); try { m.remove(); } catch (e) {} m = null; });
      m.on('load', function () {
        ready = true;
        /* 정문에서 300m(어린이보호구역 지정 기준): 점선 원 */
        var zone = +fig.dataset.zone || 0, ring = [], kx = 111320 * Math.cos(gate[1] * Math.PI / 180), k;
        if (zone) { for (k = 0; k <= 72; k++) ring.push([gate[0] + zone * Math.cos(k * Math.PI / 36) / kx, gate[1] + zone * Math.sin(k * Math.PI / 36) / 110540]);
          m.addSource('zone', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: ring } } });
          m.addLayer({ id: 'zone', type: 'line', source: 'zone', paint: { 'line-color': '#5c6b77', 'line-width': 1.6, 'line-dasharray': [2, 3], 'line-opacity': 0.8 } }); }
        m.addSource('doors', { type: 'geojson', data: fc(doors) });
        var none = ['==', ['get', 'pid'], '-'];
        if (d.cells && d.cells.length) {      /* 50m 격자의 보행 위험도: 넓은 화면에서는 첫 화면의 모형처럼 서 있는 칸 */
          m.addSource('cells', { type: 'geojson', data: fc(d.cells.map(function (c) { var P = [[0, 0], [50, 0], [50, 50], [0, 50], [0, 0]].map(function (q) { return [gate[0] + (c[0] + q[0]) / kx, gate[1] + (c[1] + q[1]) / 110540]; }); return { type: 'Feature', properties: { c: c[2] === 3 ? HOT : WARM, h: c[2] === 3 ? 16 : 7 }, geometry: { type: 'Polygon', coordinates: [P] } }; })) });
          m.addLayer({ id: 'cells', type: 'fill', source: 'cells', paint: { 'fill-color': ['get', 'c'], 'fill-opacity': 0.34 } }, 'bld-shade'); m.addLayer({ id: 'cells-edge', type: 'line', source: 'cells', paint: { 'line-color': '#ffffff', 'line-width': 1.2, 'line-opacity': 0.8 } }, 'bld-shade');
          if (st) m.addLayer({ id: 'cells-box', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.3 } });
        }
        m.addSource('ways', { type: 'geojson', data: fc(ways) }); m.addSource('hots', { type: 'geojson', data: fc(hots) });
        var round = { 'line-cap': 'round', 'line-join': 'round' };
        m.addLayer({ id: 'ways-case', type: 'line', source: 'ways', paint: { 'line-color': '#ffffff', 'line-width': st ? 8 : 7 }, layout: round });
        m.addLayer({ id: 'ways', type: 'line', source: 'ways', paint: { 'line-color': WAY, 'line-width': st ? 4.5 : 3.5 }, layout: round });
        m.addLayer({ id: 'hots', type: 'line', source: 'hots', paint: { 'line-color': HOT, 'line-width': st ? 5 : 4 }, layout: round });
        m.addLayer({ id: 'way-on-case', type: 'line', source: 'ways', filter: none, paint: { 'line-color': '#ffffff', 'line-width': 12 }, layout: round });
        m.addLayer({ id: 'way-on', type: 'line', source: 'ways', filter: none, paint: { 'line-color': INK, 'line-width': 7 }, layout: round });
        m.addLayer({ id: 'hot-on', type: 'line', source: 'hots', filter: none, paint: { 'line-color': HOT, 'line-width': 7 } });
        m.addLayer({ id: 'doors', type: 'circle', source: 'doors', paint: { 'circle-radius': ['+', 4.5, ['*', 1.1, ['get', 'ai']]], 'circle-color': INK, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2.5 } });   /* 점이 클수록 이번 주에 추천한 AI가 많음 */
        m.addLayer({ id: 'names', type: 'symbol', source: 'doors', layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-variable-anchor-offset': ['match', ['get', 'side'],
            'e', ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'right', [-0.9, 0], 'top-right', [-0.6, 0.6], 'bottom-right', [-0.6, -0.6]]],
            'w', ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'left', [0.9, 0], 'top-left', [0.6, 0.6], 'bottom-left', [0.6, -0.6]]],
            ['literal', ['top', [0, 0.9], 'bottom', [0, -0.9], 'left', [0.9, 0], 'right', [-0.9, 0], 'top-left', [0.6, 0.6], 'top-right', [-0.6, 0.6]]]], 'text-max-width': 9, 'text-optional': true, 'symbol-sort-key': ['-', 0, ['get', 'ai']] },
          paint: { 'text-color': INK, 'text-halo-color': '#ffffff', 'text-halo-width': 2 } });
        /* 정문 표지판의 자리를 미리 확보: 보이지 않는 글자를 같은 위치에 두면 학원 이름이 그 자리를 피해서 표시됨 */
        m.addSource('hold', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: gate } } });
        m.addLayer({ id: 'hold', type: 'symbol', source: 'hold', layout: { 'text-field': fig.dataset.gate + '\n■', 'text-font': ['Noto Sans Bold'], 'text-size': 14, 'text-line-height': 1.7, 'text-anchor': 'bottom', 'text-offset': [0, 0.6], 'text-padding': 5, 'text-allow-overlap': true }, paint: { 'text-opacity': 0 } });
        /* 경로가 가장 많이 겹치는 위험 격자(안전시설이 먼저 필요한 곳): 흰 테두리 사각형 */
        var sq = (d.spots || []).map(function (t) { var dx = 25 / kx, dy = 25 / 110540; return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[t[1] - dx, t[0] - dy], [t[1] + dx, t[0] - dy], [t[1] + dx, t[0] + dy], [t[1] - dx, t[0] + dy], [t[1] - dx, t[0] - dy]] } }; });
        if (sq.length) { m.addSource('spots', { type: 'geojson', data: fc(sq) }); m.addLayer({ id: 'spots', type: 'line', source: 'spots', paint: { 'line-color': HOT, 'line-width': 2.5 } }, 'doors'); }
        sign(m, gate, '', 'spot', { anchor: 'center', offset: [0, 0] }); var tag = sign(m, gate, HG.esc(fig.dataset.gate), 'gate');
        m.on('click', 'doors', function (e) { if (e.features && e.features[0]) pick(e.features[0].properties.pid, true); });
        m.on('click', 'names', function (e) { if (e.features && e.features[0]) pick(e.features[0].properties.pid, true); });
        ['doors', 'names'].forEach(function (id) { m.on('mouseenter', id, function () { m.getCanvas().style.cursor = 'pointer'; }); m.on('mouseleave', id, function () { m.getCanvas().style.cursor = ''; }); });
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');
        filter();
        fig.classList.add('live');
        var cap = $('figcaption', fig);
        if (cap && !$('.osm', cap)) { var sp = document.createElement('span'); sp.className = 'osm'; sp.textContent = '점이 클수록 더 많은 AI가 추천한 학원입니다 · 지도 © OpenStreetMap contributors · OpenFreeMap'; cap.appendChild(sp); }
        m.resize(); var cam = st && enclose(el, all, [[gate, tag]], padS, view.bearing, view.pitch, 17); if (cam) move(m, cam); else m.fitBounds(b, { padding: padS, pitch: view.pitch, bearing: view.bearing, maxZoom: 17, animate: false });
      });
    }
    document.addEventListener('hg:rows', filter);
    /* 목록의 학원을 가리키거나 선택하면 지도의 경로가 굵어짐 */
    var rowsEl = $('#rows');
    if (rowsEl) {
      rowsEl.addEventListener('mouseover', function (e) { var li = e.target.closest('li[data-pid]'); if (li && m && li.dataset.pid !== picked) pick(li.dataset.pid); });
      rowsEl.addEventListener('focusin', function (e) { var li = e.target.closest('li[data-pid]'); if (li && m && li.dataset.pid !== picked) pick(li.dataset.pid); });
    }
    /* 넓은 화면: 화면이 모두 표시된 뒤 여유가 있을 때 받음. 휴대폰: 화면을 처음 만지거나 스크롤할 때 받음(그 전에는 약도를 표시해 첫 화면이 느려지지 않음).
       약도와 지도의 크기가 같아 바뀔 때 화면이 밀리지 않음 */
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

  /* --- 라. 학원 페이지의 지도 --- */
  /* 펼친 학교에서 출발하는 두 경로(최단경로 회색, 안전경로 초록, 사고 위험 상위 3% 구간 빨강)와 위험 격자. 비교 막대에서 고른 경로(hg:pick)가 굵어지고 다른 경로는 옅어짐.
     넓은 화면에서는 오른쪽에 고정되고, 좁은 화면에서는 제목 아래에 놓임. data/p/{학원}.json을 사용.
     먼저 격자와 두 경로만 그려 두고(still), 지도가 준비되면 같은 자리에서 바뀜. 휴대폰에서는 화면을 처음 만지거나 내릴 때 지도를 받아 첫 화면이 느려지지 않게 함 */
  (function () {
    var box = $('#pst'), el = box && $('#pstmap', box); if (!box || !el) return;
    var m = null, P = null, R = null, cur = '', pick = 'safe', marks = [], live = false, want = '', look = null, cam = 0, wide = window.matchMedia('(min-width:1000px)').matches;      /* live: 지도의 모든 레이어가 준비됨 */
    if (box.dataset.list && !wide) return;            /* 질문 페이지의 지도는 넓은 화면에서만 */
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, PITCH = wide ? 48 : 42, KEYS = ['short', 'safe'], STAND = { 3: 18, 2: 8 };      /* 위험 칸의 높이(m) */
    var PAD = wide ? { top: 40, bottom: 110, left: 48, right: 70 } : { top: 16, bottom: 78, left: 20, right: 22 };
    function fail() { live = false; try { if (m) m.remove(); } catch (e) {} m = null; lostMap(el, '경로 비교와 표는', P ? full : begin); }
    function route(sid) { return P.routes.filter(function (x) { return x.school === sid; })[0] || null; }
    function says() { var n = {}; (P.qs || []).forEach(function (q) { (q.w4 || []).forEach(function (w) { if (w[3]) n[w[0]] = 1; }); }); return '이번 주 AI ' + Object.keys(n).length + '개가 추천'; }
    function brg(r) {      /* 정문이 아래, 학원이 위에 오도록 회전. 가로로 긴 화면에서는 왼쪽 아래에서 오른쪽 위로 */
      var a = r.short[0], z = r.short[r.short.length - 1];
      return Math.atan2((z[0] - a[0]) * Math.cos(P.lat * Math.PI / 180), z[1] - a[1]) * 180 / Math.PI + (el.clientWidth >= el.clientHeight ? -50 : -14);
    }
    function bounds(r) { var b = new maplibregl.LngLatBounds(); r.short.concat(r.safe || []).forEach(function (p) { b.extend([p[0], p[1]]); }); return b; }
    function over(ms) {
      if (!m || !R) return; var b = brg(R), tags = marks.length ? [[R.short[0], marks[0].getElement()], [R.short[R.short.length - 1], marks[1].getElement()]] : [];
      move(m, enclose(el, R.short.concat(R.safe || []), tags, PAD, b, PITCH, 18) || frame(el, bounds(R), PAD, b, PITCH, 18), ms);
    }
    function mark(p, html, cls) { var e = document.createElement('div'); e.className = 'mk ' + cls; e.innerHTML = html; return new maplibregl.Marker({ element: e, anchor: 'bottom', offset: [0, -12] }).setLngLat([p[0], p[1]]).addTo(m); }
    function choose(k) {      /* 고른 경로를 앞으로 */
      pick = k === 'short' || !R.safe || R.safe.length < 2 ? 'short' : 'safe'; if (!live) return;
      KEYS.slice().sort(function (a) { return a === pick ? 1 : -1; }).forEach(function (q) {
        var on = q === pick; [['-case', on ? 13 : 8], ['', on ? 7.5 : 4], ['-hot', on ? 7.5 : 4]].forEach(function (x) { m.setPaintProperty(q + x[0], 'line-width', x[1]); m.setPaintProperty(q + x[0], 'line-opacity', on ? 1 : 0.7); m.moveLayer(q + x[0]); });
      }); m.moveLayer('me');
    }
    function grov(sid) { var a = $('.grov', box); if (a) a.href = B + '/3d/?p=' + box.dataset.p + '&s=' + sid; }      /* ‘GROV-3D로 크게 보기’도 지금 보는 학교의 경로로 */
    function names(r) { return [HG.esc(r.name.replace(/등학교$/, '')) + ' 정문', HG.esc(box.dataset.name || P.name) + '<small>' + HG.esc(box.dataset.ai || says()) + '</small>']; }
    /* 지도를 받기 전이나 받지 못했을 때의 그림: 지도와 같은 카메라로 본 자리에 위험 격자와 두 경로, 정문과 학원의 이름만 표시 */
    function still(r) {
      var old = $('.still', box), d = document.createElement('div'); if (old) old.remove(); if (!r || live || !el.clientWidth) return; R = r; cur = r.school; grov(cur);
      d.className = 'still'; d.setAttribute('aria-hidden', 'true'); d.style.height = el.clientHeight + 'px'; d.innerHTML = names(r).map(function (t, i) { return '<div class="mk ' + (i ? 'dest' : 'gate') + '">' + t + '</div>'; }).join(''); box.appendChild(d);
      var tag = [d.children[0], d.children[1]], ends = [r.short[0], r.short[r.short.length - 1]], c = enclose(el, r.short.concat(r.safe || []), [[ends[0], tag[0]], [ends[1], tag[1]]], PAD, brg(r), PITCH, 18); if (!c) return d.remove();
      var at = plane(el, c), line = function (p) { var q = p.map(at); return q.indexOf(null) < 0 ? 'M' + q.map(function (v) { return v[0].toFixed(1) + ' ' + v[1].toFixed(1); }).join('L') : ''; };
      var way = function (p, k) { var hot = ''; for (var i = 1; i < p.length; i++) if (Math.max(p[i - 1][2], p[i][2]) === 3) hot += line([p[i - 1], p[i]]); return '<path class="case" d="' + line(p) + '"/><path class="' + k + '" d="' + line(p) + '"/><path class="hot" d="' + hot + '"/>'; };
      var two = r.safe && r.safe.length > 1, g = at(ends[0]), lg = $('.lgd', box), low = two && (want || pick) === 'short', A = function (on, p, k) { return '<g class="' + (on ? '' : 'off') + '">' + way(p, k) + '</g>'; };
      d.insertAdjacentHTML('afterbegin', '<svg viewBox="0 0 ' + el.clientWidth + ' ' + el.clientHeight + '">' + cellsOf(P, STAND, 2).features.map(function (f) { return '<path class="cell' + (f.properties.c === HOT ? ' hot' : '') + '" d="' + line(f.geometry.coordinates[0]) + 'z"/>'; }).join('') +
        (low ? A(false, r.safe, 'safe') : '') + A(!two || low, r.short, 'short') + (two && !low ? A(true, r.safe, 'safe') : '') + '<circle cx="' + g[0].toFixed(1) + '" cy="' + g[1].toFixed(1) + '" r="7"/></svg>');
      ends.forEach(function (q, i) { var v = at(q); tag[i].style.left = v[0].toFixed(1) + 'px'; tag[i].style.top = v[1].toFixed(1) + 'px'; }); if (lg) { lg.hidden = false; $('.two', lg).hidden = !two; }
    }
    function show(sid, ms) {      /* 해당 학교에서 출발하는 경로로 이동 */
      var r = route(sid); if (!r || !m || !live) return; cur = sid; R = r; grov(sid); look = null; cancelAnimationFrame(cam); marks.forEach(function (x) { x.remove(); });
      marks = [mark(r.short[0], names(r)[0], 'gate'), mark(r.short[r.short.length - 1], names(r)[1], 'dest')];
      KEYS.forEach(function (k) { var pts = r[k] && r[k].length > 1 ? r[k] : null; m.getSource(k).setData(pts ? ln(pts) : { type: 'FeatureCollection', features: [] }); m.getSource(k + '-hot').setData(hotOf(pts || [])); });
      m.getSource('me').setData({ type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] }); choose('safe'); over(ms || 0); gild(m, [P.lon, P.lat]);
      var two = $('.lgd .two', box); if (two) two.hidden = !(r.safe && r.safe.length > 1);
    }
    /* 학교 페이지에서 들어오면 주소에 학교가 있음(#s-학교). 가장 가까운 학교의 경로도 펼쳐져 있으므로, 주소의 학교를 먼저 표시 */
    function linked() { var t = document.getElementById(decodeURIComponent(location.hash.slice(1))); return t && t.matches('details.walk') ? t : null; }
    function turn(w) { var id = w.id.slice(2); if (id === cur || !P) return; if (live) show(id, 0); else still(route(id)); }
    window.addEventListener('hashchange', function () { var w = linked(); if (w) turn(w); });
    window.addEventListener('resize', function () { if (!live && P && R) still(R); });
    function first() { var open = linked() || $('details.walk[open]'); return (open && route(open.id.slice(2))) || route(box.dataset.s) || P.routes[0]; }
    function draw() {
      var r = first(); if (!r) return; R = r;
      try { m = mapOf({ container: el, style: style(true), bounds: bounds(r), fitBoundsOptions: { padding: 40, pitch: PITCH, bearing: brg(r), maxZoom: 18 }, pitch: PITCH, bearing: brg(r) }); } catch (e) { return fail(); }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right'); m.addControl(new maplibregl.NavigationControl({ showCompass: false }), wide ? 'top-right' : 'top-left');      /* 좁은 화면에서는 경로가 왼쪽 아래에서 오른쪽 위로 가므로, 비어 있는 왼쪽 위에 배치 */
      var dead = false, ready = false;                /* 지도가 처음 표시되기 전의 오류만 실패로 처리 */
      broken(m, function () { return ready || dead; }, function () { dead = true; fail(); });
      m.on('load', function () {
        ready = true; var round = { 'line-cap': 'round', 'line-join': 'round' };
        m.addSource('cells', { type: 'geojson', data: cellsOf(P, STAND, 2) });
        m.addLayer({ id: 'cells', type: 'fill', source: 'cells', paint: { 'fill-color': ['get', 'c'], 'fill-opacity': 0.34 } }, 'bld-shade'); m.addLayer({ id: 'cells-edge', type: 'line', source: 'cells', paint: { 'line-color': '#ffffff', 'line-width': 1.2, 'line-opacity': 0.8 } }, 'bld-shade');
        m.addLayer({ id: 'cells-box', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.34 } });      /* 첫 화면의 모형처럼 서 있는 칸 */
        KEYS.forEach(function (k) {
          m.addSource(k, { type: 'geojson', data: ln(r.short) }); m.addSource(k + '-hot', { type: 'geojson', data: hotOf([]) });
          m.addLayer({ id: k + '-case', type: 'line', source: k, layout: round, paint: { 'line-color': '#ffffff', 'line-width': 12 } });
          m.addLayer({ id: k, type: 'line', source: k, layout: round, paint: { 'line-color': k === 'safe' ? SAFE : WAY, 'line-width': 7 } });
          m.addLayer({ id: k + '-hot', type: 'line', source: k + '-hot', layout: round, paint: { 'line-color': HOT, 'line-width': 7 } });
        });
        m.addSource('me', { type: 'geojson', data: { type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] } });
        m.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 7, 'circle-color': '#ffffff', 'circle-stroke-color': INK, 'circle-stroke-width': 4 } });
        var at = $('.maplibregl-ctrl-attrib', el); if (at) at.classList.remove('maplibregl-compact-show');
        live = true; show(r.school, 0); if (want) choose(want); var lg = $('.lgd', box); if (lg) lg.hidden = false; box.classList.add('on'); setTimeout(function () { var q = $('.still', box); if (q) q.remove(); }, 500);
      });
    }
    /* 경로 비교나 걷기 화면에서 고른 경로. 지도가 준비되기 전이면 기억해 두고 처음 그림(still)에만 반영 */
    function took(r) { want = r; if (live && R) choose(r); else if (R) still(R); }
    document.addEventListener('hg:pick', function (e) { var w = e.target.closest && e.target.closest('details.walk'); if (live && w && w.id.slice(2) !== cur) show(w.id.slice(2), 0); took(e.detail); });
    /* 아이와 함께 걷기(/go/)의 미리 보기: 아이가 이동하는 만큼 뒤에서 따라감 */
    document.addEventListener('hg:walk', function (e) {
      var d = e.detail || {}, f = d.f || 0; if (d.r && d.r !== (want || pick)) took(d.r); if (!live || !m || !P || !R) return; var pts = d.r === 'safe' && R.safe && R.safe.length > 1 ? R.safe : R.short, here = along(pts, f, P.lat);
      m.getSource('me').setData({ type: 'Point', coordinates: here }); if (calm) return;
      if ((d.back ? 1 - f : f) <= 0.006) { if (look !== null) { look = null; cancelAnimationFrame(cam); over(900); } return; }
      var a = along(pts, Math.max(0, Math.min(1, f + (d.back ? 0.05 : -0.05))), P.lat), c = along(pts, Math.max(0, Math.min(1, f + (d.back ? -0.08 : 0.08))), P.lat), b = Math.atan2((c[0] - a[0]) * Math.cos(P.lat * Math.PI / 180), c[1] - a[1]) * 180 / Math.PI;
      if (look === null) look = b; else look += (((b - look + 540) % 360) - 180) * 0.3; cancelAnimationFrame(cam);
      cam = requestAnimationFrame(function () { if (m) m.easeTo({ center: [here[0], here[1]], bearing: look, zoom: 17.6, pitch: 56, duration: 260, easing: function (x) { return x; }, padding: { top: 140, bottom: 0, left: 0, right: 0 } }); });
    });
    /* 질문 페이지: 읽고 있는 학원으로 이동해, 가장 가까운 학교에서 가는 경로를 표시 */
    if (box.dataset.list) reader(HG.$$('.rows li[data-p]'), function (li) {
      getJSON(B + '/data/p/' + li.dataset.p + '.json').then(function (d) {
        if (!live || !m || !d.routes || !d.routes.length || !li.classList.contains('now')) return;
        P = d; box.dataset.name = $('.nm', li).textContent; box.dataset.ai = li.dataset.ai; m.getSource('cells').setData(cellsOf(P, STAND, 2)); show(P.routes[0].school, calm ? 0 : 1700);
      }).catch(function () {});
    });
    document.addEventListener('toggle', function (e) {      /* 다른 학교의 경로를 펼치면 지도도 그 경로로 이동(toggle 이벤트는 전파되지 않아 캡처 단계에서 처리) */
      var w = e.target; if (w && w.matches && w.matches('details.walk') && w.open) turn(w);
    }, true);
    function full() { loadLib().then(draw).catch(fail); }
    function begin() { getJSON(B + '/data/p/' + box.dataset.p + '.json').then(function (d) { P = d; if (!P || !P.routes || !P.routes.length) return; still(first()); if (wide) full(); else touched(full); }).catch(fail); }
    var go = function () { soon(begin); };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();

  /* --- 마. 목록 화면의 무대(넓은 화면) --- */
  /* 지역, 과목, 질문, 안전시설이 먼저 필요한 곳 화면에서는 왼쪽에 지도를 고정하고, 읽고 있는 항목의 위치로 이동.
     멀리서 볼 때: 그 지역의 정문마다 AI 추천 학원까지 가는 모든 경로(사고 위험 상위 3% 구간은 빨간색). 가까이서 볼 때: 첫 화면과 같은 3D 지도.
     data-kind  region: 지역 하나(학교 이름을 가리키면 그 학교로)   list: 항목마다 지역(data-r)   spots: 경로가 겹치는 지점 30곳(data-n)
     데이터: data/r/{지역}.json(정문과 경로), data/spots.json(위험 지점과 그곳을 지나는 경로). 한 번 받은 데이터는 다시 받지 않음 */
  (function () {
    var box = $('#dst'), el = box && $('#dstmap', box); if (!box || !el) return;
    if (!window.matchMedia('(min-width:1000px)').matches || !(window.CSS && CSS.supports && CSS.supports('selector(:has(*))'))) return;
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, kind = box.dataset.kind;
    var m = null, live = false, got = {}, D = null, reg = '', near = null, w0 = 1, marks = [], pop = null, later = 0, cutT = 0, fc = function (f) { return { type: 'FeatureCollection', features: f || [] }; };
    function want(u) { return got[u] || (got[u] = getJSON(B + '/data/' + u + '.json').catch(function (e) { delete got[u]; throw e; })); }
    function fail() { live = false; try { if (m) m.remove(); } catch (e) {} m = null; lostMap(el, '목록은', begin); }
    function set(id, f) { m.getSource(id).setData(fc(f)); }
    function sweep() { marks.forEach(function (x) { x.remove(); }); marks = []; if (pop) { pop.remove(); pop = null; } }
    function mark(p, html, cls) {
      var e = document.createElement('div'); e.className = 'mk ' + cls; e.innerHTML = html;
      marks.push(new maplibregl.Marker({ element: e, anchor: 'bottom', offset: [0, -10] }).setLngLat([p[0], p[1]]).addTo(m));
    }
    /* 가까이서 보는 경로의 폭은 화면에서 6px 정도가 되도록 배율에 맞춤 */
    function wide() { return Math.max(3.2, 6 * 78271.5 * Math.cos(near.lat * Math.PI / 180) / Math.pow(2, m.getZoom())); }
    function bands() {
      var base = [], hot = []; w0 = wide();
      near.lines.forEach(function (l) { var g = ribbons(l, WAY, near.lat, w0); base = base.concat(g.base.features); hot = hot.concat(g.hot.features); });
      set('near', base); set('near-hot', hot);
      set('doors', near.lines.map(function (l) { var e = l[l.length - 1]; return { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [e[0], e[1]] } }; }));
    }
    function dim(on) { m.setPaintProperty('far', 'line-opacity', on ? 0.25 : 1); m.setPaintProperty('far-hot', 'line-opacity', on ? 0.25 : 1); ['gates', 'gate-names'].forEach(function (id) { m.setLayoutProperty(id, 'visibility', on ? 'none' : 'visible'); }); }
    /* 표지판이 있는 화면(o.pts)은 표지판까지 모두 들어오게 맞춤. 너무 멀어지면(o.min) 가운데 지점(o.at)을 중심으로 표시 */
    function aim(b, o) {
      var tags = marks.map(function (x) { var g = x.getLngLat(); return [[g.lng, g.lat], x.getElement()]; });
      var c = (o.pts && enclose(el, o.pts, tags, { top: 24, bottom: 104, left: 24, right: 60 }, o.bearing, o.pitch, o.max || 17.2)) || m.cameraForBounds(b, { padding: o.pad, bearing: o.bearing, maxZoom: o.max || 17.2 });
      return c && c.zoom < (o.min || 0) ? { center: o.at, zoom: o.min } : c;
    }
    function to(b, o) {      /* 가까운 지역은 이동 과정을 보여 주고, 먼 지역은 바로 바꿈(중간의 지도 타일을 받지 않도록) */
      var c = aim(b, o); if (!c) return;
      var z = c.zoom, at = c.center, far = m.getCenter().distanceTo(maplibregl.LngLat.convert(at)) > 9000;
      var cam = { center: at, zoom: z, pitch: o.pitch, bearing: o.bearing, padding: { top: 0, bottom: 0, left: 0, right: 0 } };
      clearTimeout(cutT);
      if (calm) { m.jumpTo(cam); return; }
      if (!far) { el.classList.remove('cut'); m.flyTo(Object.assign({ duration: 1700, essential: true }, cam)); return; }
      el.classList.add('cut');
      cutT = setTimeout(function () { m.jumpTo(Object.assign({}, cam, { zoom: z - 0.7, bearing: o.bearing - 24 })); el.classList.remove('cut'); m.easeTo(Object.assign({ duration: 1900 }, cam)); }, 220);
    }
    function legend(ways) { var lg = $('.lgd', box); if (lg) lg.hidden = !ways; }      /* 경로를 그리지 않는 전국 지도에서는 경로 범례를 숨김 */
    /* 목록 화면의 첫 장면은 전국 지도. 지역의 중심(data-at)에 점을 표시하고, 점을 누르면 목록의 그 지역으로, 목록을 읽기 시작하면 그 지역으로 이동 */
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
    function overview(slug, first) {      /* 지역 하나를 멀리서 표시 */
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
    function school(sid) {      /* 학교 정문에서 가는 경로를 가까이서 표시 */
      if (!live || !D) return;
      var s = D.schools.filter(function (x) { return x[0] === sid; })[0], ls = D.walks.filter(function (w) { return w[0] === sid; }).map(function (w) { return w[1]; }); if (!s) return;
      near = { lat: s[3], lines: ls }; sweep(); bands(); dim(true); mark([s[2], s[3]], HG.esc(s[1]) + ' 정문', 'gate');
      var b = new maplibregl.LngLatBounds(), pts = [[s[2], s[3]]].concat.apply([[s[2], s[3]]], ls); pts.forEach(function (p) { b.extend([p[0], p[1]]); });
      to(b, { pts: pts, pad: { top: 110, bottom: 160, left: 90, right: 90 }, pitch: 52, bearing: -18, min: 14.4, at: [s[2], s[3]] });
    }
    function spot(i, first) {      /* 경로가 가장 많이 겹치는 지점: 위험 격자와 그곳을 지나는 모든 경로 */
      want('spots').then(function (d) {
        var t = d.spots[i]; if (!live || !t) return;
        near = { lat: t.at[1], lines: t.lines }; sweep(); dim(true); bands();
        var dx = 25 / (111320 * Math.cos(t.at[1] * Math.PI / 180)), dy = 25 / 110540, x = t.at[0], y = t.at[1];
        set('cell', [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[[x - dx, y - dy], [x + dx, y - dy], [x + dx, y + dy], [x - dx, y + dy], [x - dx, y - dy]]] } }]);
        t.gates.forEach(function (g) { mark(g, HG.esc(g[2]) + ' 정문', 'gate'); });
        mark(t.at, '이곳을 지나는 경로<b>' + t.n + '개</b>', 'risk');
        var b = new maplibregl.LngLatBounds(), pts = [t.at].concat(t.gates);
        t.lines.forEach(function (l) { l.forEach(function (p) { if (Math.abs(p[0] - x) < 5.2 * dx * 2 && Math.abs(p[1] - y) < 5.2 * dy * 2) pts.push(p); }); });
        pts.forEach(function (p) { b.extend([p[0], p[1]]); });
        var o = { pts: pts, pad: { top: 120, bottom: 170, left: 110, right: 110 }, pitch: 56, bearing: [-24, 32, 14, -40][i % 4], min: 14.6, max: 16.8, at: t.at };
        if (first) { var c = aim(b, o); if (c) m.jumpTo({ center: c.center, zoom: c.zoom, pitch: o.pitch, bearing: o.bearing }); }
        else to(b, o);
      }).catch(function () {});
    }
    function draw() {
      try { m = mapOf({ container: el, style: style(true), center: [126.98, 37.4], zoom: 11, pitch: 38, bearing: -14 }); } catch (e) { return fail(); }
      m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right'); m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
      var dead = false; broken(m, function () { return live || dead; }, function () { dead = true; fail(); });
      m.on('load', function () {
        ['far', 'far-hot', 'near', 'near-hot', 'doors', 'gates', 'cell'].forEach(function (id) { m.addSource(id, { type: 'geojson', data: fc() }); });
        var round = { 'line-cap': 'round', 'line-join': 'round' };
        m.addLayer({ id: 'cell', type: 'fill-extrusion', source: 'cell', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 2.2, 'fill-extrusion-opacity': 0.96 } }, 'bld-shade');
        m.addLayer({ id: 'far', type: 'line', source: 'far', layout: round, paint: { 'line-color': WAY, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.8, 13, 1.6, 15, 3] } });
        m.addLayer({ id: 'far-hot', type: 'line', source: 'far-hot', layout: round, paint: { 'line-color': HOT, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 1.3, 13, 2.4, 15, 4.5] } });
        m.addLayer({ id: 'near', type: 'fill-extrusion', source: 'near', paint: { 'fill-extrusion-color': WAY, 'fill-extrusion-height': 2.4 } });
        m.addLayer({ id: 'near-hot', type: 'fill-extrusion', source: 'near-hot', paint: { 'fill-extrusion-color': HOT, 'fill-extrusion-height': 5.2 } });
        m.addLayer({ id: 'doors', type: 'circle', source: 'doors', paint: { 'circle-radius': 5, 'circle-color': INK, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
        m.addLayer({ id: 'gates', type: 'circle', source: 'gates', paint: { 'circle-radius': ['+', 3, ['sqrt', ['get', 'n']]], 'circle-color': '#ffffff', 'circle-stroke-color': INK, 'circle-stroke-width': 2.5 } });
        m.addLayer({ id: 'gate-names', type: 'symbol', source: 'gates', layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Bold'], 'text-size': 13, 'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 0.9, 'text-optional': true, 'symbol-sort-key': ['-', 0, ['get', 'n']] }, paint: { 'text-color': INK, 'text-halo-color': '#ffffff', 'text-halo-width': 2 } });
        m.on('zoomend', function () { if (near && Math.abs(wide() - w0) / w0 >= 0.25) bands(); });
        var tell = function (e) {
          var f = e.features && e.features[0]; if (!f) return; if (pop) pop.remove();
          var row = f.properties.reg && $('tr[data-r="' + f.properties.reg + '"]');
          if (row) { row.scrollIntoView({ block: 'center', behavior: calm ? 'auto' : 'smooth' }); return; }      /* 전국 지도의 점을 누르면 목록의 그 지역으로 이동 */
          pop = new maplibregl.Popup({ closeButton: false, offset: 12, className: 'sp' }).setLngLat(f.geometry.coordinates).setHTML('<b>' + HG.esc(f.properties.name) + '</b><span>걸어갈 수 있는 AI 추천 학원 ' + (+f.properties.n) + '곳</span><a href="' + B + '/s/' + HG.esc(f.properties.sid) + '/">이 학교에서 가는 길 보기</a>').addTo(m);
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
    function begin() { loadLib().then(draw).catch(fail); }
    var go = function () { soon(begin); };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  })();
})();

/* ===== 6. 아이와 함께 걷기 (/go/?p=학원&s=학교&r=경로) ===== */
/* 실제로 걸을 때 사용하는 화면. 현재 위치를 경로에서 가장 가까운 지점에 맞춰, 사고 위험 상위 3% 구간
   30m 전에 한 번, 들어설 때 두 번, 신호등 없는 횡단보도 20m 전에 한 번 진동과 소리로 알리고 음성으로 안내(휴대폰을 주머니에 넣어도, 아이와 함께 들을 수 있도록).
   위치 정보는 이 기기에서만 사용하며 외부로 전송하지 않음.
   ‘미리 보기’는 가상의 위치로 같은 계산을 실행해, 걷지 않고도 알림이 나오는 곳을 확인할 수 있음.
   걸은 경로를 기기에 저장: 다음에 방문하면 첫 화면 맨 위에 다시 표시하고(hg.last), 끝까지 걸으면 준비 체크리스트의 ‘아이와 함께 걸어 봤어요’에 표시(hg.todo).
   경로의 좌표도 저장(hg.route): 다음 주에 그 학원이 추천되지 않아 데이터가 없거나 걷는 중 연결이 끊겨도 저장한 경로로 계속 안내.
   안내하는 상황: 불러오는 중, 실패(다시 시도), 걸어갈 수 있는 경로 없음, 위치 권한 거부, 위치 부정확(오차 50m 초과), 경로에서 40m 넘게 벗어남 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, root = $('#go'); if (!root) return;
  var B = HG.B, qs = new URLSearchParams(location.search), pid = qs.get('p') || root.dataset.p, sid = qs.get('s') || root.dataset.s;
  var board = $('#goBoard'), now = $('#goNow'), sub = $('#goSub'), road = $('#goRoad'), state = $('#goState');
  var bStart = $('#goStart'), bDemo = $('#goDemo'), bFlip = $('#goFlip'), pick = $('#goPick'), bSay = $('#goSay');
  var demoText = bDemo.textContent;                 /* 버튼의 처음 문구 */
  var pst = $('#pst'); if (pst) { pst.dataset.p = pid; pst.dataset.s = sid || ''; }      /* 넓은 화면의 지도(5 라)도 이 경로로 이동 */
  function tell(f) { root.dispatchEvent(new CustomEvent('hg:walk', { bubbles: true, detail: { r: which, f: back ? 1 - f : f, back: back } })); }      /* 걸은 비율(0~1)을 지도에 전달 */
  function put(sel, text) { var e = $(sel); if (e) e.textContent = text; return e; }
  var NEAR = 30, AHEAD = 20, OFF = 40, FUZZY = 50, ZONE = 300;   /* 단위 m: 위험 구간을 미리 알리는 거리, 신호등 없는 횡단보도를 미리 알리는 거리, 경로 이탈 기준, 허용하는 위치 오차, 정문에서의 직선거리 표시 */
  var P, R, which = 'safe', back = false;            /* 학원 데이터, 고른 학교의 경로, 안전경로/최단경로(경로 비교에서 고른 것. 고르지 않았으면 안전경로), 돌아오는 길(학원 → 학교) */
  var kx, ky = 110540, pts, cum, lv, xs, bs, total, hotAll, me, watch = null, timer = null, last = '', prev = 0, audio = null, lock = null;   /* xs: 신호등 없는 횡단보도 [출발점부터의 거리 m, 횡단 길이 m], bs: 확인이 필요한 큰길 [시작 m, 끝 m] */
  var voice = !!(window.speechSynthesis && window.SpeechSynthesisUtterance), kept = false;
  var FAST = 8, spokeAt = 0;                         /* 미리 보기 속도(실제 걸음의 8배), 마지막으로 음성 안내를 시작한 시각 */

  function say(t, err) { state.textContent = t; state.className = 'state' + (err ? ' err' : ''); }
  function show(kind, head, tail) { board.className = 'board ' + kind; now.textContent = head; sub.textContent = tail || ''; }
  function m5(d) { return Math.max(5, Math.round(d / 5) * 5); }

  /* 경로를 미터 좌표로 바꾸고 한 줄로 편 막대를 그림. 구간의 등급은 양 끝 점 중 높은 쪽(site/compare.py의 _runs와 같은 기준) */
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
    /* 그려 둔 선은 모서리를 단순화해 실제 거리보다 조금 짧음. 다른 화면과 거리가 같도록 경로의 길이(R.m)에 맞춰 늘림 */
    var sum = R.m && R.m[which === 'short' ? 0 : 1], raw = cum[cum.length - 1];
    if (sum && sum.len && raw) for (i = 0; i < cum.length; i++) cum[i] *= sum.len / raw;
    total = cum[cum.length - 1];
    /* 신호등 없는 횡단보도: 데이터(R.x)의 거리는 정문부터 잰 값(m). 같은 비율로 늘리고, 돌아오는 길이면 학원부터의 거리로 바꿈. 예전에 저장한 경로(hg.route)에는 이 값이 없음 */
    var X = R.x && R.x[which === 'short' ? 0 : 1], f = raw ? total / raw : 1;
    xs = (X || []).filter(function (q) { return !q[2]; }).map(function (q) { var a = q[0] * f, n = Math.min(q[1], 30) * f; return back ? [total - a - n, n] : [a, n]; });   /* 긴 구간 전체가 횡단보도로 기록된 데이터는 최대 30m까지만 사용(site/compare.py의 CROSS_MAX와 같음) */
    var W = R.b && R.b[which === 'short' ? 0 : 1];      /* 횡단보도와 신호등을 확인할 큰길 [시작, 끝] */
    bs = (W || []).map(function (q) { var a = q[0] * f, b = q[1] * f; return back ? [total - b, total - a] : [a, b]; });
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
      html += '<em class="z' + (at < 14 ? ' l' : at > 76 ? ' r' : '') + '" style="left:' + at.toFixed(1) + '%">정문에서 300m</em>';
    }
    road.className = 'bar' + (which === 'short' ? '' : ' safe'); road.innerHTML = html + xs.map(function (q) { return '<u style="left:' + (100 * (q[0] + q[1] / 2) / total).toFixed(1) + '%"></u>'; }).join('') + bs.map(function (q) { return '<u class="b" style="left:' + (100 * (q[0] + q[1]) / 2 / total).toFixed(1) + '%"></u>'; }).join('') + '<b class="me" style="left:0%"></b>'; me = $('.me', road);      /* 경로 비교(7)와 같은 막대: 신호등 없는 횡단보도와 확인할 큰길도 표시 */
    put('#goLane', (which === 'short' ? '최단경로' : '안전경로') + (back ? ' · 학원에서 학교까지' : ' · 학교에서 학원까지'));
    put('#goEnd', HG.n(total) + 'm');
    var from = back ? P.name : R.name + ' 정문', to = back ? R.name + ' 정문' : P.name;
    if (put('#goWho', from + '에서 ' + to + '까지')) document.title = from + '에서 ' + to + '까지 함께 걷기 | 학원 가는 길';
    if (bFlip) bFlip.textContent = back ? '학교에서 출발하기' : '학원에서 출발하기';
    last = ''; prev = 0; tell(0);
    hotAll = sum && sum.l3 ? sum.l3 : Math.round(hot);
    show('idle', bStart ? (back ? '학원 앞' : '정문') + '에서 ‘걷기 시작’ 버튼을 누르세요' : '정문에서 학원까지 ' + HG.n(total) + 'm',
      runs ? '이 길에는 사고 위험 구간이 ' + runs + '곳, 총 ' + hotAll + 'm 있습니다.' : '이 길에는 사고 위험 구간이 없습니다.');
  }

  /* 경로에서 현재 위치와 가장 가까운 지점: [걸은 거리 m, 경로에서 떨어진 거리 m]. 경로가 겹치는 곳에서는 직전 위치와 가까운 쪽을 선택 */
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

  /* 현재 위치에 맞는 안내 문구와 알림을 정함. s = 걸은 거리, off = 경로에서 떨어진 거리, acc = 위치 오차 */
  function step(s, off, acc) {
    var kind, head, tail, words = '', i = 0;
    while (i < lv.length - 1 && cum[i + 1] <= s) i++;
    if (acc > FUZZY) { kind = 'fuzzy'; head = '위치가 정확하지 않습니다'; tail = '오차가 ±' + Math.round(acc) + 'm입니다. 건물에서 조금 떨어진 곳에서 잠시 기다려 주세요.'; }
    else if (off > 500) { kind = 'off'; head = '지금은 이 길 근처가 아닙니다'; tail = '경로에서 ' + (off / 1000).toFixed(off < 9950 ? 1 : 0) + 'km 떨어져 있습니다. ‘미리 보기’를 누르면 걷지 않고도 볼 수 있습니다.'; }
    else if (off > OFF) { kind = 'off'; head = '경로에서 ' + m5(off) + 'm 벗어났습니다'; tail = '경로로 돌아오면 다시 안내합니다.'; }
    else {
      prev = s; me.style.left = (100 * s / total).toFixed(1) + '%'; tell(s / total);
      var left = Math.round(total - s), x = null;
      for (var q = 0; q < xs.length; q++) if (s >= xs[q][0] - AHEAD && s < xs[q][0] + xs[q][1]) x = xs[q];   /* 신호등 없는 횡단보도 20m 전부터 다 건널 때까지 */
      var big = bs.filter(function (q) { return s >= q[0] - AHEAD && s < q[1]; })[0];                          /* 확인이 필요한 큰길도 20m 전부터 */
      if (total - s < 12) {
        kind = 'done'; head = '도착했습니다'; tail = hotAll ? '총 ' + HG.n(total) + 'm 중 사고 위험 구간은 ' + hotAll + 'm였습니다.' : HG.n(total) + 'm를 걷는 동안 사고 위험 구간은 없었습니다.'; words = '도착했습니다.';
      } else if (lv[i] === 3) {
        var e = i; while (e < lv.length - 1 && lv[e + 1] === 3) e++;
        kind = 'hot'; head = '사고 위험 구간입니다';
        tail = x ? '신호등 없는 횡단보도가 있습니다. 멈춰서 좌우를 살핀 뒤 건너세요.' : big ? '앞에 큰길이 있습니다. 횡단보도를 찾아 건너세요.' : '앞으로 ' + m5(cum[e + 1] - s) + 'm 이어집니다. 잠시 멈춰 주변을 살펴보세요.';
        words = '사고 위험 구간입니다. 잠시 멈춰 주변을 살펴보세요.';
      } else if (x) {
        kind = 'cross'; head = s < x[0] - 2 ? m5(x[0] - s) + 'm 앞 신호등 없는 횡단보도' : '신호등 없는 횡단보도'; tail = '멈추세요. 주차된 차가 있으면 한 걸음 나와서 좌우를 살피세요.';
        words = '신호등 없는 횡단보도입니다. 멈춰서 좌우를 살피세요. 주차된 차가 있으면 한 걸음 나와서 다시 살핀 뒤 건너세요.';
      } else if (big) {
        kind = 'big'; head = s < big[0] - 2 ? m5(big[0] - s) + 'm 앞 큰길' : '큰길입니다'; tail = '횡단보도를 찾아 건너세요. 지도에 횡단보도나 신호등이 나와 있지 않은 곳입니다.';
        words = '앞에 큰길이 있습니다. 횡단보도를 찾아 건너세요.';
      } else {
        var n = i + 1; while (n < lv.length && lv[n] !== 3) n++;
        if (n >= lv.length) { kind = 'clear'; head = '남은 길에는 사고 위험 구간이 없습니다'; tail = '도착까지 ' + left + 'm 남았습니다.'; }
        else {
          var gap = cum[n] - s, f = n; while (f < lv.length - 1 && lv[f + 1] === 3) f++;
          if (gap <= NEAR) {
            kind = 'near'; head = m5(gap) + 'm 앞부터 사고 위험 구간'; tail = Math.round(cum[f + 1] - cum[n]) + 'm 이어집니다.';
            words = m5(gap) + '미터 앞부터 사고 위험 구간입니다. ' + Math.round(cum[f + 1] - cum[n]) + '미터 이어집니다.';
          }
          else { kind = 'ok'; head = '다음 위험 구간까지 ' + m5(gap) + 'm'; tail = (lv[i] === 2 ? '지금은 주의 구간입니다. ' : '') + '도착까지 ' + left + 'm 남았습니다.'; }
        }
      }
    }
    show(kind, head, tail);
    if (kind !== last) {                             /* 상태가 바뀔 때만 알림: 30m 전 한 번, 들어설 때 두 번, 신호등 없는 횡단보도 앞 한 번, 구간을 지나면 짧게 */
      if (kind === 'near') buzz([200], 660, 1);
      else if (kind === 'hot') buzz([300, 120, 300], 880, 2);
      else if (kind === 'cross' || kind === 'big') buzz([120], 520, 1);
      else if (last === 'hot' && (kind === 'ok' || kind === 'clear')) { buzz([80], 440, 1); words = '위험 구간을 지났습니다.'; }   /* 경로 위에서 위험 구간을 벗어났을 때만 */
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

  /* 음성 안내: 진동과 소리만으로는 내용을 알 수 없으므로 같은 내용을 문장으로 읽음. 끄면 기기에 저장 */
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
    if (bStart) bStart.textContent = '걷기 시작';
    bDemo.textContent = demoText;
    if (!keep) { last = ''; prev = 0; }
  }

  /* 끝까지 걸으면 준비 체크리스트에 표시. 학원 페이지와 학교 목록의 ‘준비 n/3’에도 반영 */
  function walked() {
    var T = HG.store('hg.todo') || {}, k = pid + '.' + sid, a = T[k] || [];
    if (a.indexOf('walked') < 0) { a.push('walked'); T[k] = a; HG.store('hg.todo', T); }
    say('도착했습니다. 준비 체크리스트의 ‘아이와 함께 걸어 봤어요’에 표시했습니다.');
  }

  if (bStart) bStart.addEventListener('click', function () {           /* 실제로 걷기 */
    if (watch !== null) { stop(); say('알림을 종료했습니다.'); return; }
    stop();
    if (!navigator.geolocation) { say('이 브라우저에서는 위치를 사용할 수 없습니다. ‘미리 보기’로 알림을 확인해 보세요.', true); return; }
    sound(); speak('걷기 알림을 시작합니다.');          /* 버튼을 누른 순간에 음성을 한 번 재생해 두어야 걷는 동안의 음성 안내가 막히지 않음(아이폰) */
    if (navigator.wakeLock) navigator.wakeLock.request('screen').then(function (l) { lock = l; }).catch(function () {});
    say('위치를 확인하는 중입니다…'); bStart.textContent = '걷기 종료';
    board.scrollIntoView({ block: 'start' });               /* 걷는 동안에는 안내판을 화면 맨 위에 표시 */
    watch = navigator.geolocation.watchPosition(function (g) {
      var n = locate(g.coords.longitude * kx, g.coords.latitude * ky);
      if (!kept && n[1] <= 500) {                           /* 경로 근처에서 걷기를 시작했으면 경로를 저장: 다음 방문 때 첫 화면에 표시하고, 다음 주에 이 학원이 추천되지 않거나 연결이 끊겨도 사용할 수 있음 */
        kept = true; HG.store('hg.last', { p: pid, s: sid, from: R.name, to: P.name });
        HG.store('hg.route', { p: pid, s: sid, d: { name: P.name, lat: P.lat, lon: P.lon, week: P.week, url: P.url, qs: (P.qs || []).slice(0, 1), routes: [R] } });
      }
      say('위치 오차 ±' + Math.round(g.coords.accuracy) + 'm · 위치 정보는 이 기기에서만 사용합니다.' + (navigator.vibrate ? '' : ' 이 기기에서는 진동 대신 소리로 알려 드립니다.'));
      if (step(n[0], n[1], g.coords.accuracy) === 'done') { stop(true); walked(); }
    }, function (e) {
      if (e.code === 1) { stop(); say('위치 권한이 꺼져 있습니다. 브라우저 설정에서 위치 사용을 허용한 뒤 다시 눌러 주세요. ‘미리 보기’로도 볼 수 있습니다.', true); }
      else say('위치 신호가 잠시 끊겼습니다. 신호가 잡히면 다시 안내합니다.', true);   /* 위치 신호가 잠시 끊기면 멈추지 않고 기다림 */
    }, { enableHighAccuracy: true, maximumAge: 2000, timeout: 20000 });
  });

  bDemo.addEventListener('click', function () {            /* 미리 보기: 가상의 위치로 같은 계산을 실행 */
    if (timer) { stop(); say('미리 보기를 종료했습니다.'); return; }
    stop(); sound(); speak('미리 보기를 시작합니다.');    /* 버튼을 누른 순간에 음성을 한 번 재생 */
    if (P) { demo(); return; }
    bDemo.disabled = true; load(function () { bDemo.disabled = false; demo(); });   /* 경로를 아직 받지 못했으면 다시 받은 뒤 바로 시작 */
  });
  function demo() {
    var s = 0;
    say('실제로 걷는 속도의 ' + FAST + '배로 재생합니다. 알림은 실제로 걸을 때와 같은 곳에서 나옵니다.'); bDemo.textContent = '미리 보기 종료';
    board.scrollIntoView({ block: 'start' });
    timer = setInterval(function () {
      /* 음성 안내 중에는 이동을 멈춤: 문장이 다음 알림에 끊기지 않도록(최대 7초) */
      if (voice && bSay && bSay.checked && speechSynthesis.speaking && Date.now() - spokeAt < 7000) return;
      s = Math.min(total, s + 0.12 * FAST);                /* 초속 1.2m × 배속, 0.1초마다 계산 */
      if (step(s, 0, 5) === 'done') {
        stop(true);
        say('미리 보기가 끝났습니다. 실제로 걸을 때는 학교 정문에서 ‘걷기 시작’을 눌러 주세요.');
      }
    }, 100);
  }

  if (bFlip) bFlip.addEventListener('click', function () { stop(); back = !back; build(); say(''); });

  function use(d) {                                        /* 받은 데이터(또는 기기에 저장한 경로)로 안내판과 경로 막대를 채움 */
    P = d; kx = 111320 * Math.cos(P.lat * Math.PI / 180);
    R = d.routes.filter(function (r) { return r.school === sid; })[0] || d.routes[0];
    if (!R) { show('idle', '걸어갈 수 있는 거리에 초등학교가 없습니다', '학원에서 걸어서 1.2km 이내에 있는 학교만 경로를 계산합니다.'); return false; }
    sid = R.school; which = R.safe && qs.get('r') !== 'short' ? 'safe' : 'short';
    if (pick) pick.innerHTML = [['safe', '안전경로', 1], ['short', '최단경로', 0]].filter(function (x) { return R[x[0]]; }).map(function (x) {
      return '<button type="button" class="chip' + (x[0] === which ? ' on' : '') + '" data-r="' + x[0] + '">' + x[1] + ' ' + HG.n(R.m[x[2]].len) + 'm</button>'; }).join('');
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
    var line = $('#goLine'); if (line) line.textContent = R.v || '';      /* 경로 요약: 얼마나 더 걸으면 위험 구간을 피할 수 있는지(경로 그림과 같은 문구) */
    [bStart, bDemo, bFlip].forEach(function (b) { if (b) b.disabled = false; });
    build();
    return true;
  }
  function load(then) {
    show('idle', '경로를 불러오는 중입니다…', '');
    HG.getJSON(B + '/data/p/' + encodeURIComponent(pid) + '.json').then(function (d) {
      if (use(d) && then) then();
    }).catch(function (e) {
      /* 경로는 기기에 저장해 둠(hg.route). 이번 주에 이 학원이 추천되지 않았거나 걷는 중 연결이 끊겨도 저장한 경로로 계속 안내 */
      var old = HG.store('hg.route');
      if (old && old.p === pid && old.s === sid && old.d && use(old.d)) {
        say((/HTTP 404/.test(String(e && e.message)) ? '이번 주 AI 답변에 이 학원이 없어 새 데이터가 없습니다. ' : '인터넷 연결이 없어 새 데이터를 받지 못했습니다. ') +
          '지난번에 저장된 경로(' + HG.day(old.d.week) + ' 주 측정)로 안내합니다.');
        if (then) then();
        return;
      }
      show('idle', '경로를 불러오지 못했습니다', '인터넷 연결을 확인해 주세요.');
      if (voice) speechSynthesis.cancel();
      state.className = 'state err'; state.innerHTML = '<button type="button" class="btn" id="goRetry">다시 시도</button>';
      $('#goRetry').addEventListener('click', function () { state.textContent = ''; state.className = 'state'; load(then); });
    });
  }
  load();
})();

/* ===== 7. 경로 비교 (.scene): 두 경로 가운데 하나를 고릅니다 ===== */
/* 두 경로를 같은 축척의 막대로 그린 것(site/compare.py, templates/_walk.html의 scene). 하나를 고르면 첫 화면의 동네 모형과 학원 페이지의 지도에서 그 경로가 앞으로 나옴(hg:pick).
   음성과 소리(HG.speak, HG.buzz), 경로의 자리마다 알려 줄 말(HG.tellAt)도 여기에 있고, 아이 눈높이로 걸어 보기(9)에서 함께 사용 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, $$ = HG.$$; if (!$('.scene')) return;
  var NEAR = 30, AHEAD = 8, voice = !!(window.speechSynthesis && window.SpeechSynthesisUtterance), audio = null;      /* 위험 구간을 미리 알리는 거리 m, 신호등 없는 횡단보도 앞에서 멈출 위치까지의 거리 m */
  function m5(d) { return Math.max(5, Math.round(d / 5) * 5); }
  function sound() { try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { audio = null; } }
  function buzz(pattern, hz, times, quiet) {
    if (navigator.vibrate) try { navigator.vibrate(pattern); } catch (e) {}
    if (!audio || quiet) return;                     /* 직접 스크롤하는 동안에는 진동만 사용 */
    for (var k = 0; k < times; k++) {
      var o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + k * 0.28;
      o.frequency.value = hz; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.4, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
      o.connect(g); g.connect(audio.destination); o.start(t); o.stop(t + 0.22);
    }
  }
  function speak(t) {
    if (!voice || HG.store('hg.say') === false) return;
    try { speechSynthesis.cancel(); var u = new SpeechSynthesisUtterance(t); u.lang = 'ko-KR'; speechSynthesis.speak(u); } catch (e) { voice = false; }
  }
  /* 경로 L의 위치 g에서 안내판에 표시할 내용: [상태, 큰 글자, 작은 글자, 음성 문장]. 아이 눈높이로 걸어 보기(9)도 함께 사용 */
  function tellAt(L, g) {
    var k = L.m / L.len, left = Math.round((L.len - g) * k), h = null, nx = null, x = null, i;
    if ((L.len - g) * k < 12) return ['done', '도착했습니다', L.l3 ? '총 ' + HG.n(L.m) + 'm 중 사고 위험 구간은 ' + L.l3 + 'm였습니다.' : HG.n(L.m) + 'm를 걷는 동안 사고 위험 구간은 없었습니다.', '도착했습니다.'];
    for (i = 0; i < L.hot.length; i++) { if (g >= L.hot[i][0] && g < L.hot[i][1]) h = L.hot[i]; else if (L.hot[i][0] > g && !nx) nx = L.hot[i]; }
    for (i = 0; i < L.x.length; i++) if (g >= L.x[i][0] - AHEAD / k && g < L.x[i][0] + L.x[i][1]) x = L.x[i];
    var at = function (Q) { return (Q || []).filter(function (q) { return g >= q[0] - AHEAD / k && g < q[0] + q[1]; })[0]; }, big = at(L.b), under = at(L.u);      /* 확인이 필요한 큰길, 육교나 지하보도 */
    if (h) return ['hot', '사고 위험 구간입니다', x ? '신호등 없는 횡단보도가 있습니다. 멈춰서 좌우를 살핀 뒤 건너세요.' : big ? '큰길입니다. 횡단보도 위치를 확인하고 횡단보도로 건너세요.' : '앞으로 ' + m5((h[1] - g) * k) + 'm 이어집니다. 잠시 멈춰 주변을 살펴보세요.',
      '사고 위험 구간입니다. 잠시 멈춰 주변을 살펴보세요.'];
    if (x) return ['cross', '신호등 없는 횡단보도', '멈춰서 좌우를 살핀 뒤 건너세요.', '신호등 없는 횡단보도입니다. 멈춰서 좌우를 살핀 뒤 건너세요.'];
    if (big) return big[5] ? ['big', '큰길입니다. 신호등을 확인하세요', '횡단보도는 있지만, 신호등이 있는지는 지도에 나와 있지 않습니다.', '큰길입니다. 신호등을 확인하세요.'] : ['big', '큰길입니다. 횡단보도로 건너세요', '지도에 횡단보도가 나와 있지 않습니다. 실제 위치를 확인해 두세요.', '큰길입니다. 꼭 횡단보도로 건너세요.'];
    if (under) return ['big', '육교나 지하보도로 건너세요', '계단으로 큰길을 건너는 곳입니다. 미리 함께 가 보세요.', '육교나 지하보도로 건너세요.'];
    if (!nx) return ['clear', '남은 길에는 사고 위험 구간이 없습니다', '도착까지 ' + left + 'm 남았습니다.', ''];
    var gap = (nx[0] - g) * k, len = Math.round((nx[1] - nx[0]) * k);
    if (gap <= NEAR) return ['near', m5(gap) + 'm 앞부터 사고 위험 구간', len + 'm 이어집니다.', m5(gap) + '미터 앞부터 사고 위험 구간입니다. ' + len + '미터 이어집니다.'];
    return ['ok', '다음 위험 구간까지 ' + m5(gap) + 'm', '도착까지 ' + left + 'm 남았습니다.', ''];
  }
  HG.tellAt = tellAt; HG.speak = speak; HG.voice = voice; HG.buzz = function (p, hz, k) { sound(); buzz(p, hz, k); };

  function choose(b) {
    var box = b.closest('.scene'), town = box.id === 'scene' && $('#town'), key = b.dataset.r; $$('.rt', box).forEach(function (x) { x.setAttribute('aria-checked', String(x === b)); x.tabIndex = x === b ? 0 : -1; });
    if (town) { $$('svg>g', town).forEach(function (g) { var on = g.classList.contains(key); g.classList.toggle('on', on); if (on) g.parentNode.appendChild(g); }); town.dataset.r = key; }
    var near = box.closest('.walk, .trip'), go = near && $('a[href*="/go/?"]', near); if (go) go.href = go.getAttribute('href').replace(/&r=\w+/, '') + (key === 'short' ? '&r=short' : '');      /* ‘걸으면서 알림 받기’도 고른 경로로 */
    box.dispatchEvent(new CustomEvent('hg:pick', { bubbles: true, detail: key }));
  }
  $$('.scene[role=radiogroup]').forEach(function (box) {
    var all = $$('.rt', box); all.forEach(function (x) { x.tabIndex = x.getAttribute('aria-checked') === 'true' ? 0 : -1; });
    box.addEventListener('click', function (e) { var b = e.target.closest('.rt'); if (b) choose(b); });
    box.addEventListener('keydown', function (e) { var d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], i = all.indexOf(document.activeElement); if (!d || i < 0) return; e.preventDefault(); var b = all[(i + d + all.length) % all.length]; b.focus(); choose(b); });
  });
  /* 학원 페이지: 학교마다 경로가 접혀 있음. 주소의 #s-학교에 해당하는 경로를 펼쳐서 표시(학교 목록에서 들어왔을 때) */
  function unfold() { var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id); if (t && t.tagName === 'DETAILS' && !t.open) { t.open = true; t.scrollIntoView(); } }
  window.addEventListener('hashchange', unfold); unfold();
})();

/* ===== 8. 첫 화면의 그림 ===== */
/* 안전경로가 나오기까지(#story): 읽고 있는 단계에 맞춰 모형 위의 자료를 바꿈. 1 AI가 추천한 학원 → 2 보행로와 횡단보도 → 3 50m 격자의 위험도 → 4 두 경로 */
(function () {
  'use strict';
  var HG = window.HG, box = document.getElementById('story'); if (!box || !window.IntersectionObserver) return;
  var all = HG.$$('li[data-s]', box), set = function (li) { all.forEach(function (x) { x.classList.toggle('on', x === li); }); box.dataset.step = li.dataset.s; };
  var wide = window.matchMedia('(min-width:900px)'), io = null, go = function () {      /* 좁은 화면에서는 모형이 위쪽에 붙어 있으므로, 그 아래로 올라온 글이 읽고 있는 단계 */
    if (io) io.disconnect(); io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) set(e.target); }); }, { rootMargin: wide.matches ? '-45% 0px -50% 0px' : '-66% 0px -30% 0px' }); all.forEach(function (x) { io.observe(x); });
  };
  /* 화면을 내리기 시작하면 한 단계씩. 그 전에는(인쇄하거나 화면 전체를 저장할 때도) 완성된 모형과 네 단계의 글이 모두 보임 */
  function start() { window.removeEventListener('scroll', start); box.classList.add('live'); set(all[0]); go(); if (wide.addEventListener) wide.addEventListener('change', go); }
  window.addEventListener('scroll', start, { passive: true }); if (window.pageYOffset > 0) start();
})();
/* 경로 전체를 한 장에(#walks) */

/* 첫 화면의 ‘최단경로 3개 중 2개는 사고 위험 구간을 지납니다’(#walks). 학교마다 다른 정문을 한 점에 모으고, 이번 주에 계산한 모든 경로를 실제 방향과 거리대로 동시에 그림.
   먹색 점은 이동 중인 위치(위험 구간에서는 빨간색), 붉은 선은 사고 위험 상위 3% 구간. 경로가 위험 구간에 처음 들어설 때마다 옆의 숫자가 1씩 늘어남(마지막 값은 HTML에 적힌 숫자와 같음).
   데이터(data/walks.json, site/walksheet.py에서 생성)는 그림이 가까워지면 받고, 절반 정도 보이면 시작. 동작 줄이기를 설정한 기기에서는 완성된 그림을 바로 표시.
   데이터를 받지 못하면 그림을 숨기고 글만 표시 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG && HG.$, box = HG && $('#walks'), pic = box && $('.w-pic', box); if (!pic) return;
  var ink = $('.w-ink', pic), dots = $('.w-dots', pic), num = $('.w-n b', box), again = $('.w-again', box), g = ink.getContext && ink.getContext('2d'), o = g && dots.getContext('2d'); if (!g || !window.Path2D) { pic.hidden = true; return; }
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var PACE = 135, reach = 900;                         /* 1초에 이동하는 거리 m(실제 걸음의 약 120배), 원의 반지름이 나타내는 거리 m(가장 멀리 가는 경로까지 들어오게 read에서 늘림) */
  var W = null, raf = 0, k = 1, cx = 0, cy = 0, dpr = 1, last = num.textContent;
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
        X.push(x); Y.push(y); S.push(s); H.push(a >= 43 ? 1 : 0); reach = Math.max(reach, Math.sqrt(x * x + y * y) + 6);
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
    cx = w / 2; cy = h / 2; k = Math.min(w, h) / 2 / reach;
    HG.$$('.w-r', pic).forEach(function (e) { e.style.top = (cy - +e.dataset.m * k) + 'px'; });
  }
  /* 정문에서 300m마다 원 하나. 300m는 어린이보호구역 지정 기준 거리 */
  function ground() {
    g.clearRect(0, 0, pic.clientWidth, pic.clientHeight);
    g.save(); g.strokeStyle = '#8f9ca6'; g.lineWidth = 1; g.globalAlpha = 0.7; g.setLineDash([3, 6]);
    [300, 600, 900].forEach(function (m) { g.beginPath(); g.arc(cx, cy, m * k, 0, 2 * Math.PI); g.stroke(); });
    g.restore();
  }
  /* 모든 경로를 s0에서 s1까지 이동한 만큼만 그림. show: 현재 위치에 점을 표시 */
  function step(s0, s1, show) {
    var cold = new Path2D(), hot = new Path2D(), X = W.X, Y = W.Y, S = W.S, H = W.H, i, a, z, t, x, y, px, py, on, L, red = [], ink2 = [], end = [];
    for (i = 0; i < W.n; i++) {
      a = W.at[i]; z = W.from[i + 1] - 1; if (a >= z) continue;
      L = S[a + 1] - S[a]; t = L ? Math.max(0, (s0 - S[a]) / L) : 0;
      px = cx + (X[a] + (X[a + 1] - X[a]) * t) * k; py = cy - (Y[a] + (Y[a + 1] - Y[a]) * t) * k;
      for (;;) {
        on = H[a + 1] ? hot : cold; L = S[a + 1] - S[a];
        if (S[a + 1] <= s1) { x = cx + X[a + 1] * k; y = cy - Y[a + 1] * k; on.moveTo(px, py); on.lineTo(x, y); px = x; py = y; a++; if (a >= z) { end.push(x, y); break; } }
        else { t = L ? (s1 - S[a]) / L : 1; x = cx + (X[a] + (X[a + 1] - X[a]) * t) * k; y = cy - (Y[a] + (Y[a + 1] - Y[a]) * t) * k; on.moveTo(px, py); on.lineTo(x, y); (H[a + 1] ? red : ink2).push(x, y); break; }
      }
      W.at[i] = a;
    }
    g.globalAlpha = 0.42; g.strokeStyle = '#5b6872'; g.lineWidth = 0.9; g.stroke(cold);
    g.globalAlpha = 1; g.strokeStyle = '#e0332a'; g.lineWidth = 1.3; g.stroke(hot);
    g.globalAlpha = 0.9; g.fillStyle = '#14202b'; for (i = 0; i < end.length; i += 2) g.fillRect(end[i] - 1, end[i + 1] - 1, 2, 2);      /* 도착한 학원 */
    g.globalAlpha = 1;
    if (!show) return;
    o.clearRect(0, 0, pic.clientWidth, pic.clientHeight);
    o.fillStyle = '#14202b'; for (i = 0; i < ink2.length; i += 2) o.fillRect(ink2[i] - 1.3, ink2[i + 1] - 1.3, 2.6, 2.6);
    o.fillStyle = '#d92d20'; for (i = 0; i < red.length; i += 2) o.fillRect(red[i] - 1.5, red[i + 1] - 1.5, 3, 3);
  }
  function count(s) {
    var lo = 0, hi = W.first.length; while (lo < hi) { var mid = (lo + hi) >> 1; if (W.first[mid] < s) lo = mid + 1; else hi = mid; }
    var word = String(lo).replace(/\B(?=(\d{3})+$)/g, ','); if (word !== num.textContent) num.textContent = word;
  }
  function upto(s) { size(); ground(); W.at.fill(0); W.from.forEach(function (f, i) { if (i < W.n) W.at[i] = f; }); for (var a = 0; a < s; a += 9) step(a, Math.min(s, a + 9), false); }
  function end() { cancelAnimationFrame(raf); raf = 0; o.clearRect(0, 0, pic.clientWidth, pic.clientHeight); num.textContent = last; again.style.visibility = calm ? 'hidden' : 'visible'; box.classList.add('walked'); }
  function walk() {
    upto(0); again.style.visibility = 'hidden'; box.classList.remove('walked');
    var t0 = 0, s = 0, was = 0;
    raf = requestAnimationFrame(function go(t) {
      if (!t0) { t0 = was = t; }
      var dt = Math.min(60, t - was) / 1000; was = t;
      var s1 = Math.min(W.far, s + dt * PACE * Math.min(1, 0.25 + (t - t0) / 900));      /* 처음에는 천천히 시작 */
      step(s, s1, true); count(s1); s = s1;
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

/* ===== 9. 아이 눈높이로 걸어 보기 (.feel): 부모가 아이 눈높이에서 학원까지 직접 걸어 보는 자녀 보행로 체험 시뮬레이션 ===== */
/* 아이를 혼자 보내기 전에 집에서 하는 연습. 실제 도로와 건물, 횡단보도를 옮긴 3D 가상 공간(10의 HG.town)을 아이 눈높이에서 걸어감. 휴대폰을 들고 제자리에서 걸으면 앞으로 나아감(제자리 한 걸음 = 화면에서 열 걸음).
   길에는 50m 격자의 보행 위험도가 겹쳐 보임(상위 3% 빨간색, 상위 7% 주황색). 사고 위험 구간에 들어서면 휴대폰이 진동하고, 신호등 없는 횡단보도 앞에서는 멈춤.
   멈춘 자리에서 왼쪽으로 돌리면 어른 눈높이에서는 주차된 차 위로 오는 차가 보이고, 휴대폰을 아이 눈높이까지 내리면 그 차가 가려짐. 한 걸음 나와 다시 확인하고, 양쪽을 모두 확인해야 건널 수 있음.
   순서는 어린이 교통안전 수칙(교육부, 경찰청, 도로교통공단)의 횡단보도 건너기와 같음: 멈추기, 좌우 살피기, 차가 멈췄는지 확인하기, 손 들고 건너기. 자동차는 연습용임.
   사용한 데이터: 추천 학원은 GenRank.com API, 도로와 횡단보도와 건물은 OpenStreetMap, 50m 격자의 보행 위험도와 안전경로는 직접 계산한 값. 시작 화면(.rh-key)에 나누어 표시.
   - 눈높이: 시작 화면에서 우리 아이 키(100~150cm)를 맞추면 키에서 12cm를 뺀 높이로 걸음. 걷는 자리는 차도 가운데가 아니라 보도나 길 가장자리(10의 curb).
   - 걸음: 동작 센서(devicemotion). 위아래 흔들림만 골라 부드럽게 만든 값이 기준을 넘을 때마다 한 걸음으로 세고, 0.3초 안에 다시 넘은 것은 같은 걸음으로 봄. 기준은 사용자의 걸음 세기에 맞춰 조정.
   - 좌우: 방향 센서(deviceorientation). 휴대폰이 향한 방위를 구해, 멈췄을 때보다 38도 넘게 돌리면 그쪽을 본 것으로 처리.
   - 내리기: 동작 센서의 위아래 가속도를 두 번 더해 휴대폰이 움직인 높이를 어림하고, 충분히 내려가면 아이 눈높이로 바꿈. 제자리걸음의 흔들림(3~5cm)에는 반응하지 않음.
   - 센서가 없거나 허용하지 않으면 화면을 두드리거나 스페이스바로 걷고, 버튼이나 화살표 키(←, →, ↓)로 확인. ‘자동 재생’을 누르면 자동으로 진행.
   - 왼쪽 위의 작은 지도(HG.plan)를 누르면 위에서 본 화면으로 바뀌고, 첫 화면과 같은 3D 지도(5)에서 아이가 걸어가는 모습을 봄.
   - 도로와 건물을 받지 못하면 경로, 횡단보도, 위험 격자만 그리고, 학원 데이터까지 받지 못하면 길만 그려서(flat) 똑같이 연습할 수 있음.
   센서 값은 이 화면에서만 사용하며 저장하거나 전송하지 않음 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, K = HG.mapkit, all = HG.$$('.feel'); if (!all.length) return;
  if (!window.HTMLDialogElement) { all.forEach(function (b) { b.hidden = true; }); return; }
  var PACE = 5, LOOK = 38, ADULT = 1.5, CHILD = 1.1 /* height()에서 우리 아이 키에 맞춤 */, HOT = '#d92d20', PAVE = '#46535f', ROAD = '#2a3138', SAFE = '#00a067';
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches, hand = window.matchMedia && matchMedia('(pointer:coarse)').matches && 'DeviceMotionEvent' in window;
  var dlg = null, el = {}, opener, from, SC, L, X, R, pts, which, m = null, ready = false, turn = 0, raf = 0, was = 0, hint = 0, cv, cx, mini, mx, fine = 2, tune = HG.tune(), wide = 160, mapAt = [0, 0, 0];      /* wide 학원 이름표의 폭 · mapAt ‘위에서 보기’ 지도의 [왼쪽, 오른쪽, 아래] */
  var T = null /* 가상 공간 */, W3 = null /* 3D 거리(10의 HG.world) */, leave3 = null, soon = false /* 3D를 준비하는 중 */, top = false /* 위에서 보기 */, saw, more, close, g, gs, G, n, ph, brg, view, xi, held, seenL, car, done, auto, next, kind, turned, turnBack, sense, head, base, E = null, stage = '', since = 0, taught, pic /* 공유할 그림과 글 */;
  /* 뒤에서 본 아이: 블렌더로 만든 아이(blender/kid.py)와 같은 노란 모자와 가방 */
  var KID = '<svg viewBox="0 0 60 100"><ellipse cx="30" cy="93" rx="20" ry="5.5" fill="#14202b" opacity=".28"/><g class="f a"><rect x="18" y="62" width="10.5" height="28" rx="4" fill="#2b3038"/><rect x="16.5" y="85" width="13" height="8" rx="4" fill="#fff"/></g><g class="f b"><rect x="31.5" y="62" width="10.5" height="28" rx="4" fill="#2b3038"/><rect x="30.5" y="85" width="13" height="8" rx="4" fill="#fff"/></g>' +
    '<g class="u"><rect class="h a" x="8" y="38" width="9" height="27" rx="4.5" fill="#3f6ea8"/><rect class="h b" x="43" y="38" width="9" height="27" rx="4.5" fill="#3f6ea8"/><rect x="14" y="34" width="32" height="33" rx="8" fill="#3f6ea8"/><rect x="16.5" y="35.5" width="27" height="29" rx="6.5" fill="#f6c51b"/><rect x="20" y="50" width="20" height="11.5" rx="3.5" fill="#e3b015"/><rect x="22.5" y="52.6" width="15" height="2.4" fill="#fff"/><path d="M19 22c0 9 4.500 13 11 13s11-4 11-13z" fill="#2a1c14"/><path d="M12 25.500c4-3 6-6 6-11.500a12 12 0 0 1 24 0c0 5.500 2 8.500 6 11.500-11 4.500-25 4.500-36 0z" fill="#f6c51b"/><path d="M17.600 17.500c7 2.300 17.800 2.300 24.800 0l.5 3c-7.500 2.400-18.300 2.400-25.800 0z" fill="#d9a50f"/></g></svg>';

  function build() {
    dlg = document.createElement('dialog'); dlg.className = 'reh'; dlg.tabIndex = -1; dlg.setAttribute('aria-labelledby', 'rhNow');
    dlg.innerHTML = '<canvas aria-hidden="true"></canvas><div class="rh-src" aria-hidden="true"></div><div class="rh-map" aria-hidden="true"></div><div class="rh-kid" aria-hidden="true">' + KID + '<b></b></div><div class="rh-wait" role="status"><b>3D 거리를 준비하고 있습니다</b><i></i></div>' +
      '<div class="rh-top"><div class="rh-pick" role="group" aria-label="경로 선택"><button type="button" data-r="safe" aria-pressed="false">안전경로 <b></b></button><button type="button" data-r="short" aria-pressed="false">최단경로 <b></b></button></div><button type="button" class="btn close rh-x">' + HG.icon('x') + '<span>닫기</span></button><div class="rh-bar" aria-hidden="true"><span class="bar"></span></div></div>' +
      '<button type="button" class="rh-plan"><canvas aria-hidden="true"></canvas><span>위에서 보기</span></button><b class="rh-to" aria-hidden="true"></b><b class="eye-tag" aria-hidden="true"></b><b class="eye-lv" aria-hidden="true"></b>' +
      '<div class="rh-key"><h2>자녀 보행로 체험 시뮬레이션</h2><dl><div><dt class="by g">GenRank.com API에서 받은 데이터 <em>(' + HG.day(HG.WEEK) + ' 주)</em></dt><dd>AI가 추천한 학원 <small></small></dd></div><div><dt class="by o">다른 곳에서 가져온 데이터</dt><dd>도로, 횡단보도, 건물 (OpenStreetMap)<br><em class="fake"></em></dd></div><div><dt class="by c">직접 계산한 데이터</dt><dd>50m 격자의 보행 위험도, 안전경로 <span><i class="r"></i>사고 위험 상위 3%</span> <span><i class="o"></i>주의 상위 7%</span></dd></div></dl>' +
      '<dl class="sm"><div><dt class="by g">GenRank.com API</dt><dd>AI가 추천한 학원 <em>(' + HG.day(HG.WEEK) + ' 주)</em></dd></div><div><dt class="by o">OpenStreetMap</dt><dd>도로, 횡단보도, 건물</dd></div><div><dt class="by c">직접 계산</dt><dd>50m 격자의 위험도, 안전경로</dd></div></dl><p class="sm fake"></p>' +      /* 화면이 낮은 휴대폰에서는 짧게 적어, 시작할 때부터 거리가 보이게 함 */
      '<label>우리 아이 키 <b></b><input type="range" min="100" max="150"></label></div>' +
      '<button type="button" class="btn rh-shot" hidden>' + HG.icon('share') + '이 장면 공유하기</button><button type="button" class="btn rh-do" hidden></button><div class="rh-look" hidden><button type="button" data-l="-1">' + HG.icon('left') + '왼쪽</button><button type="button" data-l="1">오른쪽' + HG.icon('right') + '</button></div><div class="rh-end" hidden></div><div class="rh-pic" tabindex="-1" hidden><img alt="같은 횡단보도를 본 모습. 위는 어른 눈높이에서 오는 차가 보이고, 아래는 아이 눈높이에서 주차된 차에 가려 보이지 않음"><p></p><div><button type="button" class="btn" data-pic="send"></button><button type="button" class="btn" data-pic="">닫기</button></div></div>' +
      '<div class="board idle"><p role="status"><b id="rhNow"></b> <span></span></p> <button type="button" class="btn" data-auto></button></div>';
    document.body.appendChild(dlg);
    ['map', 'src', 'kid', 'wait', 'look', 'end', 'pick', 'do', 'shot', 'pic', 'plan', 'to', 'bar', 'key'].forEach(function (k) { el[k] = $('.rh-' + k, dlg); });
    el.tall = $('.rh-key input', dlg); el.tall.addEventListener('input', function () { HG.store('hg.kid', +el.tall.value); height(); });
    el.tag = $('b', el.kid); el.board = $('.board', dlg); el.now = $('b', el.board); el.sub = $('span', el.board); el.auto = $('[data-auto]', dlg); el.svg = $('svg', el.kid); cv = $('canvas', dlg); cx = cv.getContext('2d'); mini = $('canvas', el.plan); mx = mini.getContext('2d'); el.at = $('.eye-tag', dlg); el.lv = $('.eye-lv', dlg);
    $('.rh-x', dlg).addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('close', shut); dlg.addEventListener('cancel', function (e) { if (!el.pic.hidden) { e.preventDefault(); picture(null); } });      /* Esc 키: 공유할 그림이 열려 있으면 그림만 닫음 */
    /* 화면을 두드리면 한 걸음. 옆으로 밀면 걷지 않고 그쪽을 둘러보고, 손을 떼면 잠시 뒤 다시 앞을 봄. 횡단보도 앞에서는 밀어서 좌우를 확인할 수도 있음 */
    var drag = null, angle = function (e) { var far = dlg.classList.contains('plain') ? 60 : 120; return Math.max(-far, Math.min(far, drag.from - (e.clientX - drag.x) * 0.3)) || 0.01; };
    dlg.addEventListener('pointerdown', function (e) { if (e.target.closest('button,a,label,.rh-pic') || e.button > 0) return; if (!e.isTrusted) return step(); drag = { id: e.pointerId, x: e.clientX, from: turned || 0, on: false }; });
    dlg.addEventListener('pointermove', function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.on) { if (Math.abs(e.clientX - drag.x) < 12) return; drag.on = true; drag.x = e.clientX; try { dlg.setPointerCapture(e.pointerId); } catch (x) {} }
      turned = angle(e); turnBack = performance.now() + 1e6;
    });
    ['pointerup', 'pointercancel'].forEach(function (k) { dlg.addEventListener(k, function (e) { if (!drag || e.pointerId !== drag.id) return; if (drag.on) turnBack = performance.now() + 1600; else if (k === 'pointerup') step(); drag = null; }); });
    dlg.addEventListener('keydown', function (e) {
      if (e.target === el.tall || !el.pic.hidden) return;      /* 키를 맞추는 막대에서는 화살표 키로 키를 바꿈 */
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); peek(e.key === 'ArrowLeft' ? -1 : 1); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); lower(); }
      else if ((e.key === ' ' && !e.target.closest('button,a')) || e.key === 'ArrowUp') { e.preventDefault(); if (!e.repeat || Date.now() - hint > 240) { hint = Date.now(); step(); } }
    });
    dlg.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      if (b.dataset.r) start(b.dataset.r); else if (b.dataset.l) peek(+b.dataset.l); else if (b === el.do) { if (stage === 'tall') lower(); else step(); } else if (b === el.shot) shoot(); else if (b.dataset.pic) send(b); else if (b.dataset.pic === '') picture(null); else if (b === el.auto) self(!auto); else if (b === el.plan) above(!top);
    });
    window.addEventListener('resize', size);
    if (window.ResizeObserver) new ResizeObserver(function () { dlg.style.setProperty('--bh', el.board.offsetHeight + 'px'); }).observe(el.board);      /* 안내판의 줄 수가 바뀌어도 그 위의 시작 안내와 버튼이 떨어지거나 겹치지 않게 함 */
  }
  /* 걸을 때의 눈높이: 우리 아이 키에서 12cm를 뺀 값. 첫 화면의 ‘직접 확인하기’(10)와 같은 키를 사용 */
  function height() { var cm = Math.max(100, Math.min(150, +HG.store('hg.kid') || 122)); el.tall.value = cm; $('b', el.tall.parentNode).textContent = cm + 'cm'; CHILD = (cm - 12) / 100; saw = ''; }
  function size() {
    if (!dlg || !dlg.open) return; var d = window.devicePixelRatio || 1, k = Math.min(Math.max(1, fine), d), q = Math.min(2, d), c = mini.clientWidth || 116; saw = '';
    cv.width = dlg.clientWidth * k; cv.height = dlg.clientHeight * k; cx.setTransform(k, 0, 0, k, 0, 0); mini.width = mini.height = c * q; mx.setTransform(q, 0, 0, q, 0, 0); if (W3) W3.size(dlg.clientWidth, dlg.clientHeight, Math.min(hand ? 1.75 : 2, d)); if (m) m.resize(); dlg.style.setProperty('--bh', el.board.offsetHeight + 'px');
    mapAt = [el.plan.offsetLeft, el.plan.offsetLeft + el.plan.offsetWidth, el.plan.offsetTop + el.plan.offsetHeight];
  }
  /* 위에서 보기와 아이 눈높이로 보기를 바꿈. 3D 지도는 처음 누를 때 받고, 8초 안에 받지 못하면 걷던 화면으로 돌아감 */
  function above(on) {
    top = on; $('span', el.plan).textContent = on ? '아이 눈높이로 보기' : '위에서 보기'; saw = ''; if (!on || m || !R) return;
    var id = turn, back = function () { if (id === turn && top && !ready) above(false); }; setTimeout(back, 8000); K.load().then(function () { if (id === turn && top && !m) model(id); }, back);
  }

  /* 누른 버튼 옆의 그림(.scene)에 있는 경로를 사용. 구간 위치는 그림의 값(data-road)에서, 좌표는 첫 화면이면 #locdata, 학원 페이지면 data/p/{학원}.json에서 읽음 */
  function open(btn) {
    if (!dlg) build();
    opener = btn; from = btn.closest('.scene') || $('.scene', btn.closest('.walk') || document); more = btn.dataset.more || ''; HG.buzz([10], 440, 0); SC = JSON.parse(from.dataset.road); R = T = pts = null; $('.rh-key small', dlg).textContent = ''; sense = taught = false; above(false); head = base = null; height();
    HG.$$('[data-r]', el.pick).forEach(function (b) { var x = SC[b.dataset.r]; b.hidden = !x; if (x) $('b', b).textContent = HG.n(x.m) + 'm'; });
    dlg.classList.remove('on', 'off', 'plain', 'top'); el.to.textContent = ''; dlg.showModal(); dlg.focus(); await3(HG.world.able()); ahead3(0); size(); start('short');
    var id = ++turn, w = btn.closest('.walk'), pid = w && ($('#pst') || document.body).dataset.p, sid = w && w.id.slice(2);
    (w ? HG.getJSON(HG.B + '/data/p/' + pid + '.json').then(function (d) { var r = d.routes.filter(function (x) { return x.school === sid; })[0]; return { d: d, r: r, name: d.name, gate: r.name.replace(/등학교$/, '') + ' 정문' }; })
      : Promise.resolve().then(function () { var d = JSON.parse($('#locdata').textContent), b = $('#loc'); return { d: d, r: d, name: b.dataset.name, gate: b.dataset.gate }; }))
      .then(function (x) {
        if (id !== turn) return; R = x; who(w ? $('#pst') : $('#loc')); pts = R.r[which] || R.r.short; var ks = ['short', 'safe'].filter(function (k) { return SC[k] && R.r[k]; });
        var ways = ks.map(function (k) { return [R.r[k], SC[k]]; });
        T = HG.town(ways, R.d, el.src, function (ok) { if (id !== turn) return; T.up = 0; ahead3(0.2); if (ok) dlg.classList.add('on'); else { lost(); mend(id, ways, 3); } join(); }); T.ks = ks; ahead3(0.1); if (top) above(true);
      }).catch(function () { if (id === turn) { dlg.classList.add('plain'); await3(false); lost(); } });
    setTimeout(function () { if (id === turn && soon) await3(false); }, 12000);
    if (hand) {
      var may = function (E) { return E && typeof E.requestPermission === 'function' ? E.requestPermission() : Promise.resolve('granted'); };   /* 아이폰은 권한을 요청해야 함 */
      Promise.all([may(window.DeviceMotionEvent), may(window.DeviceOrientationEvent)]).then(function (s) {
        if (id !== turn || s.indexOf('denied') >= 0) return tapOnly(id);
        window.addEventListener('devicemotion', feel); window.addEventListener('deviceorientation', face);
        hint = setTimeout(function () { if (!n && !auto) el.sub.textContent = '걸음이 인식되지 않으면 화면을 두드려 주세요.'; }, 6000);
      }, function () { tapOnly(id); });
    }
  }
  /* 도로와 건물을 받으면 3D 거리를 세움(10의 HG.world). 준비되는 동안에는 준비 중이라고 알리고, 12초가 지나도 끝나지 않으면 2D로 그린 거리에서 먼저 걷게 함. 3D는 준비되는 대로 바꿈 */
  function await3(on) { soon = on; dlg.classList.toggle('wait', on); saw = ''; }
  function ahead3(v) { el.wait.style.setProperty('--v', v); }
  function join() {
    if (leave3) leave3(); if (!HG.world.able()) return await3(false);
    leave3 = HG.world.open(dlg, T, function (W, again) {
      W3 = W; await3(!W && !!again); $('.rh-key em.fake', dlg).textContent = W ? '외벽과 나무, 자동차는 실제와 다릅니다.' + (T.fill || T.made ? ' 지도에 없는 건물은 임의로 세웠습니다.' : '') : ''; $('.rh-key p.fake', dlg).textContent = W ? '외벽과 나무, 자동차' + (T.fill || T.made ? ', 일부 건물은' : '는') + ' 실제와 다릅니다.' : ''; if (W) T.up = 1; if (dlg.open) size();
    }, function (v) { ahead3(0.2 + 0.8 * v); });
  }
  /* 시작 화면의 ‘GenRank.com API에서 받은 데이터’: 걸어갈 학원의 이름과 이번 주 추천한 AI의 수 */
  function who(e) { $('.rh-key small', dlg).textContent = R.name + (e && e.dataset.ai ? ', ' + e.dataset.ai : ''); }
  /* 도로와 건물을 받지 못했으면 걷는 동안 6초마다 세 번까지 다시 받음. 받으면 걷던 자리에 거리를 세움 */
  function mend(id, ways, left) {
    setTimeout(function () {
      if (id !== turn) return; var U = HG.town(ways, R.d, el.src, function (ok) {
        if (id !== turn) return; if (!ok) { if (left > 1) mend(id, ways, left - 1); return; }
        U.ks = T.ks; U.up = 0; T = U; dlg.classList.remove('off'); dlg.classList.add('on'); if (leave3) leave3.swap(T); if (!n) start(which);
      });
    }, 6000);
  }
  function lost() { if (dlg.classList.contains('off')) return; dlg.classList.add('off'); if (!n) el.sub.textContent = HG.NOTE.rehFail; }      /* 도로와 건물을 받지 못하면 경로와 위험도만 그리며 계속 진행 */
  function tapOnly(id) { if (id === turn && !n) say('idle', '화면을 두드리면 앞으로 걸어갑니다', '동작 센서를 허용하면 걸음을 자동으로 인식합니다.'); }
  function shut() {
    turn++; cancelAnimationFrame(raf); raf = 0; clearTimeout(hint); window.removeEventListener('devicemotion', feel); window.removeEventListener('deviceorientation', face);
    if (window.speechSynthesis) try { speechSynthesis.cancel(); } catch (e) {}
    if (m) { try { m.remove(); } catch (e) {} m = null; } if (T && T.stop) T.stop(); if (leave3) leave3(); leave3 = W3 = null; await3(false); ready = false; el.map.innerHTML = el.src.innerHTML = '';
    if (opener) opener.focus({ preventScroll: true });      /* 닫으면 처음 누른 버튼으로 초점을 되돌림(같은 버튼이 그림 안과 아래에 있음) */
  }
  function start(r) {                                /* 정문에서 다시 시작 */
    which = SC[r] ? r : 'short'; L = SC[which]; X = HG.crossings(L); if (R) pts = R.r[which] || R.r.short;
    g = gs = G = n = ph = view = xi = close = 0; brg = null; saw = ''; held = seenL = done = false; car = null; turned = 0; turnBack = 0; kind = ''; was = 0; next = 0; leave(); self(false);
    HG.$$('[data-r]', el.pick).forEach(function (b) { var on = b.dataset.r === which, x = SC[b.dataset.r]; b.setAttribute('aria-pressed', on); if (x) $('b', b).textContent = HG.n(x.m) + 'm'; });
    var bar = $('.rt[data-r="' + which + '"] .bar', from); el.bar.firstChild.className = 'bar' + (which === 'safe' ? ' safe' : ''); el.bar.firstChild.innerHTML = (bar ? bar.innerHTML : '') + '<s></s>'; el.me = $('s', el.bar);      /* 경로 비교에서 본 막대를 그대로 가져와 지금 위치를 표시 */
    el.look.hidden = el.end.hidden = true; dlg.dataset.k = 'idle'; if (ready) layers();
    var first = SC.safe ? (which === 'short' ? '먼저 최단경로입니다. ' : '이번에는 안전경로입니다. ') : '';
    if (hand) say('idle', '휴대폰을 들고 제자리에서 걸어 보세요', first + '한 걸음 걸을 때마다 화면에서는 열 걸음을 갑니다. 화면을 두드려도 됩니다. 옆으로 밀면 주변이 보입니다.');
    else say('idle', '스페이스바를 누르면 앞으로 걸어갑니다', first + '한 번 누를 때마다 열 걸음을 갑니다. 화면을 클릭해도 됩니다. 옆으로 끌면 주변이 보입니다.');
    if (!raf) raf = requestAnimationFrame(loop);
  }
  function self(on) { auto = on; next = 0; if (el.auto) el.auto.innerHTML = on ? HG.icon('pause') + '일시정지' : HG.icon('play') + '자동 재생'; }
  function say(k, a, b) { el.board.className = 'board ' + k; el.now.textContent = a; el.sub.textContent = b || ''; dlg.dataset.k = k; dlg.style.setProperty('--bh', el.board.offsetHeight + 'px'); }
  function real(d) { return d * L.m / L.len; }                                 /* 그림의 거리 → 실제 거리(m) */
  function limit() { return xi < X.length ? Math.max(0, X[xi][0] - 3) : L.len; }   /* 이동할 수 있는 한계: 아직 확인하지 않은 횡단보도 앞 또는 학원 */
  function step() {
    if (done || soon || !el.pic.hidden) return;
    if (stage === 'hide') { if (performance.now() - since > 1400) edge(); return; }      /* 주차된 차에 가려졌을 때: 한 걸음 나와서 다시 확인. 휴대폰을 내리는 동작이 걸음으로 세어지지 않게 조금 기다림 */
    if (held) { if (navigator.vibrate) try { navigator.vibrate(20); } catch (e) {} el.look.classList.remove('nudge'); void el.look.offsetWidth; el.look.classList.add('nudge'); return; }   /* 좌우를 확인하기 전에는 걸어도 이동하지 않음 */
    n++; G = Math.min(limit(), G + PACE * L.len / L.m);
  }
  /* 신호등 없는 횡단보도 앞에서 멈추면 화면이 사람의 눈으로 바뀜(10의 HG.eye). 차는 첫 번째 횡단보도에서는 왼쪽(주차된 차 뒤), 다음에는 오른쪽에서 번갈아 나옴.
     진행 순서(stage)  left 왼쪽을 봄 → tall 어른 눈높이에서 오는 차가 보임 → hide 아이 눈높이로 내려가면 가려짐 → stop 한 걸음 나오면 다시 보이고, 차가 멈춤 → right 오른쪽을 봄 → 건넘
     어른 눈높이는 처음 만나는 횡단보도에서만 보여 주고, 그다음부터는 아이 눈높이에서 시작함 */
  function hold() {
    held = true; seenL = false; base = head; car = { side: xi % 2 ? 1 : -1, t: -1 }; dlg.classList.toggle('sense', sense);
    var z = taught ? CHILD : ADULT; E = { i: xi, W: Math.max(5.5, X[xi][1]), side: car.side, gap: car.side < 0 ? 2.6 : 0, van: null, x: -0.35, to: -0.35, z: z, eye: z, yaw: 0, mark: 0, ghost: 0, k: 0 };      /* k: 걷는 시점(0)에서 횡단보도 앞에 선 시점(1)으로 옮겨 감 */
    dlg.classList.add('eye'); HG.buzz([200, 80, 200], 660, 2); HG.speak('멈추세요. 왼쪽을 보세요.');
    at('left', 'cross', '멈추세요. 왼쪽을 보세요', sense ? '휴대폰을 왼쪽으로 돌리면 화면도 함께 움직입니다.' : hand ? '왼쪽 버튼을 누르세요.' : '왼쪽 버튼이나 ← 키를 누르세요.');
  }
  function at(st, k, a, b, act) {      /* 다음 단계로: 안내판의 문구와 버튼을 바꿈 */
    stage = st; since = performance.now(); say(k, a, b); el.look.hidden = st !== 'left' && st !== 'right'; el.do.hidden = !act; if (act) el.do.textContent = act; el.shot.hidden = !(st === 'hide' && E.hid);
    var q = HG.$$('button', el.look); q[0].className = seenL ? 'ok' : 'now'; q[1].className = seenL ? 'now' : '';      /* 지금 볼 방향은 초록색, 확인한 방향은 흰색 */
  }
  function peek(d) { turned = d * (E ? 71 : 62); turnBack = performance.now() + 1100; }     /* 버튼이나 화살표 키를 누르면 그쪽을 보고 돌아옴 */
  function lower() { if (stage === 'tall') hide(); }
  function hide() {
    taught = true; E.eye = CHILD; if (E.van === null) E.van = 10; E.hid = HG.eye.seen({ W: E.W, x: E.to, z: CHILD, van: 10, gap: 2.6 }) < 0.05;      /* 키가 137cm를 넘으면 주차된 차 위로 차가 보임 */
    if (E.hid) { HG.buzz([260, 90, 260], 420, 2); HG.speak('아이 눈에는 차가 보이지 않습니다. 한 걸음 나와서 다시 멈추세요.'); }
    at('hide', E.hid ? 'hot' : 'cross', E.hid ? '아이 눈에는 보이지 않습니다' : '아이 눈에도 조금 보입니다', E.hid ? '주차된 차에 가렸습니다. 한 걸음 나와서 다시 멈추세요.' : '주차된 차 위로 보입니다. 한 걸음 나와서 다시 확인하세요.', '한 걸음 나오기');
  }
  function edge() { n++; E.to = 1.95; come(); at('stop', 'cross', '이제 보입니다. 기다리세요', '차가 멈출 때까지 건너지 않습니다. 연습용 자동차입니다.'); }
  function come() { car.t = 0; E.from = E.van === null ? 24 : E.van; HG.speak('차가 멈출 때까지 기다리세요.'); }
  function looking(now) {
    var d = turned || (sense ? Math.max(-80, Math.min(80, off(head - base))) : 0);
    if (turned && (stage === 'tall' || stage === 'hide' || stage === 'stop')) turnBack = now + 500;      /* 버튼으로 볼 때는 확인이 끝날 때까지 그쪽을 계속 봄 */
    if (stage === 'left' && d <= -LOOK) {
      if (!E.gap) clear();
      else if (taught) hide();
      else { E.van = 11; HG.buzz([60], 520, 1); HG.speak('어른 눈에는 차가 보입니다. 휴대폰을 아이 눈높이까지 내려 보세요.'); lift(null);
        at('tall', 'cross', '어른 눈에는 차가 보입니다', sense ? '휴대폰을 아이 눈높이까지 내려 보세요.' : '버튼을 눌러 아이 눈높이로 낮춰 보세요.', '아이 눈높이로 보기'); }
    }
    else if (stage === 'right' && d >= LOOK) { if (car.side > 0) { come(); at('stop', 'cross', '차가 옵니다. 멈출 때까지 기다리세요', '연습용 자동차입니다.'); } else pass(); }
    else if (stage === 'stop' && car.t >= 1) { if (seenL) pass(); else clear(); }
  }
  function clear() { seenL = true; HG.buzz([60], 520, 1); HG.speak('이제 오른쪽을 보세요.'); at('right', 'cross', '이제 오른쪽을 보세요', car.side < 0 ? '왼쪽 차가 멈췄습니다.' : '왼쪽에는 차가 없습니다.'); }
  function pass() {
    held = false; xi++; HG.buzz([60, 60, 60], 780, 1); HG.speak('손을 들고 건너세요.');
    at('go', 'go', '손을 들고 건너세요', (car.side > 0 ? '오른쪽 차가 멈췄습니다. ' : '오른쪽에는 차가 없습니다. ') + (hand ? '제자리에서 걸으면 길을 건넙니다.' : '스페이스바를 누르면 길을 건넙니다.')); kind = 'go';
  }
  function leave() { E = null; stage = ''; dlg.classList.remove('eye'); el.do.hidden = el.shot.hidden = true; picture(null); }
  /* ‘이 장면 공유하기’: 같은 횡단보도를 어른 눈높이와 아이 눈높이로 위아래에 그린 그림(1080×1350)을 만들어 보여 줌. 가족에게 바로 공유하거나(send) 파일로 저장할 수 있음.
     다른 곳에 올려도 아이가 다니는 길이 드러나지 않도록, 그림에는 학교와 학원 이름을 넣지 않음 */
  function shoot() {
    var c = document.createElement('canvas'), x = c.getContext('2d'), P = T && T.walk[way()], o = P && P.zeb[E.i].o, cm = Math.round(CHILD * 100) + 12, sec = (HG.eye.FAR[cm - 100] * 3.6 / 30).toFixed(1), w = from.closest('.walk'), F = function (size, weight) { x.font = weight + ' ' + size + 'px "HG Sans",sans-serif'; };
    var put = function (s, y, size, col, weight) { do F(size, weight); while (x.measureText(s).width > 984 && (size -= 2) > 20); x.fillStyle = col; x.fillText(s, 48, y); };
    var sign = function (s, left, cy, size, bg, ink) { F(size, 700); var b = x.measureText(s).width + size * 1.1, h = size * 1.7; left = Math.max(28, Math.min(1052 - b, left === null ? 28 : left - b / 2)); x.fillStyle = bg; x.beginPath(); if (x.roundRect) x.roundRect(left, cy - h / 2, b, h, 12); else x.rect(left, cy - h / 2, b, h); x.fill(); x.fillStyle = ink; x.fillText(s, left + size * 0.55, cy + 2); };
    var view = function (y0, z, kid) {      /* 한쪽 그림: 너비 540, 높이 240으로 그려 두 배로 키움 */
      var s = document.createElement('canvas'), q = s.getContext('2d'), one = { W: E.W, gap: 2.6, van: 10, side: -1, mark: kid ? 0 : 1, ghost: kid ? 1 : 0 }, lens = { fov: 46, zoom: 2.7, hx: 0.45, hy: 0.52, z: z, tape: 3.4, k: way(), safe: which === 'safe', grow: 1, over: !!(W3 && o) }, r, a = -0.35;
      s.width = 1080; s.height = 480; q.setTransform(2, 0, 0, 2, 0, 0); if (o) { Object.assign(lens, { x: o[0] + o[2] * a, y: o[1] + o[3] * a, yaw: Math.atan2(o[3], o[2]) * 180 / Math.PI - 76, at: [E.i, one] }); }
      if (lens.over) x.drawImage(W3.shot(540, 240, 2, lens), 0, y0, 1080, 480);
      r = o ? HG.stroll(q, 540, 240, T, lens) : HG.eye(q, 540, 240, Object.assign(lens, one, { x: a, yaw: -76 }));
      x.drawImage(s, 0, y0); if (r.tag) sign(kid ? '가려진 차' : '오는 차', r.tag[0] * 2, y0 + Math.max(132, r.tag[1] * 2 - 42), 34, '#14202b', '#fff');
      sign((kid ? '아이 눈높이 ' : '어른 눈높이 ') + Math.round(z * 100) + 'cm', null, y0 + 56, 38, '#fff', '#14202b');
    };
    c.width = 1080; c.height = 1350; x.textBaseline = 'middle'; x.fillStyle = '#fff'; x.fillRect(0, 0, 1080, 1350);
    put('어른 눈에는 보이는 차가', 66, 46, '#45525e', 600); put('아이 눈에는 보이지 않습니다', 142, 74, '#14202b', 700); view(204, ADULT, 0); view(690, CHILD, 1); if (W3) { saw = ''; size(); }
    put('아이에게는 ' + sec + '초 전에야 보입니다', 1222, 48, '#d92d20', 700); put('어른에게는 7초 전부터 보이는 차입니다. 키 ' + cm + 'cm, 시속 30km 기준', 1274, 28, '#45525e', 400); put('학원 가는 길  leeminwoo1102.github.io/hakwon-gil', 1316, 28, '#45525e', 400);
    var url = w ? new URL(w.dataset.url, location.href).href.replace('#s-', '#walk-') : location.origin + HG.B + '/#walk';
    self(false); c.toBlob(function (b) { picture(new File([b], 'child-eye-view.jpg', { type: 'image/jpeg' }), '어른 눈에는 보이는 차가 아이 눈에는 보이지 않습니다. ' + (R && R.gate ? R.gate + '에서 ' + R.name + '까지 가는 길의 횡단보도입니다. ' : '') + url); }, 'image/jpeg', 0.9);
  }
  /* 만든 그림을 열고 닫음. 공유하기가 없는 브라우저에서는 컴퓨터이면 저장 버튼을, 휴대폰이면(메신저 안의 브라우저 등) 길게 누르라는 안내를 보여 줌 */
  function picture(file, text) {
    var img = $('img', el.pic), b = $('button', el.pic), was = !el.pic.hidden; if (img.src) URL.revokeObjectURL(img.src); el.pic.hidden = !file; pic = file && { files: [file], text: text };
    if (!file) { img.removeAttribute('src'); if (was && !el.shot.hidden) el.shot.focus({ preventScroll: true }); return; }
    var can = navigator.canShare && navigator.canShare({ files: [file] }); img.src = URL.createObjectURL(file); b.hidden = !can && hand; b.textContent = can ? '가족에게 공유하기' : '그림 저장하기'; b.dataset.pic = can ? 'send' : 'save'; b = b.hidden ? el.pic : b; $('p', el.pic).textContent = !can && hand ? '그림을 길게 누르면 저장할 수 있습니다.' : ''; b.focus({ preventScroll: true });
  }
  function send(b) {
    if (b.dataset.pic === 'send') return navigator.share(pic).catch(function () {});
    var a = document.createElement('a'); a.href = $('img', el.pic).src; a.download = pic.files[0].name; a.click(); b.textContent = '그림을 저장했습니다';
  }
  /* 눈높이, 앞으로 나온 거리, 차의 위치를 조금씩 바꿈. 길을 다 건너면 다시 걷는 시점으로 돌아감 */
  function eyes(dt, want) {
    var x = X[E.i], q = held ? 0 : Math.max(0, Math.min(1, (g - x[0] + 3) / (x[1] + 3))), ease = function (k) { return 1 - Math.exp(-dt * (calm ? 60 : k)); }, left = stage === 'tall' || stage === 'hide' || (stage === 'stop' && car.side < 0), over = !held && g > x[0] + x[1] - 0.6;
    E.z += (E.eye - E.z) * ease(3.4); E.x += (E.to + (E.W + 1.2 - E.to) * q - E.x) * ease(5);
    var see = stage === 'stop' && car.side > 0 ? Math.max(34, Math.min(72, Math.atan2(4.9 + E.van, E.W * 0.75 - E.x) * 180 / Math.PI + 4)) : left ? Math.max(-78, Math.min(-68, want || -71)) : held ? want : 0; E.yaw += (see - E.yaw) * ease(6);      /* 차가 오는 동안에는 차를 따라 봄. 왼쪽을 볼 때는 조금만 돌려도 오는 차가 화면 안에 들어오게 함 */
    if (car.t >= 0) E.van = E.from * Math.pow(1 - car.t, 2.2); else if (E.van !== null) E.van += (7.6 - E.van) * ease(0.9);
    E.mark += ((left && !(stage === 'hide' && E.hid) && car.t < 1 ? 1 : 0) - E.mark) * ease(7); E.ghost += ((stage === 'hide' && E.hid && E.z < CHILD + 0.06 ? 1 : 0) - E.ghost) * ease(7);
    E.k = Math.max(0, Math.min(1, E.k + dt / (calm ? 0.01 : 0.6) * (over ? -1 : 1))); if (over) { dlg.classList.remove('eye'); if (!E.k) E = null; }
  }
  function off(a) { return ((a % 360) + 540) % 360 - 180; }
  function end() {
    done = true; self(false); var two = SC.safe && SC.short, w = from.closest('.walk') || $('#example .walk'), a = w && $('a[href*="/go/"]', w), mine = $('form#find');      /* mine: 첫 화면의 예시 경로를 걸은 뒤에는 우리 아이 학교 검색으로 이어짐 */
    HG.buzz([80, 60, 80], 880, 2); HG.speak('도착했습니다.'); say('done', '도착했습니다', (R && R.name ? R.name + '까지 ' : '') + HG.n(L.m) + 'm를 걸었습니다.');
    var near = which === 'safe' && SC.short ? SC.short : null, row = function (t, v, cls) { return '<div><dt>' + t + '</dt><dd' + (cls ? ' class="' + cls + '"' : '') + '>' + v + '</dd></div>'; };
    el.end.innerHTML = '<h2>' + (which === 'safe' ? '안전경로' : '최단경로') + '로 ' + HG.n(L.m) + 'm를 걸었습니다</h2><dl>' + row('사고 위험 구간', L.l3 + 'm' + (near ? ' <small>최단경로 ' + near.l3 + 'm</small>' : ''), L.l3 ? 'bad' : 'good') + row('신호등 없는 횡단보도', L.x.length + '곳' + (near ? ' <small>최단경로 ' + near.x.length + '곳</small>' : ''), L.x.length ? '' : 'good') + (L.b ? row('확인이 필요한 큰길', L.b.length + '곳') : '') + (which === 'safe' && more ? row('최단경로보다', more + 'm 더 걷기') : '') + '</dl>' +
      (two ? '<button type="button" class="btn pri big" data-r="' + (which === 'safe' ? 'short' : 'safe') + '">' + (which === 'safe' ? '최단경로로 걸어 보기' : '안전경로로 걸어 보기') + '</button>' : '') +
      (mine ? '<button type="button" class="btn" data-mine>우리 아이 학교 검색하기</button>' : '<a class="btn" href="' + HG.B + '/go/' + (a ? a.getAttribute('href').replace(/^[^?]*/, '') : '') + '">밖에서 아이와 함께 걷기</a>') +
      (w ? '<button type="button" class="btn" data-send>가족에게 이 경로 공유하기</button>' : '');
    if (mine) $('[data-mine]', el.end).addEventListener('click', function (e) { e.stopPropagation(); opener = $('#q'); dlg.close(); var at = mine.getBoundingClientRect(); if (at.top < 0 || at.bottom > window.innerHeight) mine.scrollIntoView({ block: 'start', behavior: calm ? 'auto' : 'smooth' }); });
    var out = $('[data-send]', el.end); if (out) out.addEventListener('click', function (e) { e.stopPropagation(); HG.sendWalk(out, w); });      /* 이벤트 전파를 막지 않으면 학교 페이지의 ‘결과 공유하기’(3)도 함께 실행됨 */
    el.end.hidden = false;
  }

  /* 프레임마다 실행: 걸은 만큼 이동하고, 보는 방향으로 회전하고, 차를 움직임 */
  function loop(now) {
    raf = requestAnimationFrame(loop);
    var dt = was ? Math.min(0.1, (now - was) / 1000) : 0; was = now;
    if (auto && !done && now > next) {
      if (!held) { step(); next = now + 420; }
      else if (stage === 'left' || stage === 'right') { peek(seenL ? 1 : -1); next = now + 700; }
      else if (stage === 'tall' && now - since > 2600) lower();
      else if (stage === 'hide' && now - since > 3000) step();
    }
    if (turnBack && now > turnBack) { turnBack = 0; turned = 0; }
    gs += (G - gs) * (1 - Math.exp(-dt * 6)); g += (gs - g) * (1 - Math.exp(-dt * 6)); ph += (n - ph) * (1 - Math.exp(-dt * 9)); if (G - g < 0.05) g = gs = G;      /* 두 번 부드럽게 해서 걸음마다 덜컥거리지 않고 이어서 나아감 */
    if (car && car.t >= 0 && car.t < 1) car.t = Math.min(1, car.t + dt / 2.4);
    if (held) looking(now);
    else if (!done && n && xi < X.length && g >= limit() - 0.2) hold();
    if (!done && g >= L.len - 0.3) end();
    if (sense && !held && head !== null) base += off(head - base) * (1 - Math.exp(-dt / 1.4));      /* 걷는 동안에는 현재 보는 방향을 정면으로 삼음 */
    var want = sense && head !== null && base !== null ? Math.max(-75, Math.min(75, off(head - base))) : turned; if (turned) want = turned;
    if (E) { eyes(dt, want); want = 0; }      /* 사람의 눈으로 보는 동안 지도는 정면을 유지 */
    view += (want - view) * (1 - Math.exp(-dt * (calm ? 60 : 8)));
    var x = X[held ? xi : xi - 1], by = held || (x && xi && g < x[0] + x[1] + 4) ? 1 : 0; close += (by - close) * (1 - Math.exp(-dt * (calm ? 60 : 3)));      /* 횡단보도에서는 가까이서 내려다봄 */
    if (!held && !done && n) board(); el.tag.textContent = g > 1 ? Math.round(real(g) / SC.step).toLocaleString('ko-KR') + '걸음' : '';
    if (el.me) el.me.style.left = (100 * g / L.len).toFixed(1) + '%';
    draw(dt);
  }
  function board() {                                 /* 안내판의 문구(7의 HG.tellAt). 횡단보도를 건너는 동안에는 ‘손을 들고 건너세요’ */
    var x = xi && X[xi - 1], a;
    if (x && g < x[0] + x[1]) return;
    a = HG.tellAt(L, g); if (a[0] === 'done' || a[0] === 'cross') return;
    if ((a[0] === 'ok' || a[0] === 'clear') && T && T.level(T.walk[way()].at(g)) === 2) a[2] = '주황색으로 표시된 곳은 주의 구간입니다. ' + a[2];
    if (a[0] !== kind) { if (a[0] === 'hot') HG.buzz([300, 120, 300], 880, 2); else if (a[0] === 'near') HG.buzz([200], 660, 1); else if (a[0] === 'big') HG.buzz([120], 520, 1); if (a[3]) HG.speak(a[3]); kind = a[0]; }
    if (el.now.textContent !== a[1] || el.sub.textContent !== a[2]) say(a[0], a[1], a[2]);
  }
  function kidAt(x, y, h) {
    var sw = Math.cos(Math.PI * ph), up = Math.abs(Math.sin(Math.PI * ph)), set = function (q, v) { HG.$$(q, el.svg).forEach(function (e) { e.setAttribute('transform', 'translate(0,' + v.toFixed(2) + ')'); }); };
    el.kid.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)'; el.kid.style.setProperty('--h', h.toFixed(1) + 'px');
    set('.u', -3.4 * up); set('.f.a', -6 * Math.max(0, sw)); set('.f.b', -6 * Math.max(0, -sw)); set('.h.a', -5 * Math.max(0, -sw)); set('.h.b', -5 * Math.max(0, sw));
  }
  function draw(dt) {
    var w = dlg.clientWidth, h = dlg.clientHeight, kh = Math.max(84, Math.min(190, h * 0.15)) * (1 - 0.2 * close), sky = top && ready && !E; if (sky !== dlg.classList.contains('top')) { dlg.classList.toggle('top', sky); saw = ''; brg = null; }
    if (sky) { aerial(w, h, kh); plan(pts.length && T.walk[way()].at(g), brg + view); }
    else if (dlg.classList.contains('plain') && !E) flat(w, h, kh);
    else walk(dt, w, h);
  }
  function way() { return Math.max(0, T.ks.indexOf(which)); }
  function put(e, s) { if (e.textContent === s) return false; e.textContent = s; return true; }
  function plan(p, yaw) { HG.plan(mx, mini.clientWidth, mini.clientWidth, T, { k: way(), safe: which === 'safe', x: p[0], y: p[1], yaw: yaw }); }
  /* 아이 눈높이에서 걸어가며 보는 가상 공간(10의 HG.stroll). 횡단보도 앞에 서면(E) 그 자리에서 좌우를 살피는 시점으로 이어짐 */
  function walk(dt, w, h) {
    var tall = h > w, lens = { fov: tall ? 60 : 72, hx: tall ? 0.44 : 0.48, hy: tall ? 0.4 : 0.44, tape: Math.max(4, Math.min(6.4, h / 175)), top: h > 480 ? 108 : 66, rim: 10 }, z = CHILD, x = 0, y = 0, yaw = 0, k = E ? E.k * E.k * (3 - 2 * E.k) : 0, at = null, P = T && T.walk[way()], o, one = E && { W: E.W, gap: E.gap, van: E.van, side: E.side, mark: E.mark, ghost: E.ghost };
    if (P) {
      var p = P.at(g), a = P.at(Math.max(0, g - 2.5)), b = T.home && L.len - g < 9 ? T.goal : P.at(g + 8), dir = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI; x = p[0]; y = p[1];      /* 도착할 때는 학원 건물을 바라봄 */
      if (brg === null) brg = dir; else brg += off(dir - brg) * (1 - Math.exp(-dt * (calm ? 60 : 5))); yaw = brg + view;
      if (E) { o = P.zeb[E.i].o; x += (o[0] + o[2] * E.x - x) * k; y += (o[1] + o[3] * E.x - y) * k; yaw += off(Math.atan2(o[3], o[2]) * 180 / Math.PI + E.yaw - yaw) * k; z += (E.z - z) * k; lens.fov -= (tall ? 16 : 22) * k; at = [E.i, one]; }
      if (T.up < 1) T.up = Math.min(1, T.up + dt / (calm ? 0.01 : 0.7));      /* 건물을 받으면 땅에서 서서히 올라옴 */
    }
    var see = [w, h, x, y, z, yaw, lens.fov, ph, which, T ? T.v + (T.up || 0) : -1, dlg.dataset.k, E && [E.x, E.z, E.yaw, E.van, E.mark, E.ghost, stage, car.t >= 1]].map(function (v) { return typeof v === 'number' ? v.toFixed(3) : v; }).join(); if (see === saw) return; saw = see;
    if (soon) { cx.clearRect(0, 0, w, h); [el.lv, el.at, el.to].forEach(function (e) { put(e, ''); }); if (P) plan([x, y], yaw); return; }
    if (!W3) { var f = tune(dt, fine); if (f !== fine) { fine = f; setTimeout(size, 0); } }
    var bob = 0.025 * Math.abs(Math.sin(Math.PI * ph)) * (1 - 0.4 * k), r; if (W3 && P) W3.draw({ x: x, y: y, z: z + bob, yaw: yaw, fov: lens.fov, hx: lens.hx, hy: lens.hy, k: way(), at: at, dt: dt }); r = !T && E ? HG.eye(cx, w, h, Object.assign(lens, one, { x: E.x, z: z = E.z, yaw: E.yaw, fov: tall ? 44 : 50 })) : HG.stroll(cx, w, h, T || { bld: [], road: [], prop: [], cell: [], walk: [{ way: [], zeb: [], lit: [], big: [], mark: [] }], grid: [0, 0] }, Object.assign(lens, { k: T ? way() : 0, safe: which === 'safe', x: x, y: y, z: z + bob, yaw: yaw, at: at, over: !!W3, grow: T ? 1 - Math.pow(1 - (T.up || 0), 3) : 1 })); var t = E && k > 0.6 ? r.tag : null, left = E && (stage === 'tall' || stage === 'hide' || (stage === 'stop' && car.side < 0));
    put(el.lv, '눈높이 ' + Math.round(z * 100) + 'cm'); el.lv.style.top = r.hy + 'px';
    put(el.at, !t || t[0] < 10 || t[0] > w - 56 ? '' : stage === 'hide' && E.hid ? (E.ghost > 0.5 ? '가려진 차' : '') : car.t >= 1 ? '멈춘 차' : left || car.t >= 0 ? '오는 차' : ''); if (t) el.at.style.transform = 'translate(' + t[0].toFixed(1) + 'px,' + t[1].toFixed(1) + 'px) translate(-50%,-100%)';
    /* 추천 학원이 있는 방향과 남은 거리. 학원이 화면 밖에 있으면 그쪽 가장자리에 화살표와 함께 표시. 시작 안내(key)가 옆에 있는 넓은 화면에서는 안내에 가리지 않게 함 */
    var far = P ? Math.round(real(L.len - g)) : 0, q = P && k < 0.3 && !done && R.name && far > 8 ? r.at([T.goal[0], T.goal[1], 2.4]) || [off(Math.atan2(T.goal[1] - y, T.goal[0] - x) * 180 / Math.PI - yaw) < 0 ? -1e4 : 1e4, 1e4] : null;
    if (put(el.to, q ? R.name + ' ' + HG.n(far) + 'm' : '')) wide = el.to.offsetWidth || wide;
    if (q) {
      var lo = wide / 2 + 10, hi = w - wide / 2 - 66, ty = Math.max(r.hy - 78, Math.min(r.hy - 24, q[1])), key = el.key, x0 = key.offsetLeft, x1 = x0 + key.offsetWidth;
      if (dlg.dataset.k === 'idle' && key.offsetTop < ty && x1 - x0 < w * 0.7) { if (x0 < w - x1) lo += x1; else hi = Math.min(hi, x0 - wide / 2 - 10); }
      var tx = Math.max(lo, Math.min(hi, q[0])); if (ty - 36 < mapAt[2] && tx - wide / 2 < mapAt[1] + 8 && tx + wide / 2 > mapAt[0]) tx = Math.min(w - wide / 2 - 50, mapAt[1] + 8 + wide / 2);      /* ‘위에서 보기’ 지도와 겹치면 그 옆으로 */
      el.to.dataset.side = q[0] < lo ? -1 : q[0] > hi ? 1 : ''; el.to.style.transform = 'translate(' + tx.toFixed(1) + 'px,' + ty.toFixed(1) + 'px) translate(-50%,-100%)';
    }
    if (P) plan([x, y], yaw);
  }
  /* 위에서 보기: 첫 화면과 같은 3D 지도에서 아이 뒤를 따라감 */
  function aerial(w, h, kh) {
    var f = g / L.len, k = 1 / L.len, here = K.along(pts, f, R.d.lat), a = K.along(pts, Math.max(0, f - 10 * k), R.d.lat), c = K.along(pts, Math.min(1, f + 22 * k), R.d.lat), kx = Math.cos(R.d.lat * Math.PI / 180);
    var b = Math.atan2((c[0] - a[0]) * kx, c[1] - a[1]) * 180 / Math.PI; if (brg === null) brg = b; else brg += off(b - brg) * 0.07;
    var t = (brg + view) * Math.PI / 180, ahead = 6 + 9 * Math.abs(view) / 62, zoom = 17.75 + 1.4 * close + Math.log2(Math.min(w, h * 0.6) / 390);
    var see = [g, brg + view, zoom, w, h].map(function (v) { return v.toFixed(2); }).join();
    if (see !== saw) { saw = see; m.jumpTo({ center: [here[0] + Math.sin(t) * ahead / (111320 * kx), here[1] + Math.cos(t) * ahead / 110540], bearing: brg + view, zoom: zoom, pitch: 62 - 15 * close, padding: { top: Math.round(h * 0.2), bottom: 0, left: 0, right: 0 } }); }
    if (car && car.t !== car.was) { car.was = car.t; m.getSource('car').setData(carAt()); }
    var q = m.project(here); kidAt(q.x, q.y, kh);
  }
  /* 학원 데이터를 받지 못했을 때: 원근법으로 그린 길 하나. 위험 구간과 횡단보도는 실제 거리에 맞춰 표시 */
  function flat(w, h, kh) {
    var W = Math.min(w, h * 0.75), H = h * 0.33, C = (h * 0.7 - H) * 9, F = W * 0.62, sx = w / 2 - Math.tan(view * Math.PI / 180) * F, s, y = function (z) { return H + C / z; };
    var slab = function (s0, s1, half, col) { var z0 = Math.max(2.2, s0 - g + 9), z1 = s1 - g + 9; if (z1 <= 2.2) return; var a = half * F / z0, b = half * F / z1; cx.fillStyle = col; cx.beginPath(); cx.moveTo(sx - a, y(z0)); cx.lineTo(sx + a, y(z0)); cx.lineTo(sx + b, y(z1)); cx.lineTo(sx - b, y(z1)); cx.fill(); };
    cx.fillStyle = ROAD; cx.fillRect(0, 0, w, h);
    for (s = Math.floor((g + 110) / 5) * 5; s > g - 9; s -= 5) if (s >= 0 && s < L.len) slab(s, Math.min(L.len, s + 4.8), 2.6, which === 'safe' ? SAFE : PAVE);
    L.hot.slice().reverse().forEach(function (x) { if (x[0] < g + 110) slab(x[0], Math.min(x[1], g + 110), 2.6, HOT); });
    L.x.forEach(function (x) { if (x[0] > g + 110) return; slab(x[0], x[0] + x[1], 5.2, ROAD); for (var i = 0; i + 0.9 <= x[1]; i += 1.8) slab(x[0] + i, x[0] + i + 0.9, 4.8, '#fff'); });
    kidAt(w / 2, h * 0.7, kh * 1.15);
  }

  /* 동네 3D 지도. 걷는 길은 낮은 보도, 위험 구간은 빨간색, 신호등 없는 횡단보도는 흰 줄무늬로 표시 */
  function poly(p, c, prop) { var kx = 111320 * Math.cos(R.d.lat * Math.PI / 180), q = p.map(function (v) { return [c[0] + v[0] / kx, c[1] + v[1] / 110540]; }); q.push(q[0]); return { type: 'Feature', properties: prop, geometry: { type: 'Polygon', coordinates: [q] } }; }
  function box(c, d, a0, a1, b0, b1, prop) { var u = [d[0], d[1]], v = [d[1], -d[0]]; return poly([[a0, b0], [a1, b0], [a1, b1], [a0, b1]].map(function (p) { return [u[0] * p[0] + v[0] * p[1], u[1] * p[0] + v[1] * p[1]]; }), c, prop); }   /* d: 진행 방향, v: 그 오른쪽 */
  function dirAt(s) { var a = K.along(pts, Math.max(0, s - 3) / L.len, R.d.lat), b = K.along(pts, Math.min(L.len, s + 3) / L.len, R.d.lat), x = (b[0] - a[0]) * Math.cos(R.d.lat * Math.PI / 180) * 111320, y = (b[1] - a[1]) * 110540, l = Math.hypot(x, y) || 1; return [x / l, y / l]; }
  function fc(f) { return { type: 'FeatureCollection', features: f || [] }; }
  function carAt() {                                 /* 자동차: 해당 차로로 다가와 횡단보도 앞에 멈춤. 왼쪽 차는 가까운 차로, 오른쪽 차는 먼 차로. 아이 그림이 실제보다 크므로 자동차도 1.5배로 표시 */
    var x = X[held ? xi : xi - 1]; if (!car || car.t < 0 || !x) return fc();
    var c = K.along(pts, (x[0] + x[1] / 2) / L.len, R.d.lat), d = dirAt(x[0] + x[1] / 2), e = 1 - Math.pow(1 - car.t, 2.2), s = car.side, near = 7.5 + 34 * (1 - e), lane = s < 0 ? -x[1] * 0.22 : x[1] * 0.22;
    var A = function (p, q, b0, b1, prop) { return box(c, d, lane + p, lane + q, s < 0 ? -near - b1 : near + b0, s < 0 ? -near - b0 : near + b1, prop); };
    return fc([A(-1.9, 1.9, 0, 8.6, { b: 0.6, h: 2.9, c: '#ffffff' }), A(-1.65, 1.65, 2.3, 7.8, { b: 2.9, h: 4.7, c: '#15171a' }), A(-1.65, -0.8, -0.16, 0.1, { b: 1.4, h: 2.3, c: '#ffe9a8' }), A(0.8, 1.65, -0.16, 0.1, { b: 1.4, h: 2.3, c: '#ffe9a8' })]);
  }
  function layers() {
    var lat = R.d.lat, rib = K.ribbons(pts, which === 'safe' ? SAFE : PAVE, lat, 4.6), bars = [];
    L.x.forEach(function (x) { var c = K.along(pts, x[0] / L.len, lat), d = dirAt(x[0] + x[1] / 2); bars.push(box(c, d, -0.5, x[1] + 0.5, -5.4, 5.4, { h: 0.9, c: ROAD })); for (var i = 0; i + 0.9 <= x[1]; i += 1.8) bars.push(box(c, d, i, i + 0.9, -4.8, 4.8, { h: 1.0, c: '#ffffff' })); });
    m.getSource('way').setData(rib.base); m.getSource('hot').setData(rib.hot); m.getSource('zeb').setData(fc(bars)); m.getSource('car').setData(fc());
  }
  function model(id) {
    var gate = pts[0], dest = pts[pts.length - 1], own;
    try { own = m = K.map({ container: el.map, style: K.style(true), center: [gate[0], gate[1]], zoom: 17.5, pitch: 62, interactive: false, pixelRatio: Math.min(2, window.devicePixelRatio || 1) }); } catch (e) { return above(false); }
    m.on('load', function () {
      if (id !== turn || m !== own) return;
      m.addSource('cells', { type: 'geojson', data: K.cells(R.d, { 3: 14, 2: 6 }, 2) });
      m.addLayer({ id: 'cells', type: 'fill', source: 'cells', paint: { 'fill-color': ['get', 'c'], 'fill-opacity': 0.34 } }, 'bld-shade'); m.addLayer({ id: 'cells-edge', type: 'line', source: 'cells', paint: { 'line-color': '#ffffff', 'line-width': 1.4 } }, 'bld-shade');
      [['way', ['get', 'c'], 0.8], ['hot', HOT, 0.85], ['zeb', ['get', 'c'], ['get', 'h']], ['car', ['get', 'c'], ['get', 'h']]].forEach(function (x) {
        m.addSource(x[0], { type: 'geojson', data: fc() });
        m.addLayer({ id: x[0], type: 'fill-extrusion', source: x[0], paint: Object.assign({ 'fill-extrusion-color': x[1], 'fill-extrusion-height': x[2] }, x[0] === 'car' ? { 'fill-extrusion-base': ['get', 'b'] } : {}) });
      });
      m.addLayer({ id: 'cells-box', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.34 } });
      ['road-name', 'poi'].forEach(function (q) { if (m.getLayer(q)) m.setLayoutProperty(q, 'visibility', 'none'); });
      K.sign(m, dest, HG.esc(R.name), 'dest'); K.sign(m, gate, HG.esc(R.gate), 'gate flag', { anchor: 'left', offset: [34, -34] }); K.gild(m, [R.d.lon, R.d.lat]); ready = true; layers();      /* 정문에는 아이가 서 있으므로 이름은 그 오른쪽에 */
    });
  }

  /* 센서 */
  var pace = null, lift = HG.lift();
  function feel(e) {
    var q = e.accelerationIncludingGravity, v = HG.rising(e), t = e.timeStamp || performance.now();
    if (!q || q.x === null || q.x === undefined) return;
    pace = pace || { rest: null, m: 0, top: 2, up: false, last: 0 };
    if (v === null) { var s = Math.hypot(q.x, q.y, q.z); pace.rest = pace.rest === null ? s : pace.rest + (s - pace.rest) * 0.06; v = s - pace.rest; }      /* 중력을 뺀 가속도를 주지 않는 기기에서는 높이를 어림할 수 없으므로 버튼으로만 낮춤 */
    if (lift(e) < -0.08 && stage === 'tall') lower();
    pace.m += (v - pace.m) * 0.4; pace.top = Math.max(pace.m, pace.top * 0.996);
    var hi = Math.max(0.8, pace.top * 0.45);
    if (!pace.up && pace.m > hi) { pace.up = true; if (t - pace.last > 300) { pace.last = t; if (!auto) step(); } }
    else if (pace.up && pace.m < hi * 0.5) pace.up = false;
  }
  function face(e) {                                 /* 휴대폰이 향한 방위(북쪽 0도, 오른쪽으로 돌면 증가). 눕혀 들거나 세워 들어도 같은 방향이 나오도록 화면 뒤쪽과 위쪽 방향을 더해 계산 */
    if (e.alpha === null || e.alpha === undefined) return;
    var r = Math.PI / 180, sa = Math.sin(e.alpha * r), ca = Math.cos(e.alpha * r), sb = Math.sin(e.beta * r), cb = Math.cos(e.beta * r), sc = Math.sin(e.gamma * r), cc = Math.cos(e.gamma * r);
    head = Math.atan2(-(ca * sc + sa * sb * cc) - sa * cb, -(sa * sc - ca * sb * cc) + ca * cb) / r; if (base === null) base = head; sense = true;
  }
  all.forEach(function (b) { b.addEventListener('click', function () { open(b); }); ['pointerenter', 'touchstart', 'focus'].forEach(function (k) { b.addEventListener(k, function () { HG.world.early(); }, { passive: true, once: true }); }); });
  /* 주소 끝에 #walk를 붙이면 시뮬레이션부터 시작. 학원 페이지에서 #walk-학교를 붙이면 그 학교에서 가는 길부터 시작(‘이 장면 공유하기’로 공유하는 주소) */
  var at0 = /^#walk(?:-(\w+))?$/.exec(location.hash);
  if (at0) setTimeout(function () {
    var w = at0[1] && document.getElementById('s-' + at0[1]), b; if (w && w.tagName === 'DETAILS') w.open = true;
    b = (w ? HG.$$('.feel', w) : all).filter(function (b) { return b.offsetParent; })[0]; if (b && !(dlg && dlg.open)) open(b);
  }, 300);
})();

/* ===== 10. 아이 눈높이: 어른 눈에 보이는 차가 아이 눈에는 보이지 않습니다 ===== */
/* 신호등 없는 횡단보도 앞에 선 사람의 눈으로 본 거리를 원근법으로 그립니다(라이브러리를 사용하지 않음). 어른 눈높이(150cm)에서는 주차된 차 위로 오는 차가 보이지만,
   초등학교 1학년 눈높이(110cm)로 내려가면 그 차가 가려집니다. 아이 눈높이로 걸어 보기(9)의 횡단보도와 첫 화면의 #eye에서 사용합니다.
   - 횡단보도의 위치, 방향, 길이와 주변 건물은 실제 경로의 값입니다(OpenStreetMap). 자동차 두 대는 연습용이고, 치수는 실제 차와 같습니다(승용차 높이 145cm, 승합차 199cm).
   - HG.eye(cx, w, h, S)  S에 적은 위치와 눈높이에서 본 장면을 그림. 단위는 m이고, x는 건너가는 방향, y는 오른쪽, z는 위. 원점은 횡단보도가 시작되는 곳
       W 횡단보도 길이 · bld 주변 건물 [{p: [[x, y]…], h}] · way 건넌 뒤에 이어지는 경로 · x, y, z 눈의 위치 · yaw 보는 방향(정면 0도, 왼쪽이 음수) · van 오는 차에서 정지선까지의 거리(없으면 차도 없음) · side 차가 오는 쪽
       kid 횡단보도 앞에 서 있는 아이 [키, 주차된 차 위로 비치는 진하기] · gap 주차된 차의 앞 범퍼 위치(0이면 없음), room 그 앞의 빈자리에 빗금을 그릴 길이(m) · mark, ghost 오는 차의 윤곽선과, 가려졌을 때의 점선(진하기) · tape 키 재기 자(1cm를 몇 px로 그릴지), top 자가 시작하는 높이, rim 자의 오른쪽에 남길 폭(px)
   - HG.eye.seen(S)       눈에서 오는 차의 앞모습까지 직선을 이어, 주차된 차에 막히지 않는 비율을 계산(0이면 전혀 보이지 않음). 두 점 사이가 막히는지는 HG.eye.blocked(A, B, gap)
     화면의 숫자(33%, 0%)와 ‘운전자에게도 아이가 보이지 않습니다’는 tests/eye_check.py에서 이 두 함수로 확인 */
(function () {
  'use strict';
  var HG = window.HG, $ = HG.$, SKY = '#ccd8e0', LAND = '#96948f', WALK = '#b5aa9d', ROAD = '#34363a', LINE = '#f1efe9', EDGE = '#dfa313', SIGN = '#ffd23d', TACT = '#eab02d', SAFE = '#00a067', INK = '#14202b', TILE = '#b5aa9d', GLASS = '#14161a', PANE = '#4b637a', WALLS = ['#e2d9c8', '#b57a5c', '#e9e6de', '#c9ccce', '#dccbaa', '#e5dfd3'] /* 3D 거리(street3d)와 같은 계열의 외벽: 타일, 벽돌, 페인트, 석재 */, NEAR = 0.22, MAX = 130, SHOP = ['#f4f4f0', '#33373c', '#7a8087', '#d4d6d8'];
  function mix(a, b, t) { var p = parseInt(a.slice(1), 16), q = parseInt(b.slice(1), 16), o = '#'; [16, 8, 0].forEach(function (s) { o += ('0' + Math.round(((p >> s) & 255) * (1 - t) + ((q >> s) & 255) * t).toString(16)).slice(-2); }); return o; }
  /* 자동차는 앞 범퍼에서부터의 거리(m)마다 자른 단면으로 만듦. 단면은 문턱, 허리, 어깨, 창 아래, 지붕 모서리, 지붕 가운데의 [폭의 절반, 높이].
     pane [거리의 칸, 단면의 칸]은 유리, lamp는 전조등, mouth는 공기 흡입구, tail은 뒷등 */
  function rib(d, sill, w, belt, edge, top) { var z = belt[1]; return [d, [w * 0.94, sill], [w, sill + (z - sill) * 0.44], [w * 0.99, z - 0.09], belt, edge, [0, top]]; }
  var SEDAN = { L: 4.7, W: 1.83, wheel: [0.93, 3.72], r: 0.33, seam: [1.46, 2.62, 3.66], mirror: [1.72, 0.9, 1.0], plate: [0.33, 0.44], pane: [[4, 3], [4, 4], [5, 3], [6, 3], [7, 3], [8, 4]],
    rib: [rib(0, 0.24, 0.66, [0.56, 0.6], [0.3, 0.63], 0.635), rib(0.12, 0.19, 0.82, [0.71, 0.67], [0.38, 0.705], 0.715), rib(0.4, 0.17, 0.895, [0.79, 0.755], [0.42, 0.8], 0.815), rib(0.95, 0.17, 0.915, [0.8, 0.85], [0.44, 0.9], 0.915), rib(1.36, 0.17, 0.915, [0.82, 0.915], [0.56, 0.95], 0.975), rib(2.08, 0.17, 0.915, [0.85, 0.945], [0.6, 1.365], 1.41), rib(2.6, 0.17, 0.915, [0.852, 0.96], [0.605, 1.4], 1.45), rib(3.12, 0.17, 0.915, [0.85, 0.975], [0.595, 1.385], 1.435), rib(3.5, 0.17, 0.915, [0.84, 0.985], [0.575, 1.325], 1.375), rib(4.16, 0.19, 0.91, [0.8, 1], [0.54, 1.035], 1.05), rib(4.56, 0.21, 0.87, [0.75, 0.975], [0.42, 1], 1.01), rib(4.7, 0.3, 0.74, [0.62, 0.9], [0.34, 0.92], 0.925)],
    lamp: [[0.4, 0.02, 0.555], [0.64, 0.045, 0.585], [0.82, 0.15, 0.62], [0.905, 0.4, 0.665], [0.905, 0.36, 0.6], [0.81, 0.1, 0.53], [0.62, -0.01, 0.505], [0.42, -0.01, 0.51]], mouth: [[0.36, 0.52], [0.47, 0.42], [0.36, 0.285]],
    tail: [[0.36, 0, 0.775], [0.68, 0, 0.79], [0.775, 0.07, 0.79], [0.865, 0.24, 0.785], [0.87, 0.24, 0.7], [0.775, 0.06, 0.675], [0.68, 0, 0.665], [0.36, 0, 0.7]] };
  var VAN = { L: 5.25, W: 2, wheel: [1.02, 4.1], r: 0.35, seam: [1.42, 2.5, 3.8], mirror: [1.05, 1.12, 1.36], plate: [0.4, 0.52], driver: 1, pane: [[2, 3], [2, 4], [3, 3], [4, 3], [5, 3], [6, 3]],
    rib: [rib(0, 0.28, 0.76, [0.64, 0.87], [0.36, 0.905], 0.915), rib(0.16, 0.22, 0.92, [0.82, 0.985], [0.46, 1.03], 1.04), rib(0.52, 0.2, 0.985, [0.9, 1.07], [0.62, 1.125], 1.15), rib(1.42, 0.2, 1, [0.955, 1.09], [0.8, 1.74], 1.835), rib(1.86, 0.2, 1, [0.957, 1.09], [0.815, 1.84], 1.95), rib(2.6, 0.2, 1, [0.957, 1.09], [0.82, 1.86], 1.99), rib(3.8, 0.2, 1, [0.957, 1.09], [0.82, 1.855], 1.985), rib(4.95, 0.2, 0.995, [0.95, 1.09], [0.8, 1.83], 1.955), rib(5.25, 0.28, 0.94, [0.88, 1.09], [0.72, 1.7], 1.79)],
    lamp: [[0.5, 0.02, 0.76], [0.74, 0.05, 0.8], [0.93, 0.2, 0.87], [0.985, 0.46, 0.93], [0.98, 0.42, 0.78], [0.91, 0.12, 0.68], [0.72, -0.01, 0.65], [0.5, -0.01, 0.66]], mouth: [[0.46, 0.62], [0.56, 0.48], [0.44, 0.32]] };
  /* 아이의 옆모습: [색, [앞쪽, 높이]…]. 키 122cm 기준(m). 3D 거리의 아이(blender/kid.py)와 같은 노란 모자와 가방 */
  var BODY = (function () {
    function disc(u, z, r, a, b, n) { for (var P = [], i = 0; i <= n; i++) { var t = (a + (b - a) * i / n) * Math.PI / 180; P.push([u + Math.cos(t) * r, z + Math.sin(t) * r]); } return P; }
    function limb(a, b, w, v) { var l = Math.hypot(b[0] - a[0], b[1] - a[1]), x = -(b[1] - a[1]) / l, y = (b[0] - a[0]) / l; return [[a[0] + x * w, a[1] + y * w], [b[0] + x * v, b[1] + y * v], [b[0] - x * v, b[1] - y * v], [a[0] - x * w, a[1] - y * w]]; }
    return [['#15171a', limb([-0.03, 0.55], [-0.07, 0.06], 0.062, 0.05)], [LINE, [[-0.13, 0], [0.03, 0], [0.03, 0.05], [-0.04, 0.085], [-0.13, 0.085]]], ['#22252a', limb([0.03, 0.55], [0.055, 0.06], 0.065, 0.05)], [LINE, [[0, 0], [0.165, 0], [0.165, 0.05], [0.09, 0.085], [0, 0.085]]],
      [SIGN, [[-0.31, 0.58], [-0.29, 0.55], [-0.11, 0.55], [-0.11, 0.92], [-0.25, 0.92], [-0.3, 0.87]]], ['#c9a600', [[-0.31, 0.58], [-0.29, 0.55], [-0.2, 0.55], [-0.2, 0.7], [-0.31, 0.7]]], ['#3f6fb0', [[-0.13, 0.5], [0.12, 0.5], [0.125, 0.8], [0.09, 0.92], [-0.08, 0.92], [-0.13, 0.84]]], ['#2f5588', limb([-0.01, 0.85], [0.03, 0.56], 0.048, 0.04)], ['#eec6a2', disc(0.035, 0.535, 0.042, 0, 360, 14)],
      ['#eec6a2', disc(0.02, 1.045, 0.125, 0, 360, 24)], ['#2a1d14', disc(0.02, 1.045, 0.13, 78, 250, 14).concat([[0, 1.03]])], ['#eec6a2', disc(-0.01, 1.03, 0.03, 0, 360, 12)], [SIGN, disc(0.015, 1.085, 0.137, 0, 180, 14)], [EDGE, [[0.13, 1.08], [0.25, 1.065], [0.25, 1.09], [0.13, 1.112]]]];
  })();
  function slab(M, d) { var R = M.rib, i = 1; while (i < R.length - 1 && R[i][0] < d) i++; var a = R[i - 1], b = R[i], t = Math.max(0, Math.min(1, (d - a[0]) / (b[0] - a[0]))); return a.slice(1).map(function (q, k) { return [q[0] + (b[k + 1][0] - q[0]) * t, q[1] + (b[k + 1][1] - q[1]) * t]; }); }      /* 앞에서 d만큼 떨어진 곳의 단면 */
  function crown(M, d, off) { if (d < 0 || d > M.L) return 0; var Q = slab(M, d); for (var k = 5; k > 1; k--) if (off <= Q[k - 1][0]) return Q[k][1] + (Q[k - 1][1] - Q[k][1]) * Math.max(0, off - Q[k][0]) / Math.max(1e-6, Q[k - 1][0] - Q[k][0]); return off <= Q[1][0] ? Q[1][1] : 0; }      /* 그 자리에서 차가 가리는 높이 */
  var ROW = ['#59616a', '#8b929a', '#3a4047'];               /* 길가에 나란히 주차된 승용차 세 대의 색. 앞 범퍼 사이는 5.6m(차 길이 4.7m, 사이 0.9m) */
  function lane(S) { return Math.min(S.W - 1.3, 3.5); }      /* 왼쪽에서 오는 차의 가운데: 주차된 차를 비켜 감 */

  HG.eye = function (cx, w, h, S) {
    var a = S.yaw * Math.PI / 180, co = Math.cos(a), si = Math.sin(a), ex = S.x, ey = S.y || 0, ez = S.z, W = S.W, f = Math.min(w / (2 * Math.tan((S.fov || 46) * Math.PI / 360)), h * 0.95) * (S.zoom || 1), hy = h * (S.hy || 0.42), hx = w * (S.hx || 0.5), out = { hy: hy, tag: null };
    function cam(p) { var dx = p[0] - ex, dy = p[1] - ey; return [dx * co + dy * si, dy * co - dx * si, p[2] - ez]; }
    function poly(P, col, seam) {      /* 카메라 뒤로 넘어간 부분을 잘라 내고 칠함. seam이면 맞닿은 면 사이가 비치지 않도록 테두리도 같은 색으로 칠함 */
      var q = P.map(cam), n = q.length, first = true, i, u, v, t; cx.fillStyle = col; cx.beginPath();
      var put = function (c) { cx[first ? 'moveTo' : 'lineTo'](hx + f * c[1] / c[0], hy - f * c[2] / c[0]); first = false; };
      for (i = 0; i < n; i++) { u = q[i]; v = q[(i + 1) % n]; if (u[0] >= NEAR) put(u); if ((u[0] >= NEAR) !== (v[0] >= NEAR)) { t = (NEAR - u[0]) / (v[0] - u[0]); put([NEAR, u[1] + (v[1] - u[1]) * t, u[2] + (v[2] - u[2]) * t]); } }
      if (first) return; cx.closePath(); cx.fill(); if (seam) { cx.strokeStyle = col; cx.lineWidth = 0.8; cx.lineJoin = 'round'; cx.stroke(); }
    }
    function flat(x0, x1, y0, y1, col, z) { z = z || 0; poly([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], col); }

    /* 좌표의 기준을 잠시 바꾸어 그림. o는 새 기준의 원점과 x축의 방향 [x, y, 방향x, 방향y] */
    function within(o, draw) { var k = [ex, ey, co, si], dx = ex - o[0], dy = ey - o[1]; ex = dx * o[2] + dy * o[3]; ey = dy * o[2] - dx * o[3]; co = k[2] * o[2] + k[3] * o[3]; si = k[3] * o[2] - k[2] * o[3]; draw(); ex = k[0]; ey = k[1]; co = k[2]; si = k[3]; }

    /* 차도와 노면 표시. W 횡단보도의 길이, far 좌우로 그릴 거리. only가 'road'이면 차도만, 'paint'이면 횡단보도와 정지선만 그림 */
    function crossing(W, far, only) {
      var m = Math.min(MAX, far), i; if (only !== 'paint') {
      flat(0, W, -far, far, ROAD);
      [[-m, -2.4], [2.4, m]].forEach(function (y) { flat(0.35, 0.5, y[0], y[1], EDGE); flat(W - 0.5, W - 0.35, y[0], y[1], EDGE); });      /* 황색 실선: 주정차 금지 */
      if (W >= 7) { flat(W / 2 - 0.08, W / 2 + 0.08, -m, -5, EDGE); flat(W / 2 - 0.08, W / 2 + 0.08, 5, m, EDGE); }
      } if (only === 'road') return;
      flat(0.6, W / 2 - 0.2, -5.1, -4.6, LINE); flat(W / 2 + 0.2, W - 0.6, 4.6, 5.1, LINE);      /* 정지선 */
      for (i = 0.35; i + 0.5 < W - 0.1; i += 0.95) flat(i, i + 0.5, -2.2, 2.2, LINE);
      flat(-0.95, -0.35, -2.2, 2.2, TACT); flat(W + 0.35, W + 0.95, -2.2, 2.2, TACT);            /* 점자블록 */
    }

    /* 하늘과 땅 */
    if (S.over) cx.clearRect(0, 0, w, h);      /* over: 아래에 3D 거리(HG.world)가 있으므로 점선, 자, 글자의 자리만 */
    else { var air = cx.createLinearGradient(0, 0, 0, hy); air.addColorStop(0, '#5d83b2'); air.addColorStop(0.55, '#a9c1d6'); air.addColorStop(1, '#e4ebef'); cx.fillStyle = air; cx.fillRect(0, 0, w, hy); cx.fillStyle = S.ground ? TILE : LAND; cx.fillRect(0, hy, w, h - hy); }
    out.at = function (p) { var c = cam(p); return c[0] < 0.5 ? null : [hx + f * c[1] / c[0], hy - f * c[2] / c[0], c[0]]; };      /* 그 자리가 화면의 어디에 보이는지 [가로, 세로, 거리] */
    if (S.ground && !S.over) S.ground(poly, within, crossing);
    else if (!S.over) {
      flat(-6, 0, -300, 300, WALK); flat(W, W + 6, -300, 300, WALK); crossing(W, 300);
      (S.way || []).forEach(function (p, k, a) { var q = a[k + 1]; if (!q) return; var l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = -(q[1] - p[1]) / l * 1.6, v = (q[0] - p[0]) / l * 1.6; poly([[p[0] - u, p[1] - v, 0], [p[0] + u, p[1] + v, 0], [q[0] + u, q[1] + v, 0], [q[0] - u, q[1] - v, 0]], LINE); });      /* 건넌 뒤에 이어지는 경로 */
    }

    /* 건물: 먼 것부터 보이는 벽만 그림. 한 층은 3.1m, 창은 3.4m마다 하나 */
    (S.over ? [] : S.bld || []).map(function (b) { var d = 1e9; b.p.forEach(function (p) { d = Math.min(d, Math.hypot(p[0] - ex, p[1] - ey)); }); return [d, b]; }).sort(function (p, q) { return q[0] - p[0]; }).forEach(function (o) {
      var P = o[1].p, H = o[1].h * (S.grow === undefined ? 1 : S.grow), n = P.length, area = 0, F = [], k, u, v, skin = o[1].h > 30 ? '#ebe8e1' : WALLS[Math.abs(Math.round(P[0][0] * 7 + P[0][1] * 3)) % WALLS.length], dark = o[1].goal ? '#a87f00' : mix(skin, '#3d4754', 0.42), pale = o[1].goal ? '#ffdf4d' : skin;      /* goal: 추천 학원이 있는 건물은 노란색 */
      for (k = 0; k < n; k++) area += P[k][0] * P[(k + 1) % n][1] - P[(k + 1) % n][0] * P[k][1];
      for (k = 0; k < n; k++) {
        u = P[k]; v = P[(k + 1) % n]; var nx = v[1] - u[1], ny = u[0] - v[0], l = Math.hypot(nx, ny) * (area < 0 ? -1 : 1); if (Math.abs(l) < 0.3) continue; nx /= l; ny /= l; if ((ex - u[0]) * nx + (ey - u[1]) * ny <= 0) continue;
        var A = cam([u[0], u[1], 0]), B = cam([v[0], v[1], 0]), over = function (s) { return [A, B].every(function (c) { return c[0] < NEAR || s * f * c[1] / c[0] > (s > 0 ? w - hx : hx); }); }; if (over(1) || over(-1)) continue;      /* 화면 밖의 벽 */
        F.push([Math.hypot((u[0] + v[0]) / 2 - ex, (u[1] + v[1]) / 2 - ey), u, v, 0.5 - 0.175 * nx - 0.47 * ny, Math.abs(l)]);
      }
      F.sort(function (p, q) { return q[0] - p[0]; }).forEach(function (e) {
        var u = e[1], v = e[2], wall = mix(mix(dark, pale, e[3]), SKY, Math.min(o[1].goal ? 0.2 : 0.55, e[0] / 420)); poly([[u[0], u[1], 0], [v[0], v[1], 0], [v[0], v[1], H], [u[0], u[1], H]], wall); if (e[4] < 3 || e[0] > MAX) return;
        var bay = Math.max(1, Math.round(e[4] / 3.4)), pane = mix(wall, PANE, 0.72 * (1 - Math.min(0.75, e[0] / 170))), at = function (t, z) { return [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t, z]; };
        var shop = e[0] < 75 && H >= 3 && H < 34, glass = mix(wall, '#22303c', 0.74);      /* 낮은 건물의 1층에는 가게처럼 넓은 유리와 간판을 그림 */
        for (var q = 0; q < bay; q++) {
          var s = (q + 0.16) / bay, t = (q + 0.84) / bay, m = cam(at((s + t) / 2, 0)); if (m[0] < 1 || Math.abs(f * m[1] / m[0]) > w) continue;
          if (shop) { poly([at((q + 0.05) / bay, 0.15), at((q + 0.95) / bay, 0.15), at((q + 0.95) / bay, 2.3), at((q + 0.05) / bay, 2.3)], glass); poly([at((q + 0.02) / bay, 2.42), at((q + 0.98) / bay, 2.42), at((q + 0.98) / bay, 3.02), at((q + 0.02) / bay, 3.02)], mix(SHOP[(q * 7 + Math.round(u[0] + v[1])) & 3], wall, Math.min(0.8, e[0] / 110))); }
          for (var z = shop ? 3.1 : 0; z + 3 <= H + 0.2 && f * (z - ez) / m[0] < hy + 40; z += 3.1) poly([at(s, z + 1), at(t, z + 1), at(t, z + 2.4), at(s, z + 2.4)], pane);
        }
      });
    });

    /* 자동차. x 차의 가운데, y0 앞 범퍼, dir 앞이 향하는 쪽(1이면 오른쪽). 면마다 빛을 받는 정도에 따라 밝기를 다르게 칠함 */
    function car(M, x, y0, dir, col) {
      if (S.over) return;
      var F = [], R = M.rib, n = R.length, at = function (d, w, z) { return [x + w, y0 - dir * d, z]; }, near = ex < x ? -1 : 1, front = (y0 - ey) * dir < 0;
      function face(P, c, lit) {
        var u = [P[2][0] - P[0][0], P[2][1] - P[0][1], P[2][2] - P[0][2]], v = [P[3][0] - P[1][0], P[3][1] - P[1][1], P[3][2] - P[1][2]], m = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(m[0], m[1], m[2]) || 1, o = [0, 1, 2].map(function (k) { return (P[0][k] + P[1][k] + P[2][k] + P[3][k]) / 4; });
        if (m[0] * (o[0] - x) + m[1] * (o[1] - (y0 - dir * M.L / 2)) + m[2] * (o[2] - 0.62) < 0) l = -l; m = [m[0] / l, m[1] / l, m[2] / l]; if ((ex - o[0]) * m[0] + (ey - o[1]) * m[1] + (ez - o[2]) * m[2] <= 0) return;
        var g = -0.3 * m[0] + 0.3 * m[1] + 0.9 * m[2]; F.push([Math.hypot(o[0] - ex, o[1] - ey, o[2] - ez), P, lit ? mix(c, SKY, Math.max(0, 0.05 + 0.2 * m[2])) : g > 0.55 ? mix(c, '#ffffff', (g - 0.55) * 0.36) : mix(c, '#000000', (0.55 - g) * 0.4)]);
      }
      flat(x - M.W / 2 + 0.04, x + M.W / 2 - 0.04, Math.min(at(0.08, 0, 0)[1], at(M.L - 0.08, 0, 0)[1]), Math.max(at(0.08, 0, 0)[1], at(M.L - 0.08, 0, 0)[1]), '#111214', 0.01);
      [-1, 1].forEach(function (s) {
        for (var i = 0; i < n - 1; i++) for (var j = 1; j < 6; j++) { var g = M.pane.some(function (q) { return q[0] === i && q[1] === j - 1; }), a = R[i], b = R[i + 1]; face([at(a[0], s * a[j][0], a[j][1]), at(a[0], s * a[j + 1][0], a[j + 1][1]), at(b[0], s * b[j + 1][0], b[j + 1][1]), at(b[0], s * b[j][0], b[j][1])], g ? GLASS : col, g); }
        [R[0], R[n - 1]].forEach(function (a) { for (var j = 1; j < 6; j++) face([at(a[0], 0, a[j][1]), at(a[0], s * a[j][0], a[j][1]), at(a[0], s * a[j + 1][0], a[j + 1][1]), at(a[0], 0, a[j + 1][1])], col); });
      });
      F.sort(function (p, q) { return q[0] - p[0]; }).forEach(function (o) { poly(o[1], o[2], 1); });

      /* 창틀, 문의 이음매, 바퀴, 등, 번호판 */
      var ink = mix(col, '#000000', 0.5), post = mix(col, '#000000', 0.12), side = Math.abs(ex - x) > M.W / 2 - 0.3;
      function bar(P, c, k) { for (var i = 0; i < P.length - 1; i++) { var a = P[i], b = P[i + 1]; poly([[a[0], a[1] - k, a[2]], [a[0], a[1] + k, a[2]], [b[0], b[1] + k, b[2]], [b[0], b[1] - k, b[2]]], c, 1); } }
      if (side) {
        M.seam.forEach(function (d, k) { var Q = slab(M, d); bar([0, 1, 2, 3].map(function (j) { return at(d, near * (Q[j][0] + 0.004), Q[j][1] + (j ? 0 : 0.08)); }), ink, 0.006); if (k) bar([3, 4].map(function (j) { return at(d, near * (Q[j][0] + 0.006), Q[j][1]); }), post, 0.035); });
        M.wheel.forEach(function (d) { var y = at(d, 0, 0)[1], disc = function (r, c, k) { for (var P = [], i = 0; i < 24; i++) P.push([x + near * (M.W / 2 + k), y + Math.cos(i / 12 * Math.PI) * r, Math.max(0.01, M.r + Math.sin(i / 12 * Math.PI) * r)]); poly(P, c); }; disc(M.r * 1.2, '#0c0d0f', 0.004); disc(M.r, '#1d1f23', 0.008); disc(M.r * 0.66, '#a9aeb4', 0.012); for (var i = 0; i < 5; i++) { var a = i * 0.4 * Math.PI + 0.3, r = M.r * 0.6; bar([[x + near * (M.W / 2 + 0.014), y, M.r], [x + near * (M.W / 2 + 0.014), y + Math.cos(a) * r, M.r + Math.sin(a) * r]], '#6c7278', 0.02); } });
      }
      if (front) {
        var A = R[M.driver ? 2 : 4], B = R[M.driver ? 3 : 5], on = function (t, w) { return at(A[0] + (B[0] - A[0]) * t - 0.02, w, A[6][1] + (B[6][1] - A[6][1]) * t + 0.01); };
        if (M.driver) [[0.62, 0.17, 0.09], [0.2, 0.34, 0.2]].forEach(function (q, k) { for (var P = [], i = 0; i < 18; i++) { var c = i / 9 * Math.PI; P.push(on(q[0] + Math.sin(c) * q[2] * (k ? 1.5 : 1.35) * (Math.sin(c) < 0 && k ? 0.3 : 1), dir * 0.4 + Math.cos(c) * q[1] * (k ? 0.8 : 0.62))); } poly(P, '#4b5057'); });      /* 운전하는 사람 */
        [-1, 1].forEach(function (s) { poly(M.lamp.filter(function (q) { return s === near || q[1] < 0.18; }).map(function (q) { return at(q[1] - 0.012, s * (q[0] + 0.008), q[2]); }), '#eef0f2'); bar([at(A[0], s * A[4][0], A[4][1]), at(B[0], s * B[5][0], B[5][1])], post, 0.03); });
        var m = M.mouth; poly(m.map(function (q) { return at(-0.012, q[0], q[1]); }).concat(m.slice().reverse().map(function (q) { return at(-0.012, -q[0], q[1]); })), '#121317'); poly([[-0.26, 0], [0.26, 0], [0.26, 1], [-0.26, 1]].map(function (q) { return at(-0.02, q[0], M.plate[q[1]]); }), LINE);
      }
      else if (M.tail) {      /* 뒤에서 본 모습: 뒷등, 번호판, 범퍼 */
        var back = function (d, w, z) { return at(M.L - d + 0.014, w, z); }, rect = function (w, z0, z1, c) { poly([back(0, -w, z0), back(0, w, z0), back(0, w, z1), back(0, -w, z1)], c); };
        [-1, 1].forEach(function (s) { poly(M.tail.filter(function (q) { return s === near || q[1] < 0.1; }).map(function (q) { return back(q[1], s * (q[0] + 0.01), q[2]); }), '#6b2320'); }); rect(0.68, 0.31, 0.43, '#1b1c1f'); rect(0.26, 0.5, 0.61, '#dfe1e0');
      }
      var g = M.mirror, Q = slab(M, g[0]); [-1, 1].forEach(function (s) { if (s !== near && !front) return; var w0 = s * (Q[3][0] - 0.01), w1 = s * (Q[3][0] + 0.2); [0.12, 0].forEach(function (d) { poly([at(g[0] + d, w0, g[1]), at(g[0] + d, w1, g[1] + 0.01), at(g[0] + d, w1, g[2]), at(g[0] + d, w0, g[2])], d ? ink : post, 1); }); });
    }
    /* 화면에 비친 오는 차의 바깥 윤곽(볼록 껍질) */
    function hull(x, y0, dir) {
      var P = [], half = function (Q) { var o = []; Q.forEach(function (p) { while (o.length > 1) { var a = o[o.length - 2], b = o[o.length - 1]; if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > 0) break; o.pop(); } o.push(p); }); o.pop(); return o; };
      VAN.rib.forEach(function (R) { R.slice(1).forEach(function (q, k) { [-1, 1].forEach(function (s) { var c = cam([x + s * q[0], y0 - dir * R[0], k ? q[1] : 0.04]); if (c[0] > NEAR) P.push([hx + f * c[1] / c[0], hy - f * c[2] / c[0]]); }); }); });
      P.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }); return P.length < 3 ? [] : half(P).concat(half(P.slice().reverse()));
    }
    function trace(P, k, width, dash) { if (!k || P.length < 3) return; cx.save(); cx.globalAlpha = k; cx.beginPath(); P.forEach(function (p, i) { cx[i ? 'lineTo' : 'moveTo'](p[0], p[1]); }); cx.closePath(); cx.lineJoin = 'round'; cx.lineWidth = width; cx.strokeStyle = SIGN; cx.setLineDash(dash || []); cx.stroke(); cx.restore(); }
    /* 횡단보도 앞의 빈자리: 주차된 차가 뒤로 옮겨 간 만큼(m) 노란 빗금을 그림 */
    function clear10(len) { if (!S.over) for (var y = 0.4, end = Math.min(len, 10); y < end; y += 1.1) { var a = y, b = Math.min(end, y + 1.3), q = [[0.16, a], [2.1, b], [2.1, Math.min(end, b + 0.42)], [0.16, Math.min(end, a + 0.42)]]; poly(q.map(function (p) { return [p[0], -2.2 - p[1], 0.012]; }), SIGN); } }
    /* 길가에 주차된 차와 오는 차. Q는 S와 같은 이름의 값(W, gap, room, van, side, mark, ghost) */
    function cast(Q) {
      var on = Q.van !== undefined && Q.van !== null, right = Q.side > 0, x = right ? Math.max(Q.W / 2 + 1.3, Q.W * 0.75) : lane(Q), y = right ? 4.9 + Q.van : -4.9 - Q.van, edge = on ? hull(x, y, right ? -1 : 1) : [], i, l = 1e9, r = -1e9, t = 1e9;
      if (Q.room) clear10(Q.room);
      if (!S.over) trace(edge, Q.mark, 7); if (on) car(VAN, x, y, right ? -1 : 1, '#fafafa'); if (Q.gap) for (i = ROW.length - 1; i >= 0; i--) car(SEDAN, 1.12, -Q.gap - i * 5.6, 1, ROW[i]); trace(edge, Q.ghost, 3.5, [9, 7]);
      if (edge.length) { edge.forEach(function (p) { l = Math.min(l, p[0]); r = Math.max(r, p[0]); t = Math.min(t, p[1]); }); out.tag = [(l + r) / 2, t]; }
    }
    /* 횡단보도 앞에 선 아이. 운전석에서는 옆모습이 보임. S.kid [키(m), 주차된 차 위로 비치게 그리는 진하기] */
    function child() { var k = S.kid[0] / 1.22; for (var i = 0, a = [], t; i < 20; i++) { t = i / 10 * Math.PI; a.push([-0.35 + 0.3 * Math.cos(t), 0.3 * Math.sin(t), 0.012]); } poly(a, '#0c0d0f'); BODY.forEach(function (m) { poly(m[1].map(function (q) { return [-0.35 + q[0] * k, 0, q[1] * k]; }), m[0]); }); }
    if (S.kid && !S.over) child();
    if (S.stand) S.stand(cast, within, poly); else cast(S);
    if (S.kid) { if (S.kid[1] && !S.over) { cx.save(); cx.globalAlpha = S.kid[1]; child(); cx.restore(); } out.kid = out.at([-0.35, 0, S.kid[0]]); }

    if (S.tape) {      /* 키 재기 자. 지금 눈높이의 눈금이 지평선에 옴: 눈높이와 같은 높이에 있는 것은 모두 이 선에 놓임 */
      var rim = S.rim || 0, tw = 46 + rim, x0 = w - tw, e = ez * 100, Y = function (z) { return hy - (z - e) * S.tape; }, z;
      if (!S.bare) { cx.fillStyle = 'rgba(20,32,43,.3)'; cx.fillRect(0, hy + 1, x0, 1); cx.fillStyle = '#fff'; cx.fillRect(0, hy - 1, x0, 2); } cx.fillStyle = 'rgba(255,255,255,.94)'; cx.fillRect(x0, S.top || 0, tw, h); cx.fillStyle = INK; cx.font = '600 13px "HG Sans",sans-serif'; cx.textAlign = 'right'; cx.textBaseline = 'middle';
      for (z = Math.max(0, Math.floor(e - (h - hy) / S.tape)); z <= e + (hy - (S.top || 0)) / S.tape - 1; z++) { var ten = z % 10 === 0; cx.fillRect(x0, Y(z) - (ten ? 1 : 0.6), ten ? 18 : z % 5 ? 7 : 12, ten ? 2 : 1.2); if (ten && z) cx.fillText(z, w - 4 - rim, Y(z) + 1); }
    }
    return out;
  };
  /* 두 점 A, B([x, y, z])를 이은 직선이 주차된 차에 막히는지 확인. gap은 주차된 차의 앞 범퍼 위치. 차의 유리 너머는 보이지 않는 것으로 계산 */
  HG.eye.blocked = function (A, B, gap) {
    for (var t = 0.02; t < 0.98; t += 0.004) {
      var off = Math.abs(A[0] + (B[0] - A[0]) * t - 1.12), y = -gap - A[1] - (B[1] - A[1]) * t, z = A[2] + (B[2] - A[2]) * t; if (off > SEDAN.W / 2) continue;
      for (var i = 0; i < ROW.length; i++) if (crown(SEDAN, y - i * 5.6, off) > z) return true;
    }
    return false;
  };
  /* 오는 차의 앞모습 중 눈에 보이는 비율(0~1). 앞모습을 촘촘한 점으로 나누고, 눈에서 각 점까지의 직선이 막히는지 확인 */
  HG.eye.seen = function (S) {
    var x = lane(S), all = 0, ok = 0;
    for (var s = -0.95; s <= 0.96; s += 0.19) for (var z = 0.35; z <= 1.98; z += 0.08) {
      for (var d = 0; d < 2.7 && crown(VAN, d, Math.abs(s)) < z; d += 0.04); if (d >= 2.7) continue;      /* 이 점이 있는 앞면까지의 거리 */
      all++; if (!HG.eye.blocked([S.x, S.y || 0, S.z], [x + s, -4.9 - S.van - d, z], S.gap)) ok++;
    }
    return ok / all;
  };

  /* 운전석. 차는 주차된 차를 비켜 가고, 운전자의 눈은 길 안쪽에 있음(높이 155cm). far(h)는 횡단보도 앞에 서 있는 아이의 높이 h(m)인 곳이 운전석에서 보이기 시작하는 거리. 60이면 멀리서부터 보임 */
  HG.eye.seat = { z: 1.55, x: function (W) { return lane({ W: W }) + 0.4; }, far: function (h, W) { for (var d = 1; d < 60; d += 0.1) if (HG.eye.blocked([HG.eye.seat.x(W || 9), -d, 1.55], [-0.35, 0, h], 2.6)) return d - 0.1; return 60; } };
  /* 오는 차의 앞모습이 5% 넘게 보이기 시작하는 거리(m). 차가 다가오는 동안 계속 보이는 거리만 셈. 60이면 멀리서부터 내내 보임. gap은 주차된 차의 앞 범퍼 위치(횡단보도에서 10m를 비우면 12.2) */
  HG.eye.far = function (z, gap) {
    for (var d = 3; d < 60; d += d < 16 ? 0.05 : 0.5) if (HG.eye.seen({ W: 9, x: -0.35, z: z, van: d - 4.9, gap: gap || 2.6 }) < 0.05) return d - 0.05;
    return 60;
  };
  /* 키 100cm부터 150cm까지 1cm마다 HG.eye.far로 계산한 값. tests/eye_check.py에서 다시 계산해 같은지 확인 */
  var FAR = HG.eye.FAR = [8.3, 8.3, 8.3, 8.4, 8.4, 8.4, 8.5, 8.5, 8.5, 8.6, 8.7, 8.7, 8.8, 8.8, 8.9, 8.9, 9, 9.1, 9.2, 9.4, 9.5, 9.6, 9.8, 10, 10.1, 10.4, 10.6, 10.8, 11, 11.3, 11.5, 11.7, 12, 12.6, 13, 13.7, 14.9, 16.5, 45, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60];
  HG.eye.FAR10 = [28.5, 29, 29, 29, 29, 29, 29, 29, 29, 29.5, 29.5, 29.5, 29.5, 30, 30, 30, 30, 30.5, 30.5, 30.5, 31, 31.5, 32, 32.5, 32.5, 33, 34, 34.5, 35, 36, 36.5, 36.5, 38, 39.5, 41, 42.5, 46, 50.5, 58, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60];      /* 횡단보도 앞 10m를 비웠을 때(gap 12.2) */

  /* 신호등 없는 횡단보도의 목록 [[정문에서의 거리, 길이]…]. 8m 안에 붙어 있는 것은 한 곳으로 합침 */
  HG.crossings = function (L) { var X = []; L.x.forEach(function (x) { var z = X[X.length - 1]; if (z && x[0] - z[0] - z[1] < 8 && (z.length + x.length < 5 || Math.cos((x[2] - z[2]) * Math.PI / 180) > 0.7)) z[1] = x[0] + x[1] - z[0]; else X.push(x.slice()); }); return X; };
  /* 길을 건너는 곳 한 곳의 자리 [x, y, 방향 x, 방향 y](x는 북쪽, y는 동쪽). v [정문에서의 거리, 길이, 방향(북쪽에서 시계 방향으로 잰 각도), 북쪽 m, 동쪽 m], at(m)은 경로에서 그 거리의 자리.
     방향이 없으면 보행로로 그려진 횡단보도이므로 경로의 선을 따라 건너고, 있으면 그 방향으로 큰길을 곧게 건넘 */
  HG.span = function (v, at) {
    var m = v[0] + v[1] / 2, a = at(m - 3), b = at(m + 3), t = v[2] * Math.PI / 180, c = at(v.length > 2 ? m : v[0]), l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return v.length > 2 ? [c[0] + v[3] - Math.cos(t) * v[1] / 2, c[1] + v[4] - Math.sin(t) * v[1] / 2, Math.cos(t), Math.sin(t)] : [c[0], c[1], (b[0] - a[0]) / l, (b[1] - a[1]) / l];
  };
  /* 경로에 있는 횡단보도 한 곳을 HG.eye에 넣을 값으로 바꿈. 원점은 횡단보도가 시작되는 곳, x는 건너가는 방향, y는 그 오른쪽(m). way는 길을 건넌 뒤에 이어지는 경로 60m.
     pts 경로의 좌표 · L 경로의 값(data-road) · x 횡단보도 [거리, 길이, …] · map 지도. 지도에서 주변 건물의 모양과 높이를 읽고, 지도가 없으면 건물 없이 그림 */
  HG.street = function (pts, L, x, lat, map) {
    var S = { W: Math.max(5.5, x[1]), bld: [], way: [] }; if (!pts) return S;
    var kx = 111320 * Math.cos(lat * Math.PI / 180), at = function (s) { return HG.mapkit.along(pts, Math.max(0, Math.min(L.len, s)) / L.len, lat); }, O = at(x[0]), xy = function (q) { return [(q[1] - O[1]) * 110540, (q[0] - O[0]) * kx]; };
    var z = HG.span(x, function (s) { return xy(at(s)); }), s;
    var turn = function (q) { var p = xy(q), n = p[0] - z[0], e = p[1] - z[1]; return [n * z[2] + e * z[3], e * z[2] - n * z[3]]; };
    for (s = x[0] + x[1]; s <= Math.min(L.len, x[0] + x[1] + 60); s += 3) S.way.push(turn(at(s)));
    if (map) houses(map).forEach(function (b) {
      var P = b.p.map(turn); if (!P.some(function (p) { return Math.hypot(p[0], p[1]) < 190; }) || P.some(function (p) { return p[0] > -1.5 && p[0] < x[1] + 1 && Math.abs(p[1]) < 45; })) return;
      S.bld.push({ p: P, h: b.h, k: b.k });
    });
    return S;
  };
  /* 지도에서 읽은 건물 [{ p [경도, 위도]로 적은 모양, h 높이(m), k 둘로 나뉜 건물을 잇는 번호 }…]. 지도는 네모난 조각으로 나뉘어 오고, 경계에 걸친 건물은 두 조각에 조금씩 겹쳐 들어 있음.
     그대로 세우면 같은 자리에 벽이 두 겹이 되므로 조각의 경계에서 한 번 더 자름. 잘린 면이 맞닿은 두 쪽은 k를 같게 해서 외벽도 같게 함(street3d/street.js) */
  function houses(m) {
    var F = [], has = {}, had = {}, out = []; try { F = m.querySourceFeatures('omt', { sourceLayer: 'building' }); } catch (e) {}
    F.forEach(function (f) { if (f.tile) has[f.tile.x + '/' + f.tile.y] = 1; });
    F.forEach(function (f) {
      var t = f.tile, n = t && Math.pow(2, t.z), lon = function (x) { return x / n * 360 - 180; }, lat = function (y) { return Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI; };
      var E = t ? [[-1, 0, 1, 0, lon(t.x)], [1, 0, -1, 0, -lon(t.x + 1)], [0, 1, 0, 1, lat(t.y + 1)], [0, -1, 0, -1, -lat(t.y)]].filter(function (e) { return has[t.x + e[0] + '/' + (t.y + e[1])]; }).map(function (e) { return e.slice(2); }) : [];      /* 옆 조각도 받아 온 쪽의 경계 */
      (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : []).forEach(function (g) {
        var b = { p: g[0].slice(0, -1), h: f.properties.render_height || 9 }, id = b.p.length + ':' + b.p[0].map(function (v) { return v.toFixed(6); }); if (had[id]) return; had[id] = 1;
        E.forEach(function (e) {
          var of = function (p) { return p[0] * e[0] + p[1] * e[1] - e[2]; }, on; if (!b.p.some(function (p) { return of(p) < 0; })) return;
          b.p = cut(b.p, e); on = b.p.filter(function (p) { return of(p) < 1e-9; }); if (on.length) b.s = [0, 1].map(function (i) { return on.reduce(function (v, p) { return v + p[i] / on.length; }, 0); });      /* s: 잘린 면의 가운데 */
        });
        if (b.p.length > 2) out.push(b);
      });
    });
    out.forEach(function (b, i) { if (b.s) out.slice(0, i).some(function (a) { if (!a.s || Math.hypot(a.s[0] - b.s[0], a.s[1] - b.s[1]) > 2e-5) return false; b.k = a.k = a.k || 1 + Math.round(Math.abs(a.s[0] * 7 + a.s[1]) * 1e5) % 99991; return true; }); });
    return out;
  }
  /* 다각형 P에서 x * e[0] + y * e[1]이 e[2]보다 큰 쪽만 남김 */
  function cut(P, e) {
    var out = [], of = function (p) { return p[0] * e[0] + p[1] * e[1] - e[2]; };
    P.forEach(function (p, i) { var q = P[(i + 1) % P.length], a = of(p), b = of(q); if (a >= 0) out.push(p); if (a >= 0 !== b >= 0) out.push([p[0] + (q[0] - p[0]) * a / (a - b), p[1] + (q[1] - p[1]) * a / (a - b)]); }); return out;
  }

  /* 경로 전체를 걸어 볼 수 있는 가상 공간(아이 눈높이로 걸어 보기 9). 경로에서 200m 안에 있는 실제 건물(모양, 높이)과 도로(종류)를 지도에서 읽고(OpenStreetMap), 50m 격자의 보행 위험도(GROV)와 경로, 횡단보도를 같은 좌표로 바꿈.
     좌표는 정문이 원점이고 x는 북쪽, y는 동쪽, z는 위(m).
     R 걸어 볼 경로 [[좌표, 그 경로의 값(data-road)]…](최단경로, 안전경로 순서) · d 학원 데이터(data/p: 학원의 위치와 격자) · box 지도를 잠시 둘 요소 · done(건물과 도로를 읽었는지). 읽지 못해도 경로, 횡단보도, 격자는 그릴 수 있음 */
  var WIDE = { motorway: 22, trunk: 20, primary: 18, secondary: 14, tertiary: 10, busway: 7, minor: 6.5, service: 4.5, track: 3, path: 2.4 };      /* 도로 폭(m): 도로 종류에 따른 어림값. 중앙분리대로 나뉜 길은 한쪽 방향만 그린 선이므로 0.62배 */
  var LAY = ['school', 'wood', 'grass', 'pitch', 'play', 'square', 'water'];
  HG.town = function (R, d, box, done) {
    var K = HG.mapkit, O = R[0][0][0], lat = d.lat, kx = 111320 * Math.cos(lat * Math.PI / 180), probe = [], lo = [1e9, 1e9], hi = [-1e9, -1e9];
    var xy = function (q) { return [(q[1] - O[1]) * 110540, (q[0] - O[0]) * kx]; }, near = function (p, r) { return probe.some(function (q) { return Math.abs(p[0] - q[0]) < r && Math.hypot(p[0] - q[0], p[1] - q[1]) < r; }); };
    var T = { bld: [], road: [], land: [], prop: [], cell: [], walk: [], goal: xy([d.lon, d.lat]), grid: xy([d.lon - d.cx / kx, d.lat - d.cy / 110540]), v: 0 };      /* grid: 50m 격자의 기준점, v: 내용이 바뀔 때마다 1씩 늘어남 */
    T.level = function (p) { var v = 1; T.cell.forEach(function (c) { if (p[0] >= c[0] && p[0] < c[0] + 50 && p[1] >= c[1] && p[1] < c[1] + 50) v = c[2]; }); return v; };      /* 그 자리의 보행 위험도: 3은 상위 3%, 2는 상위 7% */
    /* 넓은 도로에서는 한 횡단보도가 방향까지 적힌 것과 차도마다 나뉜 것으로 겹쳐 적혀 있기도 함. 겹치면 방향까지 적힌 쪽만 사용 */
    var once = function (A) { return A.filter(function (a) { return a.length > 2 || !A.some(function (b) { return b.length > 2 && Math.min(a[0] + a[1], b[0] + b[1]) - Math.max(a[0], b[0]) > 0.4 * Math.min(a[1], b[1]); }); }); };
    R.forEach(function (r) {
      var L = r[1], raw = function (g) { return xy(K.along(r[0], Math.max(0, Math.min(1, g / L.len)), lat)); }, P = { way: [], zeb: [], lit: [], big: [], mark: [], at: function (g) { var i = g / 1.5, k = Math.floor(i), a = P.side && P.side[k], b = a && P.side[k + 1], p = b ? [a[0] + (b[0] - a[0]) * (i - k), a[1] + (b[1] - a[1]) * (i - k)] : raw(g); P.zeb.forEach(function (z) { if (z.row) p = aside(z, p); }); return p; } }, s;
      var dir = function (a, b) { var l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; }, wide = function (s) { return (L.b || []).concat(L.u || []).some(function (q) { return s > q[0] && s < q[0] + q[1]; }); }; T.walk.push(P); P.len = L.len; P.b = (L.b || []).concat(L.u || []);      /* b: 점선으로 그릴 곳 */
      var spot = function (x) { return { o: HG.span(x, raw), W: Math.max(5.5, x[1]), at: x, turn: x.length > 2 }; };
      P.zeb = HG.crossings(L).map(function (x, i) { var z = spot(x); z.row = i % 2 === 0; return z; });      /* row: 왼쪽에 차가 주차된 횡단보도(9의 hold와 같은 순서) */
      P.lit = once(L.s || []).map(spot); P.big = (L.b || []).map(spot);      /* 신호등이 있는 횡단보도, 횡단보도와 신호등을 확인할 큰길(at[5]가 1이면 횡단보도는 있음) */
      r[0].forEach(function (q) { for (var i = 0; i < 2; i++) { lo[i] = Math.min(lo[i], q[i]); hi[i] = Math.max(hi[i], q[i]); } });
      P.lay = function (walkside) {
        if (walkside) P.side = curb(T, P, L, raw); var w = P.way = [], f = P.dash = [], a, e, p, s, i = 0, d; P.mark = [];
        for (s = 0; s < L.len + 1.5; s += 1.5) {      /* 1.5m마다 짚어 가며 꺾이는 곳만 남김. 확인이 필요한 큰길과 육교, 지하보도에서는 점선(dash 1 그림, 2 비움) */
          p = P.at(Math.min(s, L.len)); d = wide(s - 0.75) ? 1 + i++ % 2 : 0; a = w[w.length - 2];
          if (!d && !f[w.length - 1] && a && Math.abs(e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0])) < 0.06) w[w.length - 1] = p; else { if (w.length) e = dir(w[w.length - 1], p); w.push(p); f.push(d); }
        }
        for (s = 1.5; s < L.len - 1; s += 2) if (!wide(s)) P.mark.push(P.at(s).concat(dir(P.at(s - 0.6), P.at(s + 0.6))));
      };
      P.lay(); for (s = 0; s < L.len + 40; s += 40) probe.push(P.at(s));
    });
    d.cells.forEach(function (c) { if (c[2] < 2) return; var a = [T.grid[0] + c[1] * 50, T.grid[1] + c[0] * 50]; if (near([a[0] + 25, a[1] + 25], 260)) T.cell.push([a[0], a[1], c[2]]); });
    var lanes = []; T.walk.forEach(function (w) { w.zeb.forEach(function (z) { for (var b = -28; b <= 28; b += 4) (b < 0 ? [1.2, 3.5] : b ? [z.W * 0.75] : [1, z.W / 2, z.W - 1]).forEach(function (a) { lanes.push([z.o[0] + z.o[2] * a - z.o[3] * b, z.o[1] + z.o[3] * a + z.o[2] * b]); }); }); });
    R.forEach(function (r, k) { for (var s = 12; s < r[1].len - 12; s += 4) lanes.push(T.walk[k].at(s)); });
    var onRoad = function (P, c, r) { return lanes.some(function (q) { return Math.hypot(q[0] - c[0], q[1] - c[1]) < r + 1 && !gapTo(P, q); }); };      /* 연습용 자동차가 지나가는 차로나 걷는 길을 덮는 건물은 세우지 않음(지도의 도로와 건물이 조금 어긋난 곳, 건물 아래의 통로) */
    K.load().then(function () {
      var span = Math.max((hi[0] - lo[0]) * kx, (hi[1] - lo[1]) * 110540) + 440, had = {}, bad = 0;
      var m = K.map({ container: box, interactive: false, center: [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2], zoom: Math.max(14, Math.min(15.6, Math.log2(40075017 * Math.cos(lat * Math.PI / 180) * 480 / 512 / span))),
        style: { version: 8, sources: { omt: K.style(true).sources.omt }, layers: [{ id: 'b', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14 }, { id: 'r', type: 'line', source: 'omt', 'source-layer': 'transportation' }] } });
      var end = function (ok) { if (!T.stop) return; T.stop(); T.v++; done(ok); };
      T.stop = function () { T.stop = null; try { m.remove(); } catch (e) {} };
      m.on('error', function () { if (!bad++) setTimeout(function () { end(T.bld.length + T.road.length > 0); }, 2500); });
      m.on('idle', function () {
        if (!T.stop) return; var W = [], best = 30; try { W = m.querySourceFeatures('omt', { sourceLayer: 'transportation' }); } catch (e) {}
        houses(m).forEach(function (b) { b.p = b.p.map(xy); round(b); if (near(b.c, 200 + b.r) && !onRoad(b.p, b.c, b.r)) T.bld.push(b); });
        /* 공원, 숲, 학교 운동장, 놀이터, 광장 같은 땅의 모양: 3D 거리의 바닥에 그림(street3d/street.js) */
        [['landcover', { grass: 'grass', wood: 'wood' }], ['park', null], ['landuse', { school: 'school', kindergarten: 'school', pitch: 'pitch', track: 'pitch', stadium: 'pitch', playground: 'play' }], ['transportation', { path: 'square' }], ['water', null]].forEach(function (o) {
          var F = []; try { F = m.querySourceFeatures('omt', { sourceLayer: o[0] }); } catch (e) {}
          F.forEach(function (f) {
            var k = o[1] ? o[1][f.properties['class']] : o[0] === 'park' ? 'grass' : 'water'; if (!k || f.properties.subclass === 'farmland') return;
            (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : []).forEach(function (g) {
              var P = g.map(function (r) { return r.slice(0, -1).map(xy); }), c = [0, 0], r = 0, id = 'l' + k + P[0].length + ':' + Math.round(P[0][0][0]) + ':' + Math.round(P[0][0][1]); if (had[id]) return; had[id] = 1;
              P[0].forEach(function (p) { c[0] += p[0] / P[0].length; c[1] += p[1] / P[0].length; }); P[0].forEach(function (p) { r = Math.max(r, Math.hypot(p[0] - c[0], p[1] - c[1])); });
              if (near(c, 190 + r)) T.land.push({ k: k, p: P[0], h: P.slice(1) });
            });
          });
        });
        T.land.sort(function (a, b) { return LAY.indexOf(a.k) - LAY.indexOf(b.k); });
        var row = []; W.forEach(function (f) {
          var kind = f.properties['class'], ramp = f.properties.ramp, one = !!f.properties.oneway, big = !ramp && /^(trunk|primary|secondary)$/.test(kind), w = ramp ? 6 : WIDE[kind] * (one && WIDE[kind] >= 10 ? 0.62 : 1), row2 = big || w >= 10, gap = row2 ? 8 : 32;      /* ramp: 우회전 차로 같은 연결로. foot: 보도를 그리고 그 위를 걷는 길(왕복 2차로 이상). 그보다 좁은 길은 보도가 있는지 알 수 없어 길 가장자리로 걸음 */ if (!w || f.properties.brunnel === 'tunnel') return;
          (f.geometry.type === 'LineString' ? [f.geometry.coordinates] : f.geometry.type === 'MultiLineString' ? f.geometry.coordinates : []).forEach(function (g) {
            var left = gap / 2; g.map(xy).forEach(function (b, k, P) {
              var a = P[k - 1], id = a && 'r' + [a, b].map(function (p) { return Math.round(p[0]) + ',' + Math.round(p[1]); }).sort().join(); if (!a || had[id]) return; had[id] = 1;
              var c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], r = Math.hypot(a[0] - b[0], a[1] - b[1]) / 2; if (!near(c, 190 + r)) return; T.road.push({ a: a, b: b, w: w, c: c, r: r, up: f.properties.brunnel === 'bridge', big: big, one: one, foot: big || w >= 7 || kind === 'tertiary' });
              if (w > 6 && !f.properties.brunnel) { for (; left < r * 2; left += gap) [-1, 1].forEach(function (k) { if (!row2 && k < 0) return; var q = (w / 2 + (row2 ? 1.3 : 0.45)) * k / (r * 2), t = left / (r * 2); row.push([a[0] + (b[0] - a[0]) * t - (b[1] - a[1]) * q, a[1] + (b[1] - a[1]) * t + (b[0] - a[0]) * q, row2 ? 'tree' : 'pole']); }); left -= r * 2; }
            });
          });
        });
        T.road.sort(function (p, q) { return p.w - q.w; });
        T.walk.forEach(function (w) { w.lay(true); });
        /* 걷는 자리를 보도로 옮긴 뒤에 보니 건물에 걸리는 곳(지도의 도로와 건물이 조금 어긋난 곳): 건물의 그쪽을 잘라 냄 */
        T.walk.forEach(function (w) { for (var s = 3; s < w.len - 3; s += 1.5) { var p = w.at(s); T.bld.forEach(function (b) { if (Math.abs(p[0] - b.c[0]) < b.r + 1 && Math.hypot(p[0] - b.c[0], p[1] - b.c[1]) < b.r + 1 && gapTo(b.p, p) < 0.8) trim(b, p, w.at(s - 1.5), w.at(s + 1.5)); }); } });
        /* 더 높은 건물 안에 통째로 들어 있는 건물(지도에 같은 건물이 두 번 그려진 곳)은 뺌 */
        T.bld.forEach(function (a) { a.off = a.p.length < 3 || T.bld.some(function (b) { return b !== a && !b.off && a.h <= b.h && Math.hypot(a.c[0] - b.c[0], a.c[1] - b.c[1]) < b.r && a.p.every(function (q) { return gapTo(b.p, q) < 0.6; }); }); });
        T.bld = T.bld.filter(function (b) { return !b.off; });
        /* 추천 학원이 있는 건물(노란색): 학원의 위치를 품고 있거나 6m 안에 있는 건물. 지도에 없으면 그 자리에 4층 건물을 세우고, 세울 자리도 없으면 30m 안에서 가장 가까운 건물 */
        var home = null; T.bld.forEach(function (b) { var e = gapTo(b.p, T.goal); if (!e) b.goal = T.home = true; if (e < best) { best = e; home = b; } });
        if (best > 6) { var own = lot(T); if (own) { T.bld.push(home = own); T.made = true; } } if (home) { home.goal = T.home = true; if (home.k) T.bld.forEach(function (b) { if (b.k === home.k) b.goal = true; }); }
        /* 경로가 아래로 지나가는 고가도로: 땅 위에 그리면 길을 건너는 것처럼 보이므로 그리지 않음 */
        var over = []; T.road.forEach(function (r) { if (r.up) T.walk.forEach(function (w) { w.way.forEach(function (q, i) { var p = w.way[i - 1]; if (!p) return; var u = q[0] - p[0], v = q[1] - p[1], x = r.b[0] - r.a[0], y = r.b[1] - r.a[1], k = u * y - v * x; if (Math.abs(k) < 0.6 * Math.hypot(u, v) * r.r * 2) return; var t = ((r.a[0] - p[0]) * y - (r.a[1] - p[1]) * x) / k, z = ((r.a[0] - p[0]) * v - (r.a[1] - p[1]) * u) / k; if (t >= 0 && t <= 1 && z >= 0 && z <= 1) over.push([p[0] + u * t, p[1] + v * t, x / r.r / 2, y / r.r / 2]); }); }); });
        T.road = T.road.filter(function (r) { return !r.up || !over.some(function (o) { return Math.hypot(r.c[0] - o[0], r.c[1] - o[1]) < 260 && Math.abs((r.b[0] - r.a[0]) * o[2] + (r.b[1] - r.a[1]) * o[3]) > r.r * 1.6; }); });
        /* 가로수와 전봇대: 지도에 없는 것이라 큰길에는 나무를 8m마다, 좁은 길에는 전봇대를 32m마다 세움. 차도, 건물, 걷는 길, 횡단보도와 겹치는 자리와 도착해서 학원을 바라보는 자리는 비움 */
        row.forEach(function (p) {
          if (!near(p, 110) || T.walk.some(function (w) { return toLine(w.way[w.way.length - 1], T.goal, p) < 12; }) || T.prop.some(function (q) { return Math.hypot(p[0] - q[0], p[1] - q[1]) < 5; }) || T.road.some(function (r) { return Math.hypot(p[0] - r.c[0], p[1] - r.c[1]) < r.r + r.w / 2 + 2 && toLine(r.a, r.b, p) < r.w / 2 + 0.3; }) || T.bld.some(function (b) { return Math.hypot(p[0] - b.c[0], p[1] - b.c[1]) < b.r + 2 && gapTo(b.p, p) < 1.3; })) return;
          if (T.walk.some(function (w) { return w.way.some(function (q, i) { return i && toLine(w.way[i - 1], q, p) < 1.2; }) || w.zeb.concat(w.lit).some(function (z) { var x = (p[0] - z.o[0]) * z.o[2] + (p[1] - z.o[1]) * z.o[3], y = (p[1] - z.o[1]) * z.o[2] - (p[0] - z.o[0]) * z.o[3]; return x > -4 && x < z.W + 4 && Math.abs(y) < 4.5; }); })) return;
          T.prop.push(p);
        });
        end(T.bld.length + T.road.length > 0);
      });
    }).catch(function () { done(false); });
    return T;
  };
  /* 주차된 차가 서 있는 자리를 지나는 경로는 보도 쪽으로 1.5m 비켜 걷게 함. z 횡단보도, p 경로 위의 점 */
  function aside(z, p) {
    var a = p[0] - z.o[0], b = p[1] - z.o[1], x = a * z.o[2] + b * z.o[3], y = b * z.o[2] - a * z.o[3]; if (x < -1.5 || x > 4 || y > -0.5 || y < -24) return p;
    var k = Math.min(1, (-0.5 - y) / 2, (24 + y) / 4), m = (-1.5 - x) * k; return [p[0] + z.o[2] * m, p[1] + z.o[3] * m];
  }
  /* 지도에 보도가 따로 없는 길에서는 경로가 차도 한가운데를 지나므로, 걷는 자리를 길가로 옮김. 보도를 그리는 길(foot)은 보도로, 좁은 길은 길 가장자리로 옮기고, 횡단보도에서는 원래 자리를 그대로 걸음.
     큰길에서는 경로 계산(pipeline/routes.py의 major)에서 고른 쪽(L.e)만 걷고, 건너는 곳(turn)에서는 큰길을 곧게 가로지름.
     1.5m마다 왼쪽과 오른쪽의 자리를 비교해(건물이나 다른 차도와 겹치는지, 위험 격자의 색이 달라지는지, 길을 얼마나 자주 건너는지) 전체 값이 가장 작은 순서를 고름. 돌려주는 값은 1.5m마다의 자리 */
  function curb(T, P, L, raw) {
    var n = Math.ceil(L.len / 1.5) + 1, N = [], best = [], from = [], off = [], Q = [], i, j, k, it, hop = P.zeb.concat(P.lit, P.big).filter(function (z) { return z.turn; }).sort(function (p, q) { return p.at[0] - q.at[0]; }), span = P.zeb.concat(P.lit).filter(function (z) { return !z.turn; }).map(function (z) { return z.at; });
    var wide = T.road.filter(function (r) { return r.big && !r.up; });
    /* 점 p에서 u 쪽으로 걸을 때, 나란한 도로 r의 가운데가 오른쪽으로 몇 m 떨어져 있는지. 나란하지 않거나 옆에 없으면 null */
    var across = function (r, p, u) { var l = r.r * 2 || 1, e = [(r.b[0] - r.a[0]) / l, (r.b[1] - r.a[1]) / l], t = (p[0] - r.a[0]) * e[0] + (p[1] - r.a[1]) * e[1]; if (t < -2 || t > l + 2 || Math.abs(u[0] * e[1] - u[1] * e[0]) > 0.5) return null; return (r.a[1] + e[1] * t - p[1]) * u[0] - (r.a[0] + e[0] * t - p[0]) * u[1]; };
    var side = function (s) { var h = 0; (L.e || []).forEach(function (e) { if (s >= e[0] && s <= e[1]) h = e[2]; }); return h; }, part = function (s) { return hop.filter(function (z) { return s > z.at[0] + z.at[1] / 2; }).length; };
    /* 학교 땅이 어느 쪽에 있는지: 오른쪽이면 양수, 왼쪽이면 음수, 가까이에 없으면 0 */
    var yard = function (p, u) { var g = [-8, 8].map(function (d) { var q = [p[0] - u[1] * d, p[1] + u[0] * d]; return T.land.reduce(function (m, l) { return l.k === 'school' ? Math.min(m, gapTo(l.p, q)) : m; }, 40); }); return g[0] - g[1]; };
    var near = T.road.filter(function (r) { return r.w > 4 && P.way.some(function (q) { return Math.hypot(q[0] - r.c[0], q[1] - r.c[1]) < r.r + 90; }); });
    for (i = 0; i < n; i++) {
      var s = Math.min(L.len, i * 1.5), p = raw(s), a = raw(s - 4), b = raw(s + 4), l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], on = null, O = [0], C = [0];
      var end = (i < 2 || i > n - 3) && !side(s), pin = span.some(function (x) { return s > x[0] - 2 && s < x[0] + x[1] + 2; }), here = near.filter(function (r) { return Math.hypot(p[0] - r.c[0], p[1] - r.c[1]) < r.r + r.w / 2 + 14; });
      if (!pin) here.forEach(function (r) { var m = (r.r * 2) || 1, e = [(r.b[0] - r.a[0]) / m, (r.b[1] - r.a[1]) / m]; if (Math.abs(u[0] * e[1] - u[1] * e[0]) < 0.42 && toLine(r.a, r.b, p) < r.w / 2 && (!on || r.w > on[0].w)) on = [r, e]; });
      if (!on && !pin && side(s)) wide.forEach(function (r) { var g = across(r, p, u), l = r.r * 2 || 1; if (g !== null && Math.abs(g) < 45 && (!on || Math.abs(g) < on[2])) on = [r, [(r.b[0] - r.a[0]) / l, (r.b[1] - r.a[1]) / l], Math.abs(g)]; });      /* 큰길을 따라 걷는데 경로의 선이 굽은 도로에서 벗어난 곳 */
      if (end && !on) pin = true;      /* 시작과 끝이 차도 위가 아니면 그 자리를 그대로 */
      if (on) {
        var r = on[0], e = on[1], mid = (r.a[0] - p[0]) * -e[1] + (r.a[1] - p[1]) * e[0]; if (u[0] * e[0] + u[1] * e[1] < 0) mid = -mid;      /* 길의 가운데가 오른쪽으로 몇 m 떨어져 있는지 */
        var v = T.level(p), h = r.big ? side(s) || (Math.abs(mid) > 3 ? (mid > 0 ? -1 : 1) : 0) : 0, far = mid * h + r.w / 2;      /* 계산에서 정한 쪽이 없으면 경로의 선이 있는 쪽 */
        O = (r.foot ? [r.w / 2 + 1.1, r.w / 2 - 0.8] : [r.w / 2 - 0.8]).reduce(function (o, d) { return o.concat([mid - d, mid + d]); }, [0]);
        if (h) { wide.forEach(function (o) { var g = across(o, p, u); if (g !== null && Math.abs(g - mid) < 34) far = Math.max(far, g * h + o.w / 2); }); O = [1.1, 1.1, 1.1, 2.6, -0.8].map(function (d) { return h * (far + d); }); }      /* 중앙분리대로 나뉜 길은 두 줄이므로 바깥쪽 줄의 보도로 */
        C = O.map(function (d, k) { var q = [p[0] - u[1] * d, p[1] + u[0] * d]; if (!k) return h ? 60 : 6; return (r.foot && k > 2 ? 2 : 0) + (T.level(q) === v ? 0 : T.level(q) > 2 || v > 2 ? 6 : 3) + (T.bld.some(function (b) { return Math.hypot(q[0] - b.c[0], q[1] - b.c[1]) < b.r + 1 && gapTo(b.p, q) < 0.7; }) ? 60 : 0) + (here.some(function (o) { return o !== r && o.w >= 6 && toLine(o.a, o.b, q) < o.w / 2 - (r.w < 10 ? 1 : 0) && toLine(o.a, o.b, p) > o.w / 2; }) ? 4 : 0); });
        var to = end ? (i < 2 ? yard(p, u) : (T.goal[1] - p[1]) * u[0] - (T.goal[0] - p[0]) * u[1]) : 0; if (to) C = C.map(function (c, k) { return c + (O[k] * to < 0 ? 5 : 0); });      /* 정문에서는 학교 쪽, 도착할 때는 학원 쪽 길가를 먼저 고름 */
      }
      N.push({ p: p, u: u, O: O, C: C, pin: pin, part: part(s) }); best.push([]); from.push([]);
      for (k = 0; k < O.length; k++) { var m0 = 1e9, f0 = 0; if (!i) m0 = 0; else for (j = 0; j < N[i - 1].O.length; j++) { var c0 = best[i - 1][j] + 3 * Math.abs(O[k] - N[i - 1].O[j]); if (c0 < m0) { m0 = c0; f0 = j; } } best[i][k] = m0 + C[k]; from[i][k] = f0; }
    }
    for (i = n - 1, k = best[i].indexOf(Math.min.apply(null, best[i])); i >= 0; k = from[i][k], i--) off[i] = N[i].O[k];
    for (it = 0; it < 3; it++) off = off.map(function (d, i) { if (N[i].pin) return d; var t = 0, c = 0; for (var j = Math.max(0, i - 3); j <= Math.min(n - 1, i + 3); j++) if (N[j].part === N[i].part) { t += off[j]; c++; } return t / c; });
    Q = N.map(function (o, i) { return [o.p[0] - o.u[1] * off[i], o.p[1] + o.u[0] * off[i]]; });
    for (it = 0; it < 16; it++) Q = Q.map(function (q, i) { if (N[i].pin || !i || i === n - 1 || N[i - 1].part !== N[i + 1].part) return q; var m = 0; for (var j = Math.max(0, i - 4); j <= Math.min(n - 1, i + 4); j++) m = Math.max(m, Math.abs(off[j])); m = 0.5 * Math.min(1, m / 2); return [q[0] + m * ((Q[i - 1][0] + Q[i + 1][0]) / 2 - q[0]), q[1] + m * ((Q[i - 1][1] + Q[i + 1][1]) / 2 - q[1])]; });
    /* 큰길을 건너는 곳의 자리. 큰길을 따라 걷다가 옆으로 갈라지는 큰길의 어귀를 건널 때는 걷던 보도를 그대로 이어 건넘. 시작과 끝은 화면에 그리는 도로의 가장자리에 맞춤 */
    hop.forEach(function (z) {
      var m = z.at[0] + z.at[1] / 2, i = Math.max(0, Math.min(n - 1, Math.round(m / 1.5))), c = [z.o[0] + z.o[2] * z.W / 2, z.o[1] + z.o[3] * z.W / 2], lo = 1e9, hi = -1e9;
      if (side(m) && Math.abs(N[i].u[0] * z.o[2] + N[i].u[1] * z.o[3]) > 0.8) c = Q[i].slice();
      T.road.forEach(function (r) {
        var u = r.b[0] - r.a[0], v = r.b[1] - r.a[1], k = z.o[2] * v - z.o[3] * u, l = r.r * 2; if (!r.big || r.up || Math.abs(k) < l * 0.6) return;
        var a = r.a[0] - c[0], b = r.a[1] - c[1], t = (a * v - b * u) / k, q = (a * z.o[3] - b * z.o[2]) / k * l; if (Math.abs(t) > z.W / 2 + 10 || q < -4 || q > l + 4) return; var half = r.w / 2 * l / Math.abs(k); lo = Math.min(lo, t - half); hi = Math.max(hi, t + half);
      });
      if (hi > lo) z.W = hi - lo; else lo = -z.W / 2; z.o[0] = c[0] + z.o[2] * lo; z.o[1] = c[1] + z.o[3] * lo;
    });
    /* 횡단보도의 시작과 끝을 곧게 잇고, 그 앞뒤의 걷는 자리를 횡단보도까지 조금씩 옮겨 이어지게 함 */
    hop.forEach(function (z, h) {
      var g = Math.max(0, z.at[0]), e = Math.min(L.len, z.at[0] + z.at[1]), i0 = Math.ceil(g / 1.5), i1 = Math.min(n - 1, Math.floor(e / 1.5)), to = function (s) { var d = (s - g) / Math.max(1, e - g) * z.W; return [z.o[0] + z.o[2] * d, z.o[1] + z.o[3] * d]; };
      var pull = function (i, step, end, stop) {
        if (i < 0 || i > n - 1) return; var d = [end[0] - Q[i][0], end[1] - Q[i][1]], m = Math.max(4, Math.min(16, Math.ceil(Math.hypot(d[0], d[1]) / 1.5 * 1.6)), 1), q, t; m = Math.min(m, Math.max(1, Math.abs(stop - i)));
        for (q = 0; q < m; q++) { var w = i + q * step; if (w < 0 || w > n - 1) return; t = 1 - q / m; Q[w] = [Q[w][0] + d[0] * t, Q[w][1] + d[1] * t]; }
      };
      pull(i0 - 1, -1, to(g), h ? Math.floor((hop[h - 1].at[0] + hop[h - 1].at[1]) / 1.5) : 0); pull(i1 + 1, 1, to(e), h < hop.length - 1 ? Math.ceil(hop[h + 1].at[0] / 1.5) : n - 1);
      for (i = i0; i <= i1; i++) Q[i] = to(i * 1.5);
    });
    /* 건너는 곳이 아닌데 큰길 안으로 들어간 자리: 모퉁이를 돌 때 지도의 선이 길 한가운데까지 갔다 오는 곳이므로, 들어가기 전과 나온 뒤의 보도를 곧게 이음 */
    var deep = function (i) { var q = Q[i], s = i * 1.5; return !hop.some(function (z) { return s > z.at[0] - 2 && s < z.at[0] + z.at[1] + 2; }) && wide.some(function (r) { return Math.hypot(q[0] - r.c[0], q[1] - r.c[1]) < r.r + r.w && toLine(r.a, r.b, q) < r.w / 2 - 0.1; }); };
    var bad = Q.map(function (q, i) { return deep(i); }), held = function (i) { return hop.some(function (z) { return i * 1.5 > z.at[0] - 2 && i * 1.5 < z.at[0] + z.at[1] + 2; }); };
    for (i = 1; i < n - 1; i++) if (bad[i]) {
      var a0 = Q[i - 1], top = null; for (j = i + 1; j < n && j < i + 46 && !held(j); j++) {      /* 나온 뒤의 자리 가운데, 곧게 이었을 때 큰길 안을 가장 덜 지나는 곳. 나뉜 길의 가운데로 잠깐 나온 곳은 지나침 */
        if (bad[j]) continue; var b0 = Q[j], l0 = Math.hypot(a0[0] - b0[0], a0[1] - b0[1]), in0 = 0; if (l0 > 60) break;
        for (k = 1; k < 8; k++) { var q0 = [a0[0] + (b0[0] - a0[0]) * k / 8, a0[1] + (b0[1] - a0[1]) * k / 8]; if (wide.some(function (r) { return Math.hypot(q0[0] - r.c[0], q0[1] - r.c[1]) < r.r + r.w && toLine(r.a, r.b, q0) < r.w / 2 - 0.4; })) in0 += l0 / 8; }
        if (!top || in0 < top[1] - 1.5) top = [j, in0]; if (in0 < 0.1) break;
      }
      if (top) { j = top[0]; for (k = i; k < j; k++) { var f = (k - i + 1) / (j - i + 1), b1 = Q[j]; Q[k] = [a0[0] + (b1[0] - a0[0]) * f, a0[1] + (b1[1] - a0[1]) * f]; bad[k] = false; } i = j; }
    }
    /* 정문이나 학원의 자리가 차도 한가운데에 있으면 길가에서 시작하고 길가에서 끝남 */
    var mid = function (i) { var q = Q[i]; return bad[i] || T.road.some(function (r) { return r.w >= 6 && !r.up && Math.hypot(q[0] - r.c[0], q[1] - r.c[1]) < r.r + r.w && toLine(r.a, r.b, q) < r.w / 2 - 1.2; }); };
    [[0, 1], [n - 1, -1]].forEach(function (o) { var c = 0, m; while (c < 20 && o[0] + o[1] * c >= 0 && o[0] + o[1] * c < n && mid(o[0] + o[1] * c)) c++; if (!c || c > 19 || held(o[0])) return; var P0 = Q.slice(); for (m = 0; m < 2 * c; m++) { var g = o[0] + o[1] * (c + m / 2), f0 = Math.floor(g), f1 = Math.ceil(g), w = g - f0; if (!P0[f0] || !P0[f1]) return; Q[o[0] + o[1] * m] = [P0[f0][0] + (P0[f1][0] - P0[f0][0]) * w, P0[f0][1] + (P0[f1][1] - P0[f0][1]) * w]; } });
    Q.push(Q[n - 1]); return Q;
  }
  /* 점 q에서 두 점 a, b를 이은 선까지의 거리 */
  function toLine(a, b, q) { var u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * u + (q[1] - a[1]) * v) / (u * u + v * v || 1))); return Math.hypot(a[0] + u * t - q[0], a[1] + v * t - q[1]); }
  /* 점 q에서 다각형 P까지의 거리. 안에 있으면 0 */
  function gapTo(P, q) {
    var hit = false, d = 1e9; P.forEach(function (a, i) {
      var b = P[(i + 1) % P.length], u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * u + (q[1] - a[1]) * v) / (u * u + v * v || 1))); d = Math.min(d, Math.hypot(a[0] + u * t - q[0], a[1] + v * t - q[1]));
      if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) hit = !hit;
    }); return hit ? 0 : d;
  }
  function sizeOf(P) { return Math.abs(P.reduce(function (n, a, i) { var b = P[(i + 1) % P.length]; return n + a[0] * b[1] - b[0] * a[1]; }, 0)) / 2; }
  /* 건물의 가운데(꼭짓점의 평균) c와, 거기서 가장 먼 꼭짓점까지의 거리 r */
  function round(b) { var c = b.c = [0, 0], n = b.p.length; b.r = 0; b.p.forEach(function (a) { c[0] += a[0] / n; c[1] += a[1] / n; }); b.p.forEach(function (a) { b.r = Math.max(b.r, Math.hypot(a[0] - c[0], a[1] - c[1])); }); }
  /* 건물 b에서, 점 p를 지나 q에서 r로 걷는 길에 걸리는 쪽을 길에서 1.2m 떨어진 곳까지 잘라 내고 넓게 남는 쪽을 둠. 남은 것이 20㎡보다 작으면 비움 */
  function trim(b, p, q, r) {
    var l = Math.hypot(r[0] - q[0], r[1] - q[1]) || 1, n = [-(r[1] - q[1]) / l, (r[0] - q[0]) / l], o = p[0] * n[0] + p[1] * n[1], A = cut(b.p, [n[0], n[1], o + 1.2]), B = cut(b.p, [-n[0], -n[1], 1.2 - o]);
    if (sizeOf(B) > sizeOf(A)) A = B; b.p = sizeOf(A) < 20 ? [] : A; round(b);
  }
  /* 지도에 학원 건물이 없을 때 T.goal에 세울 건물. 가장 가까운 길과 나란히 놓고, 길이나 걷는 자리, 다른 건물과 겹치면 길에서 물리거나 작게 함 */
  function lot(T) {
    var g = T.goal, e = null, d = 1e9, feet = [], out = null, by = function (c, r) { return Math.hypot(c[0] - g[0], c[1] - g[1]) < r + 24; };
    var road = T.road.filter(function (r) { return !r.up && by(r.c, r.r + r.w); }), bld = T.bld.filter(function (b) { return by(b.c, b.r); }); road.forEach(function (r) { var l = toLine(r.a, r.b, g); if (l < d) { d = l; e = r; } });
    T.walk.forEach(function (w) { for (var s = 0; s <= w.len; s += 1.5) { var p = w.at(s); if (by(p, 0)) feet.push(p); } });
    var l = e ? e.r * 2 || 1 : 1, u = e ? [(e.b[0] - e.a[0]) / l, (e.b[1] - e.a[1]) / l] : [1, 0], n = [-u[1], u[0]]; if (e && (g[0] - e.a[0]) * n[0] + (g[1] - e.a[1]) * n[1] < 0) n = [-n[0], -n[1]];
    [[13, 10], [11, 8], [8, 7], [6, 6]].some(function (z) {
      return [0, 1.5, 3, 4.5, 6, 8, 10, -5, -7, -9, 13, 16, -12, -15, 20].some(function (k) {
        var c = [g[0] + n[0] * k, g[1] + n[1] * k], at = function (i, j) { return [c[0] + u[0] * z[0] * i + n[0] * z[1] * j, c[1] + u[1] * z[0] * i + n[1] * z[1] * j]; }, P = [at(-0.5, -0.5), at(0.5, -0.5), at(0.5, 0.5), at(-0.5, 0.5)];
        var Q = P.concat([c, at(0, -0.5), at(0, 0.5), at(-0.5, 0), at(0.5, 0)]);
        if (Q.some(function (q) { return road.some(function (r) { return toLine(r.a, r.b, q) < r.w / 2 + 1; }) || bld.some(function (b) { return gapTo(b.p, q) < 0.6; }); }) || feet.some(function (p) { return gapTo(P, p) < 1.2; }) || bld.some(function (b) { return b.p.some(function (q) { return gapTo(P, q) < 0.6; }); })) return false;
        out = { p: P, h: 12.4, c: c, r: Math.hypot(z[0], z[1]) / 2 }; return true;
      });
    });
    return out;
  }
  /* 두 점 사이를 건물이 가리는지 확인 */
  function hidden(B, p, q) {
    var side = function (a, b, c) { return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0; };
    return B.some(function (b) { return b.p.some(function (a, i) { var e = b.p[(i + 1) % b.p.length]; return side(p, q, a) !== side(p, q, e) && side(a, e, p) !== side(a, e, q); }); });
  }

  /* 가상 공간을 눈의 위치(x, y, z)에서 yaw 방향(북쪽 0도, 동쪽 90도)으로 본 모습. 땅(도로, 횡단보도, 50m 위험 격자, 경로)을 먼저 그리고 그 위에 건물과 자동차를 세움.
     T HG.town의 결과 · S.k 걷는 경로의 순서 · S.safe 안전경로인지(길을 초록색으로) · S.at 지금 서 있는 횡단보도의 순서와 그곳의 자동차 [순서, {W, gap, van, side, mark, ghost}] */
  HG.stroll = function (cx, w, h, T, S) {
    var a = S.yaw * Math.PI / 180, fx = Math.cos(a), fy = Math.sin(a), P = T.walk[S.k] || T.walk[0], me = [S.x, S.y];
    var ahead = function (c, r, far) { var dx = c[0] - S.x, dy = c[1] - S.y, d = dx * fx + dy * fy; return d > -r - 4 && d < far + r && Math.abs(dy * fx - dx * fy) < (Math.max(0, d) + r) * 1.1 + r + 12; };
    var bld = S.over ? [] : T.bld.filter(function (b) { return ahead(b.c, b.r, 190); });
    return HG.eye(cx, w, h, Object.assign({}, S, { bld: bld, ground: function (poly, within, crossing) {
      var strip = function (p, q, r, col) { var l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = -(q[1] - p[1]) / l * r, v = (q[0] - p[0]) / l * r; poly([[p[0] - u, p[1] - v, 0], [p[0] + u, p[1] + v, 0], [q[0] + u, q[1] + v, 0], [q[0] - u, q[1] - v, 0]], col); };
      var disc = function (c, r, col) { for (var O = [], i = 0; i < 10; i++) O.push([c[0] + Math.cos(i * 0.2 * Math.PI) * r, c[1] + Math.sin(i * 0.2 * Math.PI) * r, 0]); poly(O, col); };
      var road = T.road.filter(function (r) { return ahead(r.c, r.r + r.w, 170); }), far = 27, k, i, e;
      for (k = Math.floor((S.x - far) / 1.5); k <= (S.x + far) / 1.5; k++) strip([k * 1.5, S.y - far], [k * 1.5, S.y + far], 0.012 + 0.0009 * Math.abs(k * 1.5 - S.x), '#9f9487');      /* 보도블록의 줄눈: 1.5m마다 */
      for (k = Math.floor((S.y - far) / 1.5); k <= (S.y + far) / 1.5; k++) strip([S.x - far, k * 1.5], [S.x + far, k * 1.5], 0.012 + 0.0009 * Math.abs(k * 1.5 - S.y), '#9f9487');
      road.forEach(function (r) { var q = r.w / 2 + (r.w > 4 ? 0.3 : 0.1), c = r.w > 4 ? '#d2cfc9' : '#c4baad'; strip(r.a, r.b, q, c); disc(r.a, q, c); disc(r.b, q, c); });      /* 연석 */
      road.forEach(function (r) { var c = r.w > 4 ? ROAD : '#bdb2a5'; strip(r.a, r.b, r.w / 2, c); disc(r.a, r.w / 2, c); disc(r.b, r.w / 2, c); }); road.forEach(function (r) { if (r.w >= 10 && !r.one) strip(r.a, r.b, 0.1, EDGE); });
      var zebra = function (only) { P.zeb.concat(P.lit, P.big.filter(function (z) { return z.at[5]; })).forEach(function (z) { if (ahead(z.o, 45, 110)) within(z.o, function () { crossing(z.W, z.row === undefined ? 12 : 30, only); }); }); };
      zebra('road');
      T.cell.forEach(function (c) {      /* 50m 격자의 보행 위험도를 길 위에 겹침: 상위 3%는 빨간색, 상위 7%는 주황색 */
        if (!ahead([c[0] + 25, c[1] + 25], 36, 220)) return; var hot = c[2] === 3; poly([[0, 0], [50, 0], [50, 50], [0, 50]].map(function (p) { return [c[0] + p[0], c[1] + p[1], 0]; }), hot ? 'rgba(229,40,28,.46)' : 'rgba(255,154,31,.13)');
        if (!hot) for (var g = 6; g < 100; g += 6) strip([c[0] + Math.min(50, g), c[1] + Math.max(0, g - 50)], [c[0] + Math.max(0, g - 50), c[1] + Math.min(50, g)], 0.11, 'rgba(255,154,31,.72)');      /* 상위 7%는 3D 거리처럼 주황색 빗금 */
      });
      zebra('paint');
      for (k = -3; k <= 3; k++) { i = T.grid[0] + (Math.round((S.x - T.grid[0]) / 50) + k) * 50; e = T.grid[1] + (Math.round((S.y - T.grid[1]) / 50) + k) * 50; strip([i, S.y - 150], [i, S.y + 150], 0.09, 'rgba(255,255,255,.75)'); strip([S.x - 150, e], [S.x + 150, e], 0.09, 'rgba(255,255,255,.75)'); }      /* 50m 격자의 선 */
      [[0.235, '#fff'], [0.165, S.safe ? SAFE : '#46535f']].forEach(function (o) { P.way.forEach(function (q, i) { var p = P.way[i - 1], l = p && Math.hypot(q[0] - p[0], q[1] - p[1]); if (l > 0.05 && P.dash[i] !== 2 && ahead([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], l / 2 + 2, 190)) { strip(p, q, o[0], o[1]); if (!P.dash[i]) disc(q, o[0], o[1]); } }); });
      P.mark.forEach(function (m) { if (!ahead(m, 0.5, 46)) return; poly([[0.16, 0], [0.05, 0.11], [-0.06, 0.11], [0.05, 0], [-0.06, -0.11], [0.05, -0.11]].map(function (q) { return [m[0] + m[2] * q[0] - m[3] * q[1], m[1] + m[3] * q[0] + m[2] * q[1], 0]; }), '#fff'); });      /* 가는 방향을 알리는 꺾쇠: 2m마다 */
    }, stand: function (cast, within, poly) {
      if (S.over) { if (S.at) within(P.zeb[S.at[0]].o, function () { cast(S.at[1]); }); return; }
      var up = S.grow === undefined ? 1 : S.grow;
      T.prop.filter(function (q) { return ahead(q, 2, 95); }).map(function (q) { return [Math.hypot(q[0] - S.x, q[1] - S.y), q]; }).sort(function (p, q) { return q[0] - p[0]; }).forEach(function (o) {
        var q = o[1], tree = q[2] === 'tree', k = tree ? 1.1 : 0.3; if (o[0] < 0.9 || [-k, k].some(function (s) { return hidden(bld, me, [q[0] - fy * s, q[1] + fx * s]); })) return;
        var far = Math.min(0.72, o[0] / 130), at = function (s, z) { return [q[0] - fy * s, q[1] + fx * s, z * up]; }, box = function (r, z0, z1, col) { poly([at(-r, z0), at(r, z0), at(r, z1), at(-r, z1)], mix(col, '#d5d9dc', far)); };
        var blob = function (s, z, r, m, col) { for (var O = [], i = 0; i < 11; i++) O.push(at(s + Math.cos(i / 5.5 * Math.PI + 0.3) * r, z + Math.sin(i / 5.5 * Math.PI + 0.3) * r * m)); poly(O, mix(col, '#d5d9dc', far)); };
        if (tree) {
          var big = 0.85 + 0.3 * Math.abs(Math.sin(q[0] * 1.7 + q[1] * 2.3)), pad = function (r, dx, dy, col) { for (var O = [], i = 0; i < 9; i++) O.push([q[0] + dx + Math.cos(i / 4.5 * Math.PI) * r, q[1] + dy + Math.sin(i / 4.5 * Math.PI) * r, 0]); poly(O, col); };
          if (o[0] < 60) { pad(1.5 * big, 0.5, -0.7, 'rgba(20,16,10,.2)'); pad(0.5, 0, 0, '#5b4b3d'); }      /* 나무 그림자와 나무를 심은 자리 */
          box(0.13, 0, 2.6 * big, '#6e5c4b'); blob(0.25 * big, 3.75 * big, 1.35 * big, 1, '#45602f'); blob(-0.45 * big, 4.1 * big, 1.25 * big, 1, '#557436'); blob(0.2 * big, 4.7 * big, 1.15 * big, 0.95, '#64853e'); blob(-0.3 * big, 4.95 * big, 0.7 * big, 0.9, '#7b9a4d');
        }
        else { box(0.15, 0, 8.6, '#8b9096'); [0.5, 0.8, 1.1, 1.4].forEach(function (z, i) { box(0.155, z, z + 0.3, i % 2 ? '#1b1c1f' : SIGN); }); box(0.8, 7.5, 7.62, '#6d7278'); box(0.62, 8, 8.1, '#6d7278'); }
      });
      P.lit.forEach(function (z) {      /* 보행 신호등: 횡단보도 건너편 왼쪽과 오른쪽 */
        if (!ahead(z.o, 20, 110)) return; [-2.9, 2.9].forEach(function (b) {
          var a = z.W + 0.9, at = function (q, h) { return [z.o[0] + z.o[2] * a - z.o[3] * (b + q), z.o[1] + z.o[3] * a + z.o[2] * (b + q), h * up]; }, pane = function (q0, q1, h0, h1, col) { poly([at(q0, h0), at(q1, h0), at(q1, h1), at(q0, h1)], col); };
          if (hidden(bld, me, at(0, 0))) return; pane(-0.06, 0.06, 0, 3.3, '#4b5057'); pane(-0.27, 0.27, 2.25, 3.3, '#111214'); pane(-0.18, 0.18, 2.82, 3.2, '#5b1a17'); pane(-0.18, 0.18, 2.36, 2.74, '#3ddc74');
        });
      });
      P.zeb.map(function (z, i) { return [Math.hypot(z.o[0] - S.x, z.o[1] - S.y), z, i]; }).sort(function (p, q) { return q[0] - p[0]; }).forEach(function (q) {
        var z = q[1], now = S.at && S.at[0] === q[2] ? S.at[1] : null; if (!now && (!z.row || !ahead(z.o, 20, 75) || hidden(bld, me, [z.o[0] + z.o[3] * 5, z.o[1] - z.o[2] * 5]))) return;      /* 건물에 가려진 차는 그리지 않음 */
        within(z.o, function () { cast(now || { W: z.W, gap: 2.6 }); });
      });
    } }));
  };

  /* 위에서 본 작은 지도: 가는 방향이 위쪽. 도로, 건물, 50m 위험 격자, 경로, 횡단보도와 지금 위치 */
  HG.plan = function (cx, w, h, T, S) {
    var a = S.yaw * Math.PI / 180, co = Math.cos(a), si = Math.sin(a), q = w / 190, P = T.walk[S.k] || T.walk[0], X = function (p) { var dx = p[0] - S.x, dy = p[1] - S.y; return [w / 2 + (dy * co - dx * si) * q, h * 0.66 - (dx * co + dy * si) * q]; };
    var near = function (c, r) { return Math.hypot(c[0] - S.x, c[1] - S.y) < 170 + r; }, path = function (A, shut) { cx.beginPath(); A.forEach(function (p, i) { var c = X(p); cx[i ? 'lineTo' : 'moveTo'](c[0], c[1]); }); if (shut) cx.closePath(); }, line = function (A, r, col) { path(A); cx.lineWidth = r; cx.strokeStyle = col; cx.stroke(); };
    cx.fillStyle = '#eef1f3'; cx.fillRect(0, 0, w, h); cx.lineCap = cx.lineJoin = 'round';
    T.road.forEach(function (r) { if (near(r.c, r.r)) line([r.a, r.b], Math.max(1, r.w * q), r.w > 4 ? '#fff' : '#f7f8f9'); });
    T.bld.forEach(function (b) { if (near(b.c, b.r)) { path(b.p, 1); cx.fillStyle = b.goal ? SIGN : '#cfd7dd'; cx.fill(); } });
    T.cell.forEach(function (c) { if (!near([c[0] + 25, c[1] + 25], 36)) return; path([[c[0], c[1]], [c[0] + 50, c[1]], [c[0] + 50, c[1] + 50], [c[0], c[1] + 50]], 1); cx.fillStyle = c[2] === 3 ? 'rgba(229,40,28,.5)' : 'rgba(255,154,31,.38)'; cx.fill(); cx.lineWidth = 1; cx.strokeStyle = 'rgba(255,255,255,.9)'; cx.stroke(); });
    line(P.way, 6.5, '#fff'); line(P.way, 3.6, S.safe ? SAFE : '#3b4854');
    T.bld.forEach(function (b) { if (b.goal) { path(b.p, 1); cx.lineWidth = 2; cx.strokeStyle = INK; cx.stroke(); } });
    var x = w / 2, y = h * 0.66; cx.beginPath(); [[0, -11], [8, 8], [0, 4], [-8, 8]].forEach(function (p, i) { cx[i ? 'lineTo' : 'moveTo'](x + p[0], y + p[1]); }); cx.closePath(); cx.lineWidth = 4; cx.strokeStyle = '#fff'; cx.stroke(); cx.fillStyle = INK; cx.fill();      /* 지금 위치와 보는 방향 */
  };

  /* 블렌더로 만든 부품으로 세운 3D 거리(site/assets/street/, 원본은 street3d/와 blender/). 시뮬레이션을 열거나 #eye가 가까워지면 받아서 거리를 보여 줌.
     투영이 같으므로 가려진 차의 점선, 키 재기 자, 글자의 자리는 위의 HG.eye가 그대로 계산함(S.over).
     3D가 중간에 빠지지 않게 함
     - 준비되는 동안에는 준비 중이라고 알리고, 2D로 그린 거리로 바꾸지 않음
     - 느린 기기에서는 해상도를 낮출 뿐 끄지 않음(street.js의 pace). 그래픽 장치가 없는 컴퓨터에서도 CPU로 3D를 그림
     - 받지 못한 파일은 다시 받고, 그래픽이 끊기면(webglcontextlost) 처음부터 다시 준비함
     - 3D 화면은 하나만 만들어 돌려 쓰고, 나중에 연 화면을 닫으면 앞의 화면에 돌려줌(line)
     WebGL 2를 쓸 수 없는 브라우저와, 해상도를 가장 낮춰도 느린 컴퓨터에서만 HG.eye와 HG.stroll로 그린 2D 거리를 보여 줌 */
  HG.world = (function () {
    var ask = window.HG_GL /* 시험하거나 촬영할 때만 사용. 0 3D를 그리지 않음 · 1 아무리 느려도 가장 선명하게 그림 · 2 아무리 느려도 화소만 줄이고 3D를 유지 */, any = ask === 1, small = window.matchMedia && matchMedia('(max-width:700px),(pointer:coarse)').matches, kind = -1, world = null, job = null, line = [] /* 3D를 쓰는 화면들. 맨 뒤가 지금 보이는 화면 */, cur = null, busy = false, broke = 0;
    /* 3D를 그릴 수 있는 정도. 2 그래픽 장치로 그림 · 1 CPU로 그림(가볍게) · 0 그릴 수 없음 */
    function able() {
      var g = null, i, x, name; if (kind >= 0) return kind; if (ask === 0 || navigator.deviceMemory < 2) return kind = 0;
      try { g = document.createElement('canvas').getContext('webgl2'); } catch (e) {} if (!g) return kind = 0;
      i = g.getExtension('WEBGL_debug_renderer_info'); x = g.getExtension('WEBGL_lose_context'); name = g.getParameter(i ? i.UNMASKED_RENDERER_WEBGL : g.RENDERER) || ''; if (x) x.loseContext();
      return kind = any || !/swiftshader|llvmpipe|softpipe|software|basic render/i.test(name) ? 2 : 1;
    }
    /* auto: 누르지 않아도 화면을 내리면 나오는 장면. 데이터 절약을 켠 기기에서는 3D로 바꾸지 않음 */
    function may(auto) { return able() > 0 && !(auto && (navigator.connection || {}).saveData); }
    function last() { return line[line.length - 1]; }
    function tell(v) { var me = last(); if (me && me.step) me.step(v); }
    function script(src, n) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = function () { s.remove(); if (n) setTimeout(function () { script(src, n - 1).then(ok, no); }, 1200); else no(); }; document.head.appendChild(s); }); }
    function drop() { var w = world; world = job = null; if (w) { try { w.stop(); } catch (e) {} w.canvas.remove(); } }
    function load() {
      if (job) return job; var at = HG.B + '/assets/street/', cv = document.createElement('canvas'); cv.className = 'gl'; cv.setAttribute('aria-hidden', 'true');
      cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); if (!world || world.canvas !== cv) return; drop(); take(); if (++broke < 5) next(); else line.slice().forEach(part); });
      job = (window.Street ? Promise.resolve() : script(at + 'street.js?v=' + (document.body.dataset.st || ''), 3)).then(function () {
        return window.Street(cv, at, { any: true, fix: any, aa: able() > 1, small: small || able() < 2, least: able() < 2 ? 1.4e5 : 0, shadow: small ? 1024 : 2048, step: function (v) { tell(0.7 * v); }, tired: function () { if (!ask && cur) part(cur); } });
      }).then(function (w) { return world = w; });
      job.catch(function () { job = null; }); return job;
    }
    function take() { var c = cur; cur = null; if (!c) return; c.host.classList.remove('real'); if (world) world.canvas.remove(); c.on(null, true); }      /* 지금 화면에서 3D를 떼어 냄. 곧 다시 붙임 */
    function part(me) { var i = line.indexOf(me); if (i >= 0) line.splice(i, 1); if (cur === me) take(); me.on(null); next(); }      /* 이 화면은 2D로 */
    function next() {
      var me = last(), T; if (busy || !me || me === cur) return; busy = true; function gone() { return last() !== me; }
      load().then(function (w) {
        if (gone()) return; take(); T = me.T; tell(0.72); return new Promise(function (ok) { setTimeout(ok, 30); }).then(function () {
          w.size(me.host.clientWidth, me.host.clientHeight, Math.min(small ? 1.75 : 2, window.devicePixelRatio || 1)); w.build(T); tell(0.82); return w.ready();
        }).then(function (r) {
          if (gone()) return; if (me.T !== T) w.build(me.T); if (!ask && r.least > (me.auto ? 110 : 300)) return part(me);      /* 화소를 가장 적게 써도 1초에 세 장(화면을 내리면 나오는 장면은 아홉 장)을 그리지 못하는 컴퓨터에서는 2D로 */
          if (world !== w) throw 0;      /* 준비하는 동안 그래픽이 끊김 */
          tell(1); cur = me; w.canvas.style.opacity = me.host.classList.contains('wait') ? 0 : 1; me.host.insertBefore(w.canvas, me.host.firstChild); me.on(w); void w.canvas.offsetWidth; w.canvas.style.opacity = 1; me.host.classList.add('real');      /* 준비 화면 위로 서서히 나타남 */
        });
      }).catch(function () { if (world) drop(); if (++me.bad < 4) setTimeout(next, 1500 * me.bad); else part(me); }).then(function () { busy = false; if (gone()) next(); });
    }
    return {
      able: may,
      early: function () { if (able() > 1) load().catch(function () {}); },      /* 버튼에 손을 대거나 마우스를 올리면 미리 받음 */
      /* host 화면을 넣을 자리 · T 거리(HG.town) · step(0~1) 준비된 정도 · on(W)은 준비되면 W, 잠시 뗄 때는 null과 true, 3D로 그리지 못하면 null로 부름. 돌려주는 함수를 부르면 끝내고, 그 함수의 swap(T)은 거리만 바꿈 */
      open: function (host, T, on, step, auto) {
        var me = { host: host, T: T, on: on, step: step, auto: auto, bad: 0 }, stop = function () { var i = line.indexOf(me); if (i < 0) return; line.splice(i, 1); if (cur === me) { cur = null; host.classList.remove('real'); if (world) world.canvas.remove(); } next(); };
        stop.swap = function (T) { me.T = T; if (cur === me) { world.build(T); on(world); } }; line.push(me); next(); return stop;
      },
      /* 횡단보도 한 곳의 값(HG.street)을 거리로: 곧은 길 하나와 실제 건물, 길가의 나무와 전봇대 */
      cross: function (D) {
        var prop = [], y, W = D.W; for (y = -8; y > -150; y -= 8) { if (Math.round(y / 8) % 4) prop.push([-1.25, y - 1, 'tree']); prop.push([W + 1.25, y + 2, 'tree']); } for (y = 9; y < 150; y += 8) prop.push([-1.25, y, 'tree'], [W + 1.25, y + 3, 'tree']); var post = []; for (y = -130; y < 140; y += 32) post.push([W + 0.7, y, 'pole']);
        prop = prop.filter(function (q) { return !post.some(function (p) { return Math.hypot(p[0] - q[0], p[1] - q[1]) < 3; }); }).concat(post); prop = prop.filter(function (q) { return !(D.bld || []).some(function (b) { return gapTo(b.p, q) < 1.2; }); });
        return { bld: D.bld || [], road: [{ a: [W / 2, -200], b: [W / 2, 200], w: W, c: [W / 2, 0], r: 200, big: true }], prop: prop, cell: [], goal: [20, 0], ks: ['short'], walk: [{ len: 0, at: function () { return [-1, 0]; }, zeb: [{ o: [0, 0, 1, 0], W: W, at: [0, W], row: true }], lit: [], big: [] }] };
      }
    };
  })();

  /* 횡단보도 한 곳을 사람의 눈으로 보여 주는 화면. 첫 화면의 #eye와, 저절로 눈높이가 낮아지는 화면(box) 두 곳에서 사용: 학원 페이지의 창, 공유한 링크로 열리는 /eye/
     0) ‘아이 눈’과 ‘운전자 눈’을 누르면 보는 사람이 바뀜. 운전자 눈(turnTo, ride)에서는 횡단보도 앞에 서 있는 우리 아이를 운전석에서 찾음. ‘10m 비우면’을 누르면 주차된 차가 10m 뒤로 옮겨 가고, 가려졌던 차가 아이 눈에 보임.
        주소 끝에 #driver나 #10m를 붙이면 그 화면부터 열림
     1) 화면을 내리면 눈높이가 어른(150cm)에서 아이(키보다 12cm 낮은 높이)로 내려감. 가려진 차의 자리는 점선으로 표시. 우리 아이 키에 맞춰 눈높이를 바꿀 수 있음
     2) ‘차가 보이면 누르기’: 차가 실제 속도(시속 30km)로 달려오고, 보이는 순간 화면을 누르면 아이 앞까지 몇 초 남았는지 알려 줌.
        어른 눈높이에서 한 번 한 다음, 휴대폰을 아이 눈높이까지 내리면(동작 센서, 또는 버튼) 방금 본 차가 가려지고, 그 높이에서 한 번 더 함 */
  function watch(sec, D, box) {
    var road = $('.eye-road', sec), view = $('.eye-view', sec), cv = $('canvas', view), cx = cv.getContext('2d'), tag = $('.eye-tag', view), lv = $('.eye-lv', view), board = $('.board', view), big = $('b', board), small = $('span', board);
    var real = null /* 3D 거리 */, shut = null, hope = false /* 3D를 준비하는 중 */, ADULT = 1.5, V = 30 / 3.6, w = 0, h = 0, was = '', wait = 0, low = null, last = 0, T = null, lift = null, asked = false, fine = 2, tune = HG.tune(), step = 0 /* 앞 장을 그린 뒤로 지난 시간 */, born = 0, cm = Math.max(100, Math.min(150, +HG.store('hg.kid') || 122)), seat = false /* 운전자 눈으로 보는 중 */, room = false /* 횡단보도 앞 10m를 비운 상태 */, gap = 2.6 /* 주차된 차의 앞 범퍼 위치 */, spot = 0, cam = { d: 18, yaw: 103, zoom: 3 }, h2 = $('.eye-view>h1,.eye-view>h2', sec), said = h2 && h2.innerHTML;
    var hand = window.matchMedia && matchMedia('(pointer:coarse)').matches && 'DeviceMotionEvent' in window, calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    board.insertAdjacentHTML('beforeend', '<div class="eye-set" hidden><label>우리 아이 키 <b></b><input type="range" min="100" max="150"></label><button type="button" class="btn" data-go>직접 확인하기</button></div>' +
      '<button type="button" class="btn eye-down" data-down hidden>아이 눈높이로 낮추기</button><div class="eye-end" hidden><p class="eye-t"><span>어른 눈높이</span><i></i><b></b></p><p class="eye-t low"><span>아이 눈높이</span><i></i><b></b></p><div>' + (box && box.next ? '<button type="button" class="btn" data-walk>이 길을 미리 걸어 보기</button>' : '<a class="btn" href="' + (box ? HG.B + '/' : '') + '#find">우리 아이 가는 길 확인하기</a>') + '<button type="button" class="btn" data-told>결과 공유하기</button><button type="button" class="btn" data-go>다시 해 보기</button></div></div>');
    var set = $('.eye-set', board), bar = $('input', set), down = $('.eye-down', board), end = $('.eye-end', board); bar.value = cm;
    view.insertAdjacentHTML('beforeend', '<div class="eye-who" role="group" aria-label="보는 사람과 조건" hidden><button type="button" data-who="0" aria-pressed="true">아이 눈</button><button type="button" data-who="1" aria-pressed="false">운전자 눈</button><button type="button" data-who="2" aria-pressed="false">10m 비우면</button></div>');
    var under = 0, who = $('.eye-who', view); who.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) turnTo(+b.dataset.who); });
    sec.classList.add('on'); view.tabIndex = -1;
    function kid() { return (cm - 12) / 100; }
    function sec1(d) { return (Math.round(Math.max(0, d) / V * 10) / 10).toFixed(1); }      /* 거리(m) → 시속 30km로 달릴 때 걸리는 시간(초) */
    function at(z, d) { return { W: D.W, x: -0.35, z: z, van: d - 4.9, gap: room ? 12.2 : 2.6 }; }
    function far() { return (room ? HG.eye.FAR10 : FAR)[cm - 100]; }      /* 우리 아이 키에서 차가 보이기 시작하는 거리 */
    function size() {
      var out = Math.max(0, -sec.getBoundingClientRect().left), e = window.devicePixelRatio || 1, k = Math.min(Math.max(1, fine), e);      /* out: 스크롤 막대가 있는 컴퓨터에서 화면 밖으로 나간 폭. 그대로 두면 오른쪽 자의 숫자가 잘림 */
      view.style.width = Math.min(sec.offsetWidth, document.documentElement.clientWidth) + 'px'; view.style.marginLeft = out + 'px'; view.style.setProperty('--out', out + 'px');
      who.style.top = (box && box.top ? box.top + 12 : h2 ? h2.offsetTop + h2.offsetHeight - 34 : 16) + 'px';      /* 제목의 글자 바로 아래. 제목 아래쪽 46px은 글자를 읽기 쉽게 하는 그늘 */
      under = parseFloat(who.style.top) + 84;      /* 차와 아이의 이름표를 올릴 수 있는 가장 높은 자리: 버튼(52px) 바로 아래 */
      w = view.clientWidth; h = view.clientHeight; cv.width = w * k; cv.height = h * k; cx.setTransform(k, 0, 0, k, 0, 0); if (real) real.size(w, h, Math.min(hand ? 1.75 : 2, e)); was = ''; draw(); }
    /* 3D로 바꿈. 준비되는 동안에는 같은 거리를 미리 그려 둔 그림(style.css의 eye.webp)을 보여 주고, 10초가 지나면 2D로 그린 거리를 먼저 보여 줌 */
    function wish(on) { hope = on; view.classList.toggle('wait', on); was = ''; soon(); }
    function join() {
      var town = HG.world.cross(D), me; if (shut) return shut.swap(town); if (!HG.world.able(!box)) return wish(false); wish(true);
      me = shut = HG.world.open(view, town, function (W, again) { if (W && hope && !room) born = 0; real = W; wish(!W && !!again); if (W) size(); }, function (v) { view.style.setProperty('--v', v); }, !box); setTimeout(function () { if (shut === me && hope) wish(false); }, 10000);
    }
    function leave() { if (shut) shut(); shut = real = null; wish(false); }
    function look(S) {      /* 거리를 그림: 3D가 준비되면 3D로, 그 위에 점선과 자를 겹침 */
      if (hope) { S.over = true; var o = HG.eye(cx, w, h, S); cx.clearRect(0, 0, w, h); return o; }
      if (!real) return HG.eye(cx, w, h, S);
      real.draw({ dt: T && T.s === 'run' ? step : 0, x: S.x, y: S.y || 0, z: S.z, yaw: S.yaw, fov: S.fov, zoom: S.zoom || 1, hx: S.hx, hy: S.hy, k: 0, kid: S.kid, at: [0, { W: S.W, gap: S.gap, van: S.van, side: S.side, mark: S.mark, room: S.room }] }); S.over = true; return HG.eye(cx, w, h, S);
    }
    function tell(k, a, b, part) {      /* 안내판: 색, 큰 글, 작은 글, 함께 보여 줄 것(set 키와 시작 버튼, down 낮추기 버튼, end 결과) */
      board.className = 'board ' + k; big.textContent = a; small.textContent = b; set.hidden = part !== set; down.hidden = part !== down; end.hidden = part !== end; who.hidden = part !== set && part !== end;
    }
    /* 0 아이 눈
       1 운전자 눈: 같은 횡단보도를 운전석에서 봄. 아이는 횡단보도 앞에 서 있고, 주차된 차에 가려진 모습은 옅게 비쳐 보임. ‘직접 찾아보기’를 누르면 차가 시속 30km로 횡단보도에 다가감
       2 10m 비우면: 아이 눈으로 보는 동안 주차된 차가 10m 뒤로 옮겨 가고, 가려졌던 차가 보임. 이 상태에서도 ‘직접 확인하기’로 몇 초 전부터 보이는지 잴 수 있음 */
    function turnTo(n) {
      seat = n === 1; room = n === 2; T = null; was = ''; HG.$$('button', who).forEach(function (b, i) { b.setAttribute('aria-pressed', String(i === n)); }); if (h2) h2.innerHTML = [said, '운전자 눈에도<br>아이가 보이지 않습니다', '횡단보도 앞 10m를 비우면<br>아이 눈에도 차가 보입니다'][n];
      $('[data-go]', set).textContent = seat ? '직접 찾아보기' : '직접 확인하기'; HG.$$('.eye-t', end).forEach(function (t) { t.hidden = seat; }); if (seat) { gap = 2.6; cam = { d: 26, yaw: 99, zoom: 1.4 }; tall(); } else low = null; if (room) born = -1e6; size();      /* born: 저절로 낮아지는 화면에서도 바로 아이 눈높이부터 */
    }
    function ride(now, dt) {
      var run = T && T.s === 'run', d = run ? T.from - V * (now - T.at) / 1000 : T ? T.d : 18, ease = 1 - Math.exp(-dt * 5), up = h > w, vis = up || h < 480 ? board.offsetTop : h, hid, aim; if (run && d <= 0) return found(0);      /* vis: 안내판에 가려지지 않은 화면의 높이 */
      cam.d = run ? d : cam.d + (d - cam.d) * ease; aim = 90 + Math.atan2(HG.eye.seat.x(D.W) + 0.35, Math.max(0.6, cam.d)) * 180 / Math.PI - (run ? 8 * Math.min(1, cam.d / 20) : 1.5); cam.yaw += (aim - cam.yaw) * (run ? 1 - Math.exp(-dt * 9) : ease); cam.zoom += ((run ? 1.25 : T ? 2.6 : 3.6) - cam.zoom) * ease; hid = cam.d > spot;
      if (run || Math.abs(d - cam.d) > 0.02 || Math.abs(aim - cam.yaw) > 0.05) soon();
      var o = look({ W: D.W, bld: D.bld, way: [], x: HG.eye.seat.x(D.W), y: -cam.d, z: HG.eye.seat.z, yaw: cam.yaw, zoom: cam.zoom, fov: up ? 46 : 50, hx: up ? 0.5 : w >= 1000 ? 0.62 : 0.5, hy: vis < h ? 0.55 * vis / h : 0.47, gap: 2.6, kid: [cm / 100, hid && !run ? 0.6 : 0] });
      if (h >= 480 && (run || vis > h * 0.66)) cabin(vis); lv.textContent = ''; tag.textContent = run ? '' : hid ? '가려진 아이' : '아이'; if (o.kid) tag.style.transform = 'translate(' + Math.max(50, Math.min(w - 60, o.kid[0])).toFixed(1) + 'px,' + Math.max(who.hidden ? 0 : under, o.kid[1] - 4).toFixed(1) + 'px) translate(-50%,-100%)';
    }
    function cabin(y) {      /* 계기판과 핸들 */
      var r = Math.min(w * 0.3, 150), x = w > 1000 ? w * 0.62 : w * 0.34, t = y - r * 0.62, g = cx.createLinearGradient(0, t - 10, 0, t + r * 0.9), ring = function (d, wide, col) { cx.lineWidth = wide; cx.strokeStyle = col; cx.beginPath(); cx.arc(x, y + r * 0.45, d, Math.PI, 2 * Math.PI); cx.stroke(); };
      g.addColorStop(0, '#3a424a'); g.addColorStop(0.08, '#22282e'); g.addColorStop(1, '#14181c'); cx.fillStyle = g; cx.beginPath(); cx.moveTo(0, h); cx.lineTo(0, t + 18); cx.bezierCurveTo(x * 0.5, t - 8, x * 1.3, t - 10, w * 0.62, t + 6); cx.bezierCurveTo(w * 0.8, t + 22, w * 0.92, t + 24, w, t + 22); cx.lineTo(w, h); cx.fill();
      ring(r, r * 0.17, '#101418'); ring(r * 1.005, r * 0.12, '#2b3238'); ring(r * 1.05, 2, 'rgba(255,255,255,.22)');
      cx.textAlign = 'center'; cx.textBaseline = 'alphabetic'; cx.fillStyle = '#fff'; cx.font = '700 ' + Math.round(r * 0.34) + 'px "HG Sans",sans-serif'; cx.fillText('30', x, y - r * 0.2); cx.fillStyle = '#aab6bf'; cx.font = '400 ' + Math.round(r * 0.13) + 'px "HG Sans",sans-serif'; cx.fillText('km/h', x, y - r * 0.05);
    }
    function tall() {      /* 아이 눈높이까지 내려왔을 때의 안내: 키에 따라 차가 보이기 시작하는 거리 */
      var d = far(); $('b', set).textContent = cm + 'cm'; bar.setAttribute('aria-valuetext', cm + 'cm');
      if (seat) { spot = HG.eye.seat.far(cm / 100 - 0.04, D.W); return spot < 60 ? tell('hot', '운전자에게도 보이지 않습니다', '키 ' + cm + 'cm인 아이는 주차된 차에 가려져 있습니다. 운전석에서는 ' + Math.round(spot) + 'm 앞에 와서야 보입니다.', set) : tell('cross', '이 키부터는 아이가 보입니다', '키 ' + cm + 'cm인 아이는 주차된 차 위로 머리가 보입니다.', set); }      /* 머리가 4cm 넘게 보이기 시작하는 거리 */
      if (room) return tell('cross', d < 60 ? sec1(d) + '초 전부터 차가 보입니다' : '멀리서부터 차가 보입니다', '원래 주차할 수 없는 자리입니다. 비어 있으면 키 ' + cm + 'cm인 아이도 ' + (d < 60 ? Math.round(d) + 'm 앞의' : '멀리 있는') + ' 차를 볼 수 있습니다.', set);
      if (d < 60) tell('hot', d < 11.7 ? '아이 눈에는 보이지 않습니다' : '아이 눈에는 조금만 보입니다', '키 ' + cm + 'cm인 아이에게는 차가 ' + Math.round(d) + 'm 앞까지 와야 보입니다. 시속 30km면 ' + sec1(d) + '초 거리입니다.', set);
      else tell('cross', '이 키부터는 차가 보입니다', '키 ' + cm + 'cm인 아이에게는 주차된 차 위로 멀리서부터 차가 보입니다.', set);
    }
    function draw(now) {
      wait = 0; now = now || performance.now(); if (!born || hope) born = now;      /* 3D를 준비하는 동안에는 눈높이를 낮추지 않고 기다림 */
      var r = road.getBoundingClientRect(), span = Math.max(1, r.height - h), p = box ? Math.max(0.2, Math.min(0.7, 0.2 + (now - born - 1300) / (calm ? 1 : 3600))) : Math.max(0, Math.min(1, -r.top / span)), dt, z, d, mark = 1, ghost = 0; dt = Math.min(0.1, Math.max(0, (now - last) / 1000)); last = now;
      step = dt; if (T && T.s === 'run' && !real) { var f = tune(dt, fine); if (f !== fine) { fine = f; setTimeout(size, 0); } }      /* 차가 끊기지 않고 움직이게 함 */
      if (sec.open === false) return; if (T && !box && (r.top > h / 2 || r.bottom < h / 2 || (T.s === 'end' && p < 0.5))) stop();      /* 다른 곳으로 내려가면 그만둠 */
      if (r.bottom < 0 || r.top > window.innerHeight || !w) return;
      if ((seat || room) && !box && !T && p < 0.3) return turnTo(0); if (seat) return ride(now, dt);
      var goal = room ? 12.2 : 2.6; if (gap !== goal) { gap += (goal - gap) * (calm ? 1 : 1 - Math.exp(-dt * 4)); if (Math.abs(goal - gap) < 0.03) gap = goal; soon(); }      /* 주차된 차가 뒤로 옮겨 가거나 돌아옴 */
      if (box && !T && p < 0.7) soon();      /* 창에서는 화면을 내리는 대신 저절로 눈높이가 낮아짐 */
      if (T) {
        d = T.s === 'run' ? Math.max(0, T.from - V * (now - T.at) / 1000) : T.d; T.z += (T.to - T.z) * (1 - Math.exp(-dt * 3.6)); if (Math.abs(T.to - T.z) < 0.002) T.z = T.to; z = T.z;
        if (T.s === 'run' && d <= 0) { if (T.k) found(0); else { run(); small.textContent = '차가 지나갔습니다. 다시 옵니다. 보이면 바로 누르세요.'; } return; }
        T.mark += ((T.s === 'run' || T.hid ? 0 : 1) - T.mark) * (1 - Math.exp(-dt * 9)); T.ghost += ((T.hid && z < T.to + 0.03 ? 1 : 0) - T.ghost) * (1 - Math.exp(-dt * 7)); mark = T.mark; ghost = T.ghost;
        var to = T.k && T.s === 'run' && d > far() ? 82 : Math.min(82, Math.atan2(d, 3.85) * 180 / Math.PI + 8), ease = 1 - Math.exp(-dt * 6);      /* 길 끝을 보고 있다가, 차가 보이면 차를 따라 고개를 돌림 */
        T.yaw += (-to - T.yaw) * ease; T.zoom += ((T.s === 'run' ? 1.16 : 1) - T.zoom) * ease;
        if (T.s === 'drop' && z < T.to + 0.03 && !T.told) told();
        if (T.s === 'drop' && T.told && now - T.told > 2600) run();
      } else {
        var q = Math.max(0, Math.min(1, (p - 0.2) / 0.42)); z = ADULT - (ADULT - kid()) * q * q * (3 - 2 * q); d = 14.1 - 2.4 * p; ghost = Math.max(0, Math.min(1, (1.18 - z) / 0.04)) * Math.max(0, Math.min(1, (4 - gap) / 0.5)); mark = 1 - ghost;
        var under = z < kid() + 0.05; if (under !== low) { low = under; if (low) tall(); else tell('cross', '어른 눈에는 차가 보입니다', box ? '어른 눈높이 150cm에서 본 모습입니다.' : '화면을 내리면 눈높이가 아이만큼 낮아집니다.'); }
      }
      var see = [w, h, z.toFixed(3), d.toFixed(2), gap.toFixed(2), mark.toFixed(2), ghost.toFixed(2), T ? T.yaw.toFixed(1) + ',' + T.zoom.toFixed(3) : ''].join(); if (T && (see !== was || T.s === 'run' || T.s === 'drop')) soon(); if (see === was) return; was = see;
      var up = h > w, wide = !up && w >= 1000;
      var o = look({ W: D.W, bld: D.bld, way: D.way, x: -0.35, z: z, yaw: T ? T.yaw : up ? -72 : -68, zoom: T ? T.zoom : 1, side: -1, van: d - 4.9, gap: gap, room: gap - 2.6, mark: mark, ghost: ghost, tape: Math.max(4, Math.min(6.4, h / 175)), bare: T && T.s === 'run', top: box ? box.top : 0, fov: up ? 40 : 46, hx: up ? 0.43 : wide ? 0.62 : 0.5, hy: up ? 0.46 : 0.47 });
      lv.textContent = T && T.s === 'run' ? '' : '눈높이 ' + Math.round(z * 100) + 'cm'; lv.style.top = o.hy + 'px';      /* 차를 찾는 동안에는 눈높이 선과 글자가 차를 가리지 않게 지움 */
      tag.textContent = ghost > 0.5 ? '가려진 차' : mark > 0.5 ? '오는 차' + (T ? ' ' + Math.round(d) + 'm' : '') : ''; if (o.tag) tag.style.transform = 'translate(' + Math.max(50, Math.min(w - 110, o.tag[0])).toFixed(1) + 'px,' + Math.max(who.hidden ? 0 : under, o.tag[1]).toFixed(1) + 'px) translate(-50%,-100%)';
    }
    function soon() { if (!wait) wait = requestAnimationFrame(draw); }

    /* 차가 보이면 누르기 */
    function go() {      /* 아이폰은 동작 센서 권한을 물어봄. 차가 오는 동안 창이 뜨지 않도록, 처음 한 번은 대답을 받은 뒤에 시작(6초가 지나면 그냥 시작) */
      var E = window.DeviceMotionEvent, once = false, begin = function () { if (!once) { once = true; start(); } }; if (!hand || lift || asked || seat) return start(); asked = true;
      if (typeof E.requestPermission !== 'function') { sense(); return start(); }
      setTimeout(begin, 6000); E.requestPermission().then(function (s) { if (s === 'granted') sense(); begin(); }, begin);
    }
    function sense() { lift = HG.lift(); window.addEventListener('devicemotion', moved); }      /* 휴대폰을 내리는 동작을 인식할 수 있으면 사용 */
    function start() {
      var top = road.getBoundingClientRect().top + window.pageYOffset + road.offsetHeight - h; if (!box && (window.pageYOffset > top || window.pageYOffset < top - h * 0.6)) window.scrollTo({ top: top, behavior: 'instant' });
      if (seat) { T = { s: 'run', from: 42 + 12 * Math.random(), at: performance.now(), got: [] }; cam = { d: T.from, yaw: 90, zoom: 1.1 }; view.focus({ preventScroll: true }); tell('cross', '아이가 보이면 바로 누르세요', '운전석입니다. 시속 30km로 횡단보도에 다가갑니다.'); return soon(); }
      T = { z: T ? T.z : kid(), to: ADULT, d: 60, k: 0, got: [], mark: 0, ghost: 0, yaw: T ? T.yaw : h > w ? -72 : -68, zoom: T ? T.zoom : 1 }; view.focus({ preventScroll: true }); run();
    }
    function run() {
      T.s = 'run'; T.hid = T.told = 0; T.from = T.k ? 34 + 18 * Math.random() : 64; T.at = performance.now();
      tell('cross', '차가 보이면 바로 누르세요', T.k ? '아이 눈높이입니다. 차가 다시 시속 30km로 옵니다.' : '어른 눈높이입니다. 차가 시속 30km로 옵니다.'); soon();
    }
    function tap() {
      if (!T || T.s !== 'run') return; var d = T.from - V * (performance.now() - T.at) / 1000;
      if (seat) { if (d > spot) small.textContent = '아직 아이가 보이지 않습니다. 보일 때 누르세요.'; else found(d); return; }
      if (d > 0 && HG.eye.seen(at(T.z, d)) < 0.02) small.textContent = '아직 차가 보이지 않습니다. 보일 때 누르세요.'; else found(d);
    }
    function found(d) {
      T.d = Math.max(0, d); if (navigator.vibrate) try { navigator.vibrate(30); } catch (e) {}
      if (seat) { T.s = 'end'; T.got = [+sec1(T.d)]; T.d = Math.max(6.5, Math.min(T.d, 8.2)); tell('end', T.got[0] ? '지나가기 ' + T.got[0].toFixed(1) + '초 전에 찾았습니다' : '지나갈 때까지 찾지 못했습니다', '아이는 처음부터 횡단보도 앞에 서 있었습니다. ' + (spot < 60 ? '주차된 차에 가려 ' + Math.round(spot) + 'm 앞에서야 보입니다.' : ''), end); return soon(); }
      T.got[T.k] = +sec1(T.d);
      if (T.k) return result(); T.s = 'seen'; if (lift) lift(null);
      tell('cross', sec1(T.d) + '초 전에 보았습니다', '차가 아이 앞을 지나기까지 남은 시간입니다. ' + (lift ? '이제 휴대폰을 아이 눈높이까지 내려 보세요.' : '이제 아이 눈높이로 낮춰 보세요.'), down); soon();
    }
    function moved(e) { if (!T || T.s !== 'seen') return; if (lift(e) < -0.08) drop(); }
    function drop() { if (!T || T.s !== 'seen') return; T.s = 'drop'; T.k = 1; T.to = kid(); T.hid = HG.eye.seen(at(T.to, T.d)) < 0.02 ? 1 : 0; tell('cross', '눈높이를 낮추고 있습니다', ''); soon(); }
    function told() { T.told = performance.now(); if (T.hid) tell('hot', '방금 본 차가 보이지 않습니다', '차는 그대로 있지만, 아이 눈높이에서는 주차된 차에 가려집니다.'); else if (room) tell('cross', '아이 눈에도 차가 보입니다', '횡단보도 앞 10m가 비어 있어 차가 가려지지 않습니다.'); else tell('cross', '이 키에서는 차가 보입니다', '키 ' + cm + 'cm인 아이에게는 주차된 차 위로 차가 보입니다.'); }
    function result() {
      var a = T.got[0], b = T.got[1], most = Math.max(a, b, 0.1), t = HG.$$('.eye-t', end); T.s = 'end';
      [a, b].forEach(function (v, i) { $('b', t[i]).textContent = v.toFixed(1) + '초'; $('i', t[i]).style.width = Math.max(1, 100 * v / most) + '%'; });
      if (room && b) return tell('end', '아이에게도 ' + b.toFixed(1) + '초가 있습니다', '차가 보인 뒤 아이 앞을 지날 때까지의 시간입니다.' + (FAR[cm - 100] < 60 ? ' 횡단보도 바로 앞까지 주차되어 있으면 ' + sec1(FAR[cm - 100]) + '초뿐입니다.' : ''), end), soon();
      tell('end', !b ? '차가 지나갈 때까지 누르지 못했습니다' : b < a * 0.6 ? '아이에게는 ' + b.toFixed(1) + '초뿐입니다' : '아이 눈높이에서도 차가 보였습니다', b ? '차가 보인 뒤 아이 앞을 지날 때까지의 시간입니다.' : far() < 60 ? '키 ' + cm + 'cm인 아이에게는 차가 지나가기 ' + sec1(far()) + '초 전' + (room ? '부터' : '에야') + ' 보입니다.' : '차가 보이면 화면을 바로 눌러 보세요.', end); soon();
    }
    function stop() { T = null; low = null; was = ''; }
    function send(b) {
      var a = T ? T.got : [], url = location.origin + HG.B + '/eye/' + (seat ? '#driver' : room ? '#10m' : ''), text = room ? '횡단보도 앞 10m를 비웠더니, 달려오는 차를 아이 눈높이에서도 ' + a[1] + '초 전에 발견했습니다. 횡단보도에서 10m 안은 주차 금지입니다.' : seat ? '시속 30km로 달리는 운전석에서 횡단보도 앞에 서 있는 아이를 ' + (a[0] ? '지나가기 ' + a[0].toFixed(1) + '초 전에야 찾았습니다.' : '지나갈 때까지 찾지 못했습니다.') + ' 주차된 차 때문에 운전자에게도 이렇게 늦게 보입니다.' : '달려오는 차를 어른 눈높이에서는 ' + a[0] + '초 전에, 아이 눈높이에서는 ' + a[1] + '초 전에 발견했습니다. 주차된 차 때문에 아이에게는 이렇게 늦게 보입니다.';
      if (navigator.share) return navigator.share({ title: seat ? '운전석에서 아이 찾기' : room ? '횡단보도 앞 10m 비우기' : '차가 보이면 누르기', text: text, url: url }).catch(function () {});
      var done = function (ok) { b.textContent = ok ? '복사했습니다' : '복사하지 못했습니다'; setTimeout(function () { b.textContent = '결과 공유하기'; }, 2400); };
      (navigator.clipboard ? navigator.clipboard.writeText(text + ' ' + url) : Promise.reject()).then(function () { done(true); }, function () { done(false); });
    }
    board.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; if ('go' in b.dataset) go(); else if ('down' in b.dataset) drop(); else if ('walk' in b.dataset) box.next(); else send(b); });
    bar.addEventListener('input', function () { cm = +bar.value; HG.store('hg.kid', cm); was = ''; tall(); soon(); });
    view.addEventListener('pointerdown', function (e) { if (!e.target.closest('button,a,input,label')) tap(); });
    document.addEventListener('keydown', function (e) { if (T && T.s === 'run' && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); if (!e.repeat) tap(); } });
    window.addEventListener('scroll', soon, { passive: true }); window.addEventListener('resize', size); size();
    if (/^#(driver|10m)$/.test(location.hash) && !(box && box.next)) setTimeout(function () { if (!box) window.scrollTo({ top: road.getBoundingClientRect().top + window.pageYOffset + (road.offsetHeight - h) * 0.9, behavior: 'instant' }); turnTo(location.hash === '#driver' ? 1 : 2); }, 60);      /* 공유한 주소: 운전자 눈(#driver)이나 10m를 비운 상태(#10m)부터 */
    return { show: function (S, again) { D = S; was = ''; join(); if (again) { T = null; low = null; born = 0; size(); } else soon(); }, off: function () { stop(); leave(); }, near: function (yes) { if (yes && !shut) join(); else if (!yes) leave(); } };
  }
  var sec = $('#eye'), raw = $('#eyedata'); if (sec && raw) (function () {
    var eye = watch(sec, JSON.parse(raw.textContent), sec.classList.contains('solo') && { top: 0 }); if (!window.IntersectionObserver) { sec.classList.add('near'); return eye.near(true); }
    new IntersectionObserver(function (e) { var on = e[e.length - 1].isIntersecting; if (on) sec.classList.add('near'); eye.near(on); }, { rootMargin: '900px 0px' }).observe(sec);      /* 가까워지면 그림과 3D 거리를 받고, 멀어지면 3D를 비움 */
  })();      /* solo: 공유한 링크로 열리는 페이지(/eye/) */

  /* 학원 페이지의 ‘아이 눈높이에서 보기’(data-eye): 우리 아이가 가는 최단경로에 있는 신호등 없는 횡단보도를 전체 화면 창에서 같은 방식으로 보여 줌.
     횡단보도가 여러 곳이면 ‘다음’으로 넘김. 위치와 길이는 경로의 값이고, 주변 건물은 지도에서 읽음. 지도를 받지 못하면 건물 없이 보여 줌 */
  var all = HG.$$('[data-eye]'), dlg, scene, map = null, turn = 0, from, L, pts, lat, at;
  if (!window.HTMLDialogElement) all.forEach(function (b) { b.hidden = true; });
  function build() {
    dlg = document.createElement('dialog'); dlg.id = 'eye'; dlg.tabIndex = -1; dlg.setAttribute('aria-labelledby', 'eyeAt');
    dlg.innerHTML = '<div class="eye-map" aria-hidden="true"></div><div class="eye-road"><div class="eye-view"><canvas aria-hidden="true"></canvas><b class="eye-tag" aria-hidden="true"></b><b class="eye-lv" aria-hidden="true"></b>' +
      '<div class="eye-top"><h2 id="eyeAt"></h2><button type="button" class="btn" data-more>다음</button><button type="button" class="btn close" data-shut>' + HG.icon('x') + '<span>닫기</span></button></div><div class="board cross"><p role="status"><b></b> <span></span></p></div></div></div>';
    document.body.appendChild(dlg);
    scene = watch(dlg, { W: 9, bld: [], way: [] }, { top: 62, next: function () { var b = $('.feel', from.closest('.walk')); dlg.close(); b.click(); } });      /* next: ‘이 길을 미리 걸어 보기’ */
    $('[data-shut]', dlg).addEventListener('click', function () { dlg.close(); }); $('[data-more]', dlg).addEventListener('click', function () { look(at + 1); });
    dlg.addEventListener('close', function () { turn++; scene.off(); if (map) { try { map.remove(); } catch (e) {} map = null; } from.focus({ preventScroll: true }); });
  }
  function look(i) {      /* i번째 횡단보도를 보여 줌. 주변 건물은 지도가 준비되면 나타남 */
    var n = L.x.length, x, m; at = i % n; x = L.x[at]; m = Math.round(x[0] * L.m / L.len);
    $('h2', dlg).innerHTML = (m < 10 ? '정문 바로 앞' : '정문에서 ' + HG.n(m) + 'm 지점') + ' <span>신호등 없는 횡단보도' + (n > 1 ? ' ' + (at + 1) + '/' + n : '') + '</span>'; $('[data-more]', dlg).hidden = n < 2;
    scene.show(HG.street(pts, L, x, lat, map), true); if (map) map.jumpTo({ center: HG.mapkit.along(pts, x[0] / L.len, lat) });
  }
  all.forEach(function (b) { b.addEventListener('click', function () {
    if (!dlg) build(); from = b; pts = null; var id = ++turn, walk = b.closest('.walk'), K = HG.mapkit; L = JSON.parse($('.scene', walk).dataset.road).short; dlg.showModal(); look(0);
    HG.getJSON(HG.B + '/data/p/' + ($('#pst') || document.body).dataset.p + '.json').then(function (d) {
      pts = d.routes.filter(function (r) { return 's-' + r.school === walk.id; })[0].short; lat = d.lat; if (id === turn) scene.show(HG.street(pts, L, L.x[at], lat)); return K.load();
    }).then(function () {
      if (id !== turn) return; map = K.map({ container: $('.eye-map', dlg), interactive: false, center: K.along(pts, L.x[at][0] / L.len, lat), zoom: 15.2, style: { version: 8, sources: { omt: K.style(true).sources.omt }, layers: [{ id: 'b', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14 }] } });
      map.on('idle', function () { if (id === turn && map) scene.show(HG.street(pts, L, L.x[at], lat, map)); });
    }).catch(function () {});
  }); });
})();

/* ===== 11. Safari의 줄바꿈 ===== */
/* 낱말 중간에서 줄을 바꾸지 않도록 설정해도(word-break:keep-all) Safari는 문장 부호 뒤에서 줄을 바꿉니다. ‘64.8%’가 ‘64.’과 ‘8%’로, ‘203곳(54.3%)’이 ‘203곳(’과 ‘54.3%)’로 나뉘므로,
   문장 부호가 들어간 짧은 낱말을 <nobr>로 묶어 한 줄에 둡니다. 가운뎃점(·)도 앞 낱말과 묶어 줄 맨 앞에 오지 않게 합니다. 다른 브라우저에서는 실행하지 않습니다. */
(function () {
  if (!/Apple/.test(navigator.vendor || '') || !window.MutationObserver) return;
  var IN = /[.,()“”‘’'"\[\]:;!?…%&「」](?=[^ \n\t])/, NUM = /(\d[\d.,:~%]*[\d%])/, SKIP = 'script,style,svg,textarea,select,pre,code,nobr,.nb,.maplibregl-map', WIDE = 13;
  var width = function (w) { for (var k = 0, i = 0; i < w.length; i++) k += w.charCodeAt(i) > 0x2e80 ? 1 : 0.55; return k; };      /* 한글을 1로 센 너비. 이보다 넓으면 좁은 화면에서 넘칠 수 있어 숫자만 묶음 */
  function loose(t) {      /* 묶을 낱말이 있는 글자인지 확인. 글자가 바로 flex나 grid의 칸이 되는 요소는 묶으면 칸이 늘어나므로 제외 */
    var p = t.parentElement;
    return !!p && (IN.test(t.data) || t.data.indexOf(' ·') >= 0) && !p.closest(SKIP) && !/flex|grid/.test(getComputedStyle(p).display);
  }
  function tie(t) {
    var ko = /[^\x00-\xff]/.test(t.data), box = document.createDocumentFragment(), plain = '', n = 0;
    var put = function (w) { if (plain) box.appendChild(document.createTextNode(plain)); plain = ''; var e = document.createElement('nobr'); e.textContent = w; box.appendChild(e); n++; };
    if (/^ · /.test(t.data)) t.data = '\u00a0' + t.data.slice(1);      /* 링크 바로 뒤의 가운뎃점은 앞 링크와 떨어지지 않게 함 */
    (t.data.match(/[ \n\t]+|[^ \n\t]+(?: ·(?=[ \n\t]|$))?/g) || []).forEach(function (w) {
      if (!ko || !(IN.test(w) || / ·$/.test(w))) plain += w;
      else w.match(/[^·]*·|[^·]+$/g).forEach(function (x) {                   /* 가운뎃점으로 이어 쓴 목록은 가운뎃점 뒤에서 나눔 */
        if (!(IN.test(x) || / ·$/.test(x))) plain += x;
        else if (width(x) <= WIDE) put(x);
        else x.split(NUM).forEach(function (y) { if (/^\d.*[.,:]\d/.test(y)) put(y); else plain += y; });
      });
    });
    if (!n) return;
    if (plain) box.appendChild(document.createTextNode(plain));
    t.parentElement.replaceChild(box, t);
  }
  function all(root) {
    if (root.nodeType === 3) { if (loose(root)) tie(root); return; }
    if (root.nodeType !== 1 || root.closest(SKIP)) return;
    var walk = document.createTreeWalker(root, 4), t, list = []; while ((t = walk.nextNode())) if (loose(t)) list.push(t);
    list.forEach(tie);      /* 모두 확인한 뒤 한꺼번에 바꿔야 화면을 다시 계산하는 횟수가 줄어듦 */
  }
  all(document.body);
  var see = new MutationObserver(function (list) {
    list.forEach(function (r) { if (r.type === 'characterData') all(r.target); else [].forEach.call(r.addedNodes, function (e) { if (e.isConnected) all(e); }); });
    see.takeRecords();
  });
  see.observe(document.body, { childList: true, characterData: true, subtree: true });
})();
