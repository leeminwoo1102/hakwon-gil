/* 학원 가는 길 · find.js — 첫 화면: 학교 찾기, 내 위치에서 가까운 학교, 저장한 학교의 새 학원.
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
    box.innerHTML = '<b>저장한 학교: <a href="' + B + '/s/' + sv.id + '/">' + esc(sv.name) + '</a></b><p class="state" id="svState">이번 주 목록과 견주는 중입니다…</p>';
    HG.getJSON(B + '/data/s/' + sv.id + '.json').then(function (d) {
      var old = {}; (sv.pids || []).forEach(function (p) { old[p] = 1; });
      var fresh = d.places.filter(function (p) { return !old[p[0]]; });
      $('#svState').textContent = d.week === sv.week ? '저장한 주(' + sv.week + ')와 같은 측정분입니다. 새 주 측정이 나오면 이 자리에 새로 불린 학원이 뜹니다. 지금 걸어갈 수 있는 학원 ' + d.places.length + '곳.'
        : (fresh.length ? '저장한 뒤 새로 불린 학원 ' + fresh.length + '곳: ' + fresh.slice(0, 4).map(function (p) { return p[1]; }).join(', ') + (fresh.length > 4 ? ' 외' : '') : '저장한 뒤 새로 불린 학원은 없습니다. 지금 ' + d.places.length + '곳.');
    }).catch(function () { $('#svState').className = 'state err'; $('#svState').textContent = '이번 주 목록을 불러오지 못했습니다. 학교 이름을 눌러 직접 확인해 주세요.'; });
  }
})();
