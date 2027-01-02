/* 학원 가는 길 × GROV-3D: GenRank.com API로 받은 ‘AI가 추천한 학원’을 GROV-3D 화면에 표시하는 코드입니다.

   GROV-3D(이민우가 만든 전국 보행 위험 3D 지도)는 빌드된 파일로 배포하고, 이 파일은 엔진을 window.__GROV__로만 제어합니다.
     1. 주소의 ?p=학원&s=학교를 읽습니다.
     2. 사이트에서 만든 data/p/{학원}.json을 읽습니다. GenRank.com 주간 측정(AI별 최근 4주 추천 기록, 원본 질문과 브랜드 주소, 측정 주)과
        학교 정문에서 가는 두 경로가 들어 있습니다.
     3. 최단경로와 안전경로를 엔진에 그리고, 카메라를 그 경로로 옮깁니다.
     4. 옆 패널에 AI별 추천 기록과 GenRank.com 링크, 측정 주를 표시합니다.
     5. 전국 화면에는 이번 주 AI가 추천한 학원을 점으로 표시합니다(점 크기 = 추천한 AI 수).
     6. 왼쪽 위의 버튼으로 전국 지도로 돌아가거나, 기둥을 평면으로 바꿔 격자를 지도처럼 봅니다.
     7. ?s=학교만 있으면 ‘안전시설이 먼저 필요한 곳’ 화면입니다. 그 학교에서 가는 모든 경로(data/s/{학교}.json)를 그리고,
        경로가 가장 많이 겹치는 위험 상위 3% 격자(pipeline/spots.py에서 선정)에 테두리와 번호를 표시합니다.

   상태 안내(옆 패널 맨 위, role=status)
     불러오는 중   ‘3D 화면을 불러오는 중입니다’
     지연          25초가 넘으면 기본 페이지 링크를 함께 표시
     실패          WebGL을 사용할 수 없거나 엔진이 실행되지 않으면 기본 페이지로 안내
     데이터 없음    이번 주 AI 답변에 나오지 않은 학원이나 학교 주소면 안내
*/
(function () {
  'use strict';

  var SITE = new URL('..', location.href).pathname.replace(/\/$/, '');     // 예: /hakwon-gil
  var GR = 'https://www.genrank.com/ko-kr';
  var $ = function (id) { return document.getElementById(id); };
  var el = function (tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  var km = function (v) { return Math.round(v).toLocaleString('ko-KR') + 'm'; };      // 1132 → 1,132m
  var body = $('hg-body'), stateBox = $('hg-state'), titleBox = $('hg-title');
  var chips = $('hg-chips'), dots = $('hg-dots');
  var G = null, rig = null, ribbon = null;
  var index = null;            // data/3d.json: 이번 주 AI가 추천한 학원 전부
  var cur = null;              // 지금 보여 주는 길 { place, route, pts }
  var sch = null;              // 지금 보여 주는 학교 { lines: [{xy, lv}], spots: [{x, y, n}] } (안전시설이 먼저 필요한 곳)
  var flying = 0;

  /* ---------- 1. 상태 알림 ---------- */
  function say(text, kind, link) {
    stateBox.textContent = text || '';
    stateBox.dataset.kind = kind || '';
    stateBox.hidden = !text;
    document.documentElement.classList.toggle('hg-fail', kind === 'fail');      // 3D를 열 수 없으면 진행 막대와 범례를 감추고 안내만 남김
    if (link) {
      stateBox.appendChild(document.createTextNode(' '));
      var a = el('a', '', link[0]); a.href = link[1]; stateBox.appendChild(a);
    }
  }
  function getJSON(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  /* ---------- 2. 엔진이 뜰 때까지 기다리기 ---------- */
  function engine() {
    return new Promise(function (resolve, reject) {
      var t0 = Date.now(), slow = false;
      (function poll() {
        var g = window.__GROV__;
        if (g && g.dataReady === true && g.scene && g.scene.layers && g.scene.layers.route) return resolve(g);
        if (g && g.state && g.state.boot === 'error') return reject(new Error('boot'));
        if (!slow && Date.now() - t0 > 25000) {
          slow = true;
          say('불러오는 데 시간이 걸리고 있습니다. 휴대폰이나 오래된 PC라면 기본 페이지에서 보는 것이 더 빠릅니다.', 'slow', ['기본 페이지로 이동', SITE + '/']);
        }
        if (Date.now() - t0 > 120000) return reject(new Error('timeout'));
        setTimeout(poll, 200);
      })();
    });
  }
  function webgl() {
    try { return !!document.createElement('canvas').getContext('webgl2'); } catch (e) { return false; }
  }

  /* ---------- 3. 길을 엔진의 경로 리본으로 ---------- */
  var RISK = [0, 0.3, 0.6, 1];          // 길 위 점의 위험 단계(0 없음 · 1 상위 20% · 2 상위 7% · 3 상위 3%)
  function xyOf(line) {                 // [[경도, 위도, 단계]…] → EPSG:5179 미터 [x0, y0, x1, y1 …]
    var out = new Float64Array(line.length * 2);
    for (var i = 0; i < line.length; i++) {
      var f = G.geo.forward(line[i][1], line[i][0]);
      out[2 * i] = f[0]; out[2 * i + 1] = f[1];
    }
    return out;
  }
  function viewOf(kind, line, m) {      // 엔진이 그릴 수 있는 길 하나 (숫자는 사이트가 잰 값 그대로)
    var len = Math.max(1, m.len);
    return {
      kind: kind, polyline: xyOf(line), lengthM: m.len,
      riskIntegral: m.l3 + 0.6 * m.l2 + 0.3 * m.l1,
      riskProfile: Float32Array.from(line.map(function (q) { return RISK[q[2]] || 0; })),
      maxCellScore: m.l3 ? 985 : m.l2 ? 950 : m.l1 ? 865 : 0,
      gradeShare: [m.l3 / len, m.l2 / len, m.l1 / len, 0],
      nodeIds: Float64Array.from(line.map(function (_, i) { return i; })), computeMs: 0
    };
  }
  function extentOf(arrs, pad) {
    var e = [Infinity, Infinity, -Infinity, -Infinity];
    arrs.forEach(function (a) {
      for (var i = 0; i < a.length; i += 2) {
        e[0] = Math.min(e[0], a[i]); e[2] = Math.max(e[2], a[i]);
        e[1] = Math.min(e[1], a[i + 1]); e[3] = Math.max(e[3], a[i + 1]);
      }
    });
    return [e[0] - pad, e[1] - pad, e[2] + pad, e[3] + pad];
  }
  function inset() {
    var wide = window.innerWidth > 860;
    return { left: wide ? 56 : 16, right: wide ? 400 : 16, top: wide ? 96 : 136, bottom: wide ? 40 : Math.round(window.innerHeight * 0.46) };
  }

  function drawWalk(place, route) {
    stopFly();
    ribbon.clear();
    sch = null;
    var s = viewOf('shortest', route.short, route.m[0]);
    var f = route.safe ? viewOf('safest', route.safe, route.m[1]) : null;
    var a = [s.polyline[0], s.polyline[1]], n = s.polyline.length;
    var b = [s.polyline[n - 2], s.polyline[n - 1]];
    cur = { place: place, route: route, short: s, safe: f, a: a, b: b };
    ribbon.setEndpoint('a', a);
    ribbon.setEndpoint('b', b);
    var fly = rig.flyToExtent(extentOf(f ? [s.polyline, f.polyline] : [s.polyline], 120),
      { tiltDeg: 44, paddingFrac: 0.3, safeInsetPx: inset(), maxDistanceM: 2400 });
    return Promise.resolve(fly).then(function () {
      return f ? ribbon.showBoth(s, f, true) : ribbon.show('shortest', s, true);
    }).then(function () {
      ribbon.liftCellsAlong(f || s);
      document.documentElement.dataset.view3d = 'walk';
    });
  }

  /* 길 따라 날기: 카메라와 리본 위 표식을 길을 따라 옮긴다. 화면을 건드리면 멈춘다. */
  function along(poly, t) {             // t 0–1 → [x, y, 방위각]
    var segs = [], total = 0, i;
    for (i = 2; i < poly.length; i += 2) {
      var d = Math.hypot(poly[i] - poly[i - 2], poly[i + 1] - poly[i - 1]);
      segs.push(d); total += d;
    }
    var want = t * total;
    for (i = 0; i < segs.length; i++) {
      if (want <= segs[i] || i === segs.length - 1) {
        var k = segs[i] ? Math.min(1, want / segs[i]) : 0, j = 2 * i;
        var dx = poly[j + 2] - poly[j], dy = poly[j + 3] - poly[j + 1];
        return [poly[j] + dx * k, poly[j + 1] + dy * k, Math.atan2(dx, dy) * 180 / Math.PI];
      }
      want -= segs[i];
    }
    return [poly[0], poly[1], 0];
  }
  function stopFly() { flying++; if (ribbon) ribbon.setMarker(null); }
  function flyAlong() {
    if (!cur) return;
    var me = ++flying, v = cur.safe || cur.short, poly = v.polyline;
    var ms = Math.max(9000, Math.min(26000, v.lengthM * 22)), t0 = performance.now(), head = null;
    (function step(now) {
      if (me !== flying) return;
      var t = Math.min(1, (now - t0) / ms), p = along(poly, t);
      var turn = head == null ? 0 : ((p[2] - head + 540) % 360) - 180;
      head = head == null ? p[2] : head + turn * 0.04;
      rig.setPose({ targetE: p[0], targetN: p[1], distanceM: 300, tiltDeg: 63, headingDeg: head });
      if (cur.safe) ribbon.setMarker(t);
      if (t < 1) requestAnimationFrame(step);
      else setTimeout(function () { if (me === flying) overview(); }, 900);
    })(t0);
  }
  function overview() {
    if (!cur) return;
    stopFly();
    rig.flyToExtent(extentOf(cur.safe ? [cur.short.polyline, cur.safe.polyline] : [cur.short.polyline], 120),
      { tiltDeg: 44, paddingFrac: 0.3, safeInsetPx: inset(), maxDistanceM: 2400 });
  }

  /* ---------- 4. 옆 판: AI별 숫자와 GenRank.com 원본 링크 ---------- */
  function weekLabel(w) {
    var p = (w || '').split('-');
    return p.length === 3 ? Number(p[1]) + '월 ' + Number(p[2]) + '일 주' : w;
  }
  function link(href, text, cls) {
    var a = el('a', cls || '', text); a.href = href;
    if (/^https:/.test(href)) a.rel = 'noopener';
    return a;
  }
  function row(tr, cells, th) {
    cells.forEach(function (c, i) {
      var td = el(i === 0 || th ? 'th' : 'td');
      if (c instanceof Node) td.appendChild(c); else td.textContent = c;
      if (i === 0) td.scope = 'row';
      tr.appendChild(td);
    });
    return tr;
  }
  function part(name, grade) {          // 표의 줄 이름: 구간과 그 등급
    var s = el('span', '', name); s.appendChild(el('small', '', grade)); return s;
  }
  function key(cls, text) {
    var s = el('span'); s.appendChild(el('i', 'k ' + cls)); s.appendChild(document.createTextNode(text)); return s;
  }

  function panelWalk(place, route, school) {
    body.textContent = ''; body.parentNode.scrollTop = 0;
    titleBox.textContent = route ? route.name + ' 정문 → ' + place.name : place.name;
    var nowAI = {};
    place.qs.forEach(function (q) { q.w4.forEach(function (w) { if (w[3]) nowAI[w[0]] = 1; }); });
    var n = Object.keys(nowAI).length;
    var sub = el('p', 'hg-sub', place.leaf + ' · ' + place.region + ' · 이번 주 AI ' + n + '개가 추천했습니다 ');
    sub.appendChild(el('small', '', '(측정 주: ' + weekLabel(place.week) + ')'));
    body.appendChild(sub);

    if (route) {
      if (route.v) {      /* 학원 페이지와 같은 한 줄: 얼마나 더 걸으면 위험 구간을 피하는지. ‘103m → 0m’의 가운데에서 줄이 바뀌지 않게 함 */
        var v = el('p', 'hg-verdict' + (route.no ? ' no' : ''));      /* 초록은 피할 수 있거나 위험 구간이 없을 때만 */
        route.v.split(/(\S+ → \S+)/).forEach(function (w, i) { v.appendChild(i % 2 ? el('span', '', w) : document.createTextNode(w)); });
        body.appendChild(v);
      }
      var m = route.m, t = el('table', 'hg-cmp'), safe = m[1];
      row(t.appendChild(el('tr')), ['', key('short', '최단경로')].concat(safe ? [key('safe', '안전경로')] : []), true);
      row(t.appendChild(el('tr')), ['걷는 거리', km(m[0].len) + ' · ' + m[0].min + '분'].concat(safe ? [km(safe.len) + ' · ' + safe.min + '분'] : []));
      row(t.appendChild(el('tr')), [part('사고 위험 구간', '상위 3%'), m[0].l3 + 'm'].concat(safe ? [safe.l3 + 'm'] : []));
      row(t.appendChild(el('tr')), [part('주의 구간', '상위 7%'), m[0].l2 + 'm'].concat(safe ? [safe.l2 + 'm'] : []));
      row(t.appendChild(el('tr')), ['신호등 없는 횡단보도', m[0].unsig + '곳'].concat(safe ? [safe.unsig + '곳'] : []));
      body.appendChild(t);
      if (!safe) body.appendChild(el('p', 'hg-note', '위험 구간이나 신호등 없는 횡단보도가 더 적은 다른 경로는 없습니다.'));
      if (route.round) body.appendChild(el('p', 'hg-note', '지도상으로는 이 경로가 직선거리의 ' + (m[0].len / Math.max(1, route.crow)).toFixed(1) + '배입니다. 지도에 없는 샛길이 있다면 실제로는 더 가까울 수 있습니다.'));
      var act = el('p', 'hg-act');
      var b1 = el('button', 'hg-btn pri', '경로 따라가기'); b1.type = 'button'; b1.onclick = flyAlong;
      var b2 = el('button', 'hg-btn', '전체 경로 보기'); b2.type = 'button'; b2.onclick = overview;
      act.appendChild(b1); act.appendChild(b2);
      body.appendChild(act);
    } else {
      body.appendChild(el('p', 'hg-note', '걸어서 20분(1.2km) 이내에 초등학교가 없어 경로를 표시하지 않았습니다.'));
    }

    body.appendChild(el('h2', '', 'AI별 최근 4주 추천 기록'));
    place.qs.forEach(function (q) {
      var p = el('p', 'hg-q');
      p.appendChild(document.createTextNode('질문: '));
      p.appendChild(link(GR + '/q/' + q.q, q.text));
      body.appendChild(p);
      var ul = el('ul', 'hg-ai');
      q.w4.forEach(function (w) {
        var li = el('li');
        li.appendChild(el('span', '', w[0]));
        li.appendChild(el('b', '', w[1] + '/' + w[2] + '주'));
        li.appendChild(el('small', '', w[3] ? '이번 주 추천' : '이번 주 추천 없음'));
        ul.appendChild(li);
      });
      body.appendChild(ul);
      var src = el('p', 'hg-src');
      src.appendChild(document.createTextNode('출처: GenRank.com · '));
      src.appendChild(link(GR + '/e/' + q.brand, 'genrank.com/ko-kr/e/' + q.brand));
      body.appendChild(src);
    });
    body.appendChild(el('p', 'hg-note', 'AI 추천 횟수는 품질 순위가 아닙니다. GenRank.com은 이 학원을 추천하거나 보증하지 않습니다.'));

    if (school && school.places.length > 1) {
      body.appendChild(el('h2', '', school.name + '에서 걸어갈 수 있는 다른 학원 ' + (school.places.length - 1) + '곳'));
      var ol = el('ul', 'hg-list');
      school.places.forEach(function (q) {
        if (q[0] === place.id) return;
        var li = el('li'), a = link('?p=' + q[0] + '&s=' + route.school, q[1]);
        a.onclick = function (ev) { ev.preventDefault(); go(q[0], route.school, true); };
        li.appendChild(a);
        li.appendChild(el('small', '', q[2] + ' · ' + q[3] + '분' + (q[4] ? ' · 위험 구간 ' + q[4] + 'm' : '')));
        ol.appendChild(li);
      });
      body.appendChild(ol);
    }
    var more = el('p', 'hg-act');
    more.appendChild(link(place.url + (route ? '#s-' + route.school : ''), '학원 페이지에서 자세히 보기', 'hg-btn'));
    if (route) {
      var all = link('?s=' + route.school, '이 학교의 모든 경로와 위험 지점 보기', 'hg-btn');
      all.onclick = function (ev) { ev.preventDefault(); goSchool(route.school, true); };
      more.appendChild(all);
    }
    body.appendChild(more);
  }

  function panelHome() {
    body.textContent = ''; body.parentNode.scrollTop = 0;
    titleBox.textContent = 'AI 추천 학원까지 가는 길을 3D로 보기';
    var n = index ? index.places.length : 0;
    body.appendChild(el('p', 'hg-sub', '흰 점은 이번 주(' + weekLabel(index && index.week) + ') AI가 추천한 학원 ' + n.toLocaleString('ko-KR') +
      '곳입니다. 클수록 더 많은 AI가 추천한 학원입니다. 원 안의 숫자는 시도별로 보행 위험 상위 20%에 드는 50m 격자의 수입니다(1K는 1,000개).'));
    if (index) {
      var top = index.places.filter(function (p) { return p[6]; }).sort(function (a, b) { return b[4] - a[4]; }).slice(0, 6);
      body.appendChild(el('h2', '', '이번 주에 가장 많은 AI가 추천한 학원'));
      var ul = el('ul', 'hg-list');
      top.forEach(function (p) {
        var li = el('li'), a = link('?p=' + p[0] + '&s=' + p[6], p[1]);
        a.onclick = function (ev) { ev.preventDefault(); go(p[0], p[6], true); };
        li.appendChild(a); li.appendChild(el('small', '', p[5] + ' · AI ' + p[4] + '개 추천'));
        ul.appendChild(li);
      });
      body.appendChild(ul);
    }
    var more = el('p', 'hg-act');
    more.appendChild(link(SITE + '/', '우리 아이 학교 검색하기', 'hg-btn pri'));
    body.appendChild(more);
    var src = el('p', 'hg-src');
    src.appendChild(document.createTextNode('출처: GenRank.com API v2 · '));
    src.appendChild(link(GR + '/', 'genrank.com/ko-kr'));
    body.appendChild(src);
  }

  /* ---------- 5. 화면 위 이름표와 전국 점 ---------- */
  var marks = [];                       // [{x, y, node, w, h, pair, box}] 정문, 학원, 두 경로, 위험 지점의 이름표
  function setMarks(list) {             // pair: 짝이 되는 이름표의 순서. 둘 중 화면에서 아래에 있는 것은 점의 아래에 놓음
    chips.textContent = '';
    marks = list.map(function (m) {
      var n = el('span', 'hg-chip ' + m.cls, m.text);
      chips.appendChild(n);
      return { x: m.xy[0], y: m.xy[1], node: n, w: n.offsetWidth, h: n.offsetHeight, pair: m.pair, way: m.way, box: null };
    });
  }
  function meets(a, b) { return a[0] < b[0] + b[2] + 6 && b[0] < a[0] + a[2] + 6 && a[1] < b[1] + b[3] && b[1] < a[1] + a[3]; }
  function placeMarks() {               // 이름표는 점의 위나 아래, 겹치면 옆에 놓음. 경로 이름표는 놓을 자리가 없으면 감춤(경로를 가리지 않게)
    var at = marks.map(function (m) { return rig.project(m.x, m.y, 0); }), used = [];
    marks.forEach(function (m, i) {
      var p = at[i], q = at[m.pair]; m.box = null;
      if (!p) { m.node.hidden = true; return; }
      var x = p[0] - m.w / 2, y = p[1] - m.h / 2, over = ['', x, p[1] - m.h - 16], under = ['under', x, p[1] + 16], low = !!(q && p[1] > q[1]);
      var all = m.way ? [low ? under : over] : (low ? [under, over] : [over, under]).concat([['right', p[0] + 18, y], ['left', p[0] - m.w - 18, y]]);
      var free = all.filter(function (c) { return c[1] > 3 && c[1] + m.w < window.innerWidth - 3 && !used.some(function (u) { return meets([c[1], c[2], m.w, m.h], u); }); })[0];
      m.node.hidden = !free && !!m.way;
      if (m.node.hidden) return;
      var c = free || all[0];
      m.box = [c[1], c[2], m.w, m.h]; used.push(m.box);
      ['under', 'right', 'left'].forEach(function (k) { m.node.classList.toggle(k, k === c[0]); });
      m.node.style.transform = 'translate(' + Math.round(c[1]) + 'px,' + Math.round(c[2]) + 'px)';
    });
  }
  /* 두 경로가 가장 멀리 떨어진 곳: 경로 이름표를 놓을 자리. 40m 안에서 나란히 가면 이름표를 놓지 않음 */
  function apart(one, two) {
    var far = 40, at = null, i, j, d;
    for (i = 0; i < one.length; i += 2) {
      for (d = Infinity, j = 0; j < two.length - 2; j += 2) d = Math.min(d, gap(one[i], one[i + 1], two[j], two[j + 1], two[j + 2], two[j + 3]));
      if (d > far) { far = d; at = [one[i], one[i + 1]]; }
    }
    return at;
  }
  function gap(x, y, ax, ay, bx, by) {
    var dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    return Math.hypot(x - ax - dx * t, y - ay - dy * t);
  }
  var pts = null, shown = [], dirty = true;
  function drawDots() {
    dirty = false;
    var w = window.innerWidth, h = window.innerHeight, r = window.devicePixelRatio || 1;
    if (dots.width !== Math.round(w * r)) { dots.width = Math.round(w * r); dots.height = Math.round(h * r); }
    var c = dots.getContext('2d');
    c.setTransform(r, 0, 0, r, 0, 0);
    c.clearRect(0, 0, w, h);
    shown = [];
    if (sch) drawSchool(c);
    if (!pts) return;
    var near = rig.pose().distanceM < 9000;
    c.font = "600 13px 'HG Sans', 'Malgun Gothic', sans-serif";
    c.lineJoin = 'round';
    for (var i = 0; i < pts.length; i++) {
      var q = pts[i];
      if (cur && q.id === cur.place.id) continue;
      var p = rig.project(q.x, q.y, 0);
      if (!p || p[0] < -20 || p[1] < -20 || p[0] > w + 20 || p[1] > h + 20) continue;
      var s = near ? 5 + q.ai : 1.5 + q.ai * 0.5;
      c.fillStyle = '#ffffff'; c.strokeStyle = '#0b1a26'; c.lineWidth = near ? 3 : 1;
      c.beginPath(); c.arc(p[0], p[1], s * 1.1, 0, 2 * Math.PI); c.fill(); c.stroke();
      shown.push([p[0], p[1], q]);
    }
    if (near && shown.length <= 60) {      // 이름은 이름표나 다른 이름과 겹치지 않는 것만 표시
      var used = marks.map(function (m) { return m.box; }).filter(Boolean);
      shown.forEach(function (t) {
        var x = t[0] + 12, y = t[1] + 4, me = [x, y - 13, c.measureText(t[2].name).width, 18];
        if (used.some(function (u) { return meets(me, u); })) return;
        used.push(me);
        c.lineWidth = 4; c.strokeStyle = '#0b1a26'; c.fillStyle = '#fff';
        c.strokeText(t[2].name, x, y); c.fillText(t[2].name, x, y);
      });
    }
  }
  function drawSchool(c) {              // 안전시설이 먼저 필요한 곳: 길(흰 선, 상위 3% 구간은 붉게)과 고른 칸(흰 테두리)
    var seg = function (a, b, color, width) {
      c.strokeStyle = color; c.lineWidth = width; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
    };
    c.lineCap = 'round';
    [['#0b1a26', 8, 0], ['#ffffff', 4, 0], ['#ff3b30', 5, 1]].forEach(function (pass) {
      sch.lines.forEach(function (l) {
        var prev = rig.project(l.xy[0], l.xy[1], 0);
        for (var i = 1; i < l.lv.length; i++) {
          var p = rig.project(l.xy[2 * i], l.xy[2 * i + 1], 0);
          if (prev && p && (!pass[2] || Math.max(l.lv[i - 1], l.lv[i]) === 3)) seg(prev, p, pass[0], pass[1]);
          prev = p;
        }
      });
    });
    sch.spots.forEach(function (t) {
      var q = [[-25, -25], [25, -25], [25, 25], [-25, 25]].map(function (d) { return rig.project(t.x + d[0], t.y + d[1], 0); });
      if (q.some(function (p) { return !p; })) return;
      [['#0b1a26', 8], ['#ffffff', 4]].forEach(function (s) {
        c.strokeStyle = s[0]; c.lineWidth = s[1]; c.lineJoin = 'miter';
        c.beginPath(); c.moveTo(q[0][0], q[0][1]); q.slice(1).forEach(function (p) { c.lineTo(p[0], p[1]); }); c.closePath(); c.stroke();
      });
    });
  }
  function loop() {
    placeMarks();
    if (dirty) drawDots();
    requestAnimationFrame(loop);
  }
  function hit(ev) {                    // 점을 누르면 그 학원으로
    if (!ev.target || ev.target.id !== 'gl') return;
    var best = null, bd = 16;
    shown.forEach(function (t) {
      var d = Math.hypot(t[0] - ev.clientX, t[1] - ev.clientY);
      if (d < bd) { bd = d; best = t[2]; }
    });
    if (best) go(best.id, best.school, true);
  }

  /* ---------- 6. 주소 → 화면 ---------- */
  function go(pid, sid, push) {
    if (push) history.pushState(null, '', '?p=' + pid + (sid ? '&s=' + sid : ''));
    say('경로를 불러오는 중입니다…', 'load');
    return getJSON(SITE + '/data/p/' + pid + '.json').then(function (place) {
      place.id = pid;
      var route = place.routes.filter(function (r) { return r.school === sid; })[0] || place.routes[0] || null;
      var schoolData = route ? getJSON(SITE + '/data/s/' + route.school + '.json').catch(function () { return null; }) : Promise.resolve(null);
      return schoolData.then(function (school) {
        panelWalk(place, route, school);
        say('');
        if (!route) {
          cur = null; sch = null; ribbon.clear(); setMarks([]);
          var f = G.geo.forward(place.lat, place.lon);
          document.documentElement.dataset.view3d = 'place';
          return rig.flyToExtent([f[0] - 300, f[1] - 300, f[0] + 300, f[1] + 300], { tiltDeg: 56, safeInsetPx: inset() });
        }
        return drawWalk(place, route).then(function () {
          var list = [{ xy: cur.a, cls: 'a', text: route.name + ' 정문', pair: 1 }, { xy: cur.b, cls: 'b', text: place.name, pair: 0 }];
          var s = cur.safe && apart(cur.safe.polyline, cur.short.polyline), t = s && apart(cur.short.polyline, cur.safe.polyline);
          if (s && t) list.push({ xy: s, cls: 'safe', text: '안전경로', pair: 3, way: true }, { xy: t, cls: 'short', text: '최단경로', pair: 2, way: true });
          setMarks(list); placeMarks();
          dirty = true;
        });
      });
    }).catch(function () {
      say('이번 주 AI 답변에 나오지 않은 학원이거나 주소가 바뀌었습니다.', 'none', ['첫 화면으로 이동', SITE + '/']);
    });
  }
  function goSchool(sid, push) {        // 안전시설이 먼저 필요한 곳: 학교 한 곳에서 가는 길 전부
    if (push) history.pushState(null, '', '?s=' + sid);
    say('경로를 불러오는 중입니다…', 'load');
    return getJSON(SITE + '/data/s/' + sid + '.json').then(function (s) {
      stopFly(); ribbon.clear(); cur = null;
      sch = {
        lines: s.lines.map(function (l) { return { xy: xyOf(l[1]), lv: l[1].map(function (q) { return q[2]; }) }; }),
        spots: s.spots.map(function (t) { var f = G.geo.forward(t[0], t[1]); return { x: f[0], y: f[1], n: t[2], cum: t[3], gate: t[4] }; })
      };
      var gate = G.geo.forward(s.gate[0], s.gate[1]);
      setMarks([{ xy: gate, cls: 'a', text: s.name + ' 정문', pair: 1 }].concat(sch.spots.map(function (t, i) {
        return { xy: [t.x, t.y], cls: 'spot', text: (i + 1) + '. 경로 ' + t.n + '개', pair: 0 };
      })));
      panelSchool(sid, s);
      say('');
      dirty = true;
      var done = function () { document.documentElement.dataset.view3d = 'school'; dirty = true; };
      if (!sch.lines.length) { done(); return rig.flyToExtent([gate[0] - 400, gate[1] - 400, gate[0] + 400, gate[1] + 400], { tiltDeg: 40, safeInsetPx: inset() }); }
      return Promise.resolve(rig.flyToExtent(extentOf(sch.lines.map(function (l) { return l.xy; }), 80),
        { tiltDeg: 38, paddingFrac: 0.12, safeInsetPx: inset(), maxDistanceM: 4200 })).then(done);
    }).catch(function () {
      say('이번 주에는 이 학교 주변에 AI 추천 학원이 없습니다.', 'none', ['첫 화면으로 이동', SITE + '/']);
    });
  }
  function flySpot(t) {
    stopFly();
    rig.flyToExtent([t.x - 140, t.y - 140, t.x + 140, t.y + 140], { tiltDeg: 50, safeInsetPx: inset() });
  }
  function panelSchool(sid, s) {
    body.textContent = ''; body.parentNode.scrollTop = 0;
    titleBox.textContent = s.name + ' 주변에서 안전시설이 먼저 필요한 곳';
    var sub = el('p', 'hg-sub', '이 학교 정문에서 이번 주 AI 추천 학원까지의 최단경로 ' + s.lines.length + '개를 흰 선으로 표시했습니다. 붉은 부분은 사고 위험 구간, 흰 테두리는 경로가 가장 많이 겹치는 위험 지점입니다 ');
    sub.appendChild(el('small', '', '(측정 주: ' + weekLabel(s.week) + ')'));
    body.appendChild(sub);
    if (sch.spots.length) {
      var ol = el('ul', 'hg-list');
      sch.spots.forEach(function (t, i) {
        var li = el('li'), b = el('a', '', (i + 1) + '. 정문에서 ' + t.gate + 'm, 경로 ' + s.walks + (t.n === s.walks ? '개가 모두' : '개 중 ' + t.n + '개가') + ' 지나는 곳');
        b.href = '#'; b.onclick = function (ev) { ev.preventDefault(); flySpot(t); };
        li.appendChild(b);
        li.appendChild(el('small', '', i ? '위 지점까지 합치면 경로 ' + t.cum + '개가 해당' : '안전시설을 설치한다면 가장 먼저 검토할 만한 곳'));
        ol.appendChild(li);
      });
      body.appendChild(ol);
    } else {
      body.appendChild(el('p', 'hg-note', '경로가 2개 이상 겹치는 위험 지점이 없습니다.'));
    }
    body.appendChild(el('p', 'hg-note', '경로 수는 계산한 최단경로의 수이며 실제 통행량이 아닙니다. 위험 등급은 모델이 추정한 값이므로 현장 확인이 필요합니다.'));
    var act = el('p', 'hg-act');
    act.appendChild(link(SITE + '/s/' + sid + '/#spots', '위치와 민원 문구 보기', 'hg-btn pri'));
    act.appendChild(link(SITE + '/spots/', '전국 30곳 보기', 'hg-btn'));
    body.appendChild(act);
    body.appendChild(el('h2', '', '걸어갈 수 있는 AI 추천 학원 ' + s.places.length + '곳'));
    var ul = el('ul', 'hg-list');
    s.places.forEach(function (q) {
      var li = el('li'), a = link('?p=' + q[0] + '&s=' + sid, q[1]);
      a.onclick = function (ev) { ev.preventDefault(); go(q[0], sid, true); };
      li.appendChild(a);
      li.appendChild(el('small', '', q[2] + ' · ' + q[3] + '분' + (q[4] ? ' · 위험 구간 ' + q[4] + 'm' : '')));
      ul.appendChild(li);
    });
    body.appendChild(ul);
    var src = el('p', 'hg-src');
    src.appendChild(document.createTextNode('AI 추천 학원: 출처 GenRank.com API v2 · '));
    src.appendChild(link(GR + '/', 'genrank.com/ko-kr'));
    body.appendChild(src);
  }
  function route() {
    var q = new URLSearchParams(location.search), pid = q.get('p'), sid = q.get('s');
    if (pid) return go(pid, sid, false);
    if (sid) return goSchool(sid);
    return goHome(false);
  }
  function goHome(push) {               // 전국 지도: 이번 주 AI가 추천한 학원 전부
    if (push) history.pushState(null, '', location.pathname);
    stopFly(); cur = null; sch = null; ribbon.clear(); setMarks([]);
    panelHome(); say('');
    if (window.innerWidth <= 860 && pts) rig.flyToExtent(extentOf(pts.map(function (q) { return [q.x, q.y]; }), 30000), { tiltDeg: 0, safeInsetPx: inset() });      // 좁은 화면에서는 패널 위의 남은 자리에 전국이 다 보이게
    else if (document.documentElement.dataset.view3d) rig.reset();      // 다른 화면을 보다가 돌아왔으면 카메라를 처음 위치로
    document.documentElement.dataset.view3d = 'home';
    dirty = true;
  }
  function flat() {                     // 기둥을 눕혀 격자를 지도처럼 보거나 다시 세움
    G.flat.toggle(); dirty = true;
    $('hg-flat').textContent = G.flat.on ? '기둥으로 보기' : '평면으로 보기';
  }

  /* ---------- 시작 ---------- */
  if (!webgl()) {
    var ask = new URLSearchParams(location.search), none = function (text, url) { say('이 기기에서는 3D 화면을 볼 수 없습니다(WebGL2 미지원). 기본 페이지에서 같은 내용을 볼 수 있습니다.', 'fail', [text, url]); };
    if (ask.get('p')) getJSON(SITE + '/data/p/' + ask.get('p') + '.json').then(function (p) { none(p.name + ' 가는 길 보기', p.url + (ask.get('s') ? '#s-' + ask.get('s') : '')); }).catch(function () {});
    none(ask.get('s') && !ask.get('p') ? '학교 페이지로 이동' : '기본 페이지로 이동', SITE + (ask.get('s') && !ask.get('p') ? '/s/' + ask.get('s') + '/' : '/'));
    return;
  }
  say('3D 화면을 불러오는 중입니다. 처음에는 10~20초 정도 걸립니다.', 'load');
  var boot = engine();
  var data = getJSON(SITE + '/data/3d.json').catch(function () { return null; });
  Promise.all([boot, data]).then(function (res) {
    G = res[0]; index = res[1]; rig = G.scene.rig; ribbon = G.scene.layers.route;
    if (index) {
      pts = index.places.map(function (p) {
        var f = G.geo.forward(p[2], p[3]);
        return { id: p[0], name: p[1], x: f[0], y: f[1], ai: p[4], leaf: p[5], school: p[6] };
      });
    }
    rig.onChange(function () { dirty = true; });
    window.addEventListener('resize', function () { dirty = true; });
    window.addEventListener('click', hit);
    window.addEventListener('pointerdown', function (ev) { if (ev.target && ev.target.id === 'gl') stopFly(); });
    window.addEventListener('popstate', route);
    $('hg-all').addEventListener('click', function () { goHome(true); });
    $('hg-flat').addEventListener('click', flat);
    $('hg-tool').hidden = false;
    requestAnimationFrame(loop);
    return route();
  }).catch(function () {
    say('3D 화면을 불러오지 못했습니다. 기본 페이지에서 같은 내용을 볼 수 있습니다.', 'fail', ['기본 페이지로 이동', SITE + '/']);
  });
})();
