/* 학원 가는 길 × GROV-3D — GenRank.com API로 받은 ‘AI가 이름을 부른 학원’을 GROV-3D 화면에 얹는 코드.

   GROV-3D(이민우가 만든 전국 보행 위험 3D 지도)는 빌드된 묶음으로 실리고, 이 파일은 그 엔진을
   window.__GROV__ 로만 다룬다. 여기서 하는 일:
     1. 주소의 ?p=학원&s=학교 를 읽는다.
     2. 사이트가 만든 data/p/{학원}.json 을 읽는다. 안에 든 것: GenRank.com 주간 측정
        (AI마다 최근 4주 중 부른 주, 원본 질문·브랜드 주소, 측정 주)과 학교 정문에서 걷는 길 두 개.
     3. 길 두 개(가장 짧은 길, 돌아가는 길)를 엔진의 경로 리본으로 그리고 카메라를 그 길로 옮긴다.
     4. 옆 판에 AI별 숫자와 GenRank.com 원본 링크, 측정 주를 적는다.
     5. 전국 화면에는 이번 주 AI가 부른 학원 위치를 점으로 찍는다(점 크기 = 부른 AI 수).
     6. ?s=학교 만 있으면 ‘먼저 고칠 자리’: 그 학교에서 가는 길 전부(data/s/{학교}.json)를 선으로 긋고,
        길이 가장 많이 겹치는 위험 상위 3% 칸(pipeline/spots.py 가 고른 것)에 테두리와 번호를 단다.

   상태 알림(옆 판 맨 위, role=status):
     불러오는 중  ‘3D 화면을 불러오는 중입니다’
     느림         25초가 넘으면 요약 페이지 링크를 같이 보여 준다
     실패         WebGL이 없거나 엔진이 못 뜨면 요약 페이지로 안내한다
     자료 없음    이번 주 측정에 없는 학원·학교 주소면 그렇게 적는다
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
  var body = $('hg-body'), stateBox = $('hg-state'), titleBox = $('hg-title');
  var chips = $('hg-chips'), dots = $('hg-dots');
  var G = null, rig = null, ribbon = null;
  var index = null;            // data/3d.json: 이번 주 AI가 부른 학원 전부
  var cur = null;              // 지금 보여 주는 길 { place, route, pts }
  var sch = null;              // 지금 보여 주는 학교 { lines: [{xy, lv}], spots: [{x, y, n}] } (먼저 고칠 자리)
  var flying = 0;

  /* ---------- 1. 상태 알림 ---------- */
  function say(text, kind, link) {
    stateBox.textContent = text || '';
    stateBox.dataset.kind = kind || '';
    stateBox.hidden = !text;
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
          say('느립니다. 휴대폰이나 오래된 PC에서는 요약 페이지가 더 빠릅니다.', 'slow', ['요약 페이지로', SITE + '/']);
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
    return { left: 56, right: wide ? 400 : 16, top: 96, bottom: wide ? 40 : Math.round(window.innerHeight * 0.46) };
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
  function legend() {                   // 기둥 색 = 격자의 위험 등급(공개판은 등급만 싣는다)
    var p = el('p', 'hg-legend');
    [['g1', '상위 3%'], ['g2', '상위 7%'], ['g3', '상위 20%']].forEach(function (g) {
      p.appendChild(el('i', 'c ' + g[0])); p.appendChild(document.createTextNode(g[1] + ' '));
    });
    p.appendChild(document.createTextNode('· 기둥 색은 GROV 보행 위험 등급, 노란 네모는 AI가 부른 다른 학원'));
    return p;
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
    var sub = el('p', 'hg-sub', place.leaf + ' · ' + place.region + ' · 이번 주 AI ' + n + '곳이 이름을 불렀습니다 ');
    sub.appendChild(el('small', '', '(측정 주: ' + weekLabel(place.week) + ')'));
    body.appendChild(sub);

    if (route) {
      if (route.v) body.appendChild(el('p', 'hg-verdict', route.v));      /* 길바닥 그림과 같은 한 줄: 몇 걸음 돌아가면 무엇이 줄어드는지 */
      var m = route.m, t = el('table', 'hg-cmp'), safe = m[1];
      row(t.appendChild(el('tr')), ['', key('short', '가장 짧은 길')].concat(safe ? [key('safe', '돌아가는 길')] : []), true);
      row(t.appendChild(el('tr')), ['걷는 거리', m[0].len + 'm · ' + m[0].min + '분'].concat(safe ? [safe.len + 'm · ' + safe.min + '분'] : []));
      row(t.appendChild(el('tr')), ['위험 상위 3% 구간', m[0].l3 + 'm'].concat(safe ? [safe.l3 + 'm'] : []));
      row(t.appendChild(el('tr')), ['위험 상위 7% 구간', m[0].l2 + 'm'].concat(safe ? [safe.l2 + 'm'] : []));
      row(t.appendChild(el('tr')), ['신호 없는 횡단보도', m[0].unsig + '번'].concat(safe ? [safe.unsig + '번'] : []));
      body.appendChild(t);
      body.appendChild(legend());
      if (!safe) body.appendChild(el('p', 'hg-note', '위험 구간이나 신호 없는 횡단보도가 줄어드는 다른 길은 찾지 못했습니다.'));
      if (route.round) body.appendChild(el('p', 'hg-note', '보행망 자료로는 이 길이 직선거리의 ' + (m[0].len / Math.max(1, route.crow)).toFixed(1) + '배로 돌아갑니다. 지도에 없는 통로가 있으면 실제로는 더 짧습니다.'));
      var act = el('p', 'hg-act');
      var b1 = el('button', 'hg-btn pri', '길 따라 날기'); b1.type = 'button'; b1.onclick = flyAlong;
      var b2 = el('button', 'hg-btn', '전체 보기'); b2.type = 'button'; b2.onclick = overview;
      act.appendChild(b1); act.appendChild(b2);
      body.appendChild(act);
    } else {
      body.appendChild(legend());
      body.appendChild(el('p', 'hg-note', '걸어서 20분(1.2km) 안에 초등학교 정문이 없어 길은 그리지 않았습니다.'));
    }

    body.appendChild(el('h2', '', 'AI마다 최근 4주 중 이 학원을 부른 주'));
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
        li.appendChild(el('small', '', w[3] ? '이번 주 부름' : '이번 주는 안 부름'));
        ul.appendChild(li);
      });
      body.appendChild(ul);
      var src = el('p', 'hg-src');
      src.appendChild(document.createTextNode('출처: GenRank.com · '));
      src.appendChild(link(GR + '/e/' + q.brand, 'genrank.com/ko-kr/e/' + q.brand));
      body.appendChild(src);
    });
    body.appendChild(el('p', 'hg-note', 'AI가 이름을 부른 횟수는 품질 순위가 아닙니다. GenRank.com은 이 학원을 추천하거나 보증하지 않습니다.'));

    if (school && school.places.length > 1) {
      body.appendChild(el('h2', '', school.name + '에서 걸어갈 수 있는 다른 곳 ' + (school.places.length - 1) + '곳'));
      var ol = el('ul', 'hg-list');
      school.places.forEach(function (q) {
        if (q[0] === place.id) return;
        var li = el('li'), a = link('?p=' + q[0] + '&s=' + route.school, q[1]);
        a.onclick = function (ev) { ev.preventDefault(); go(q[0], route.school, true); };
        li.appendChild(a);
        li.appendChild(el('small', '', q[2] + ' · ' + q[3] + '분' + (q[4] ? ' · 상위 3% 구간 ' + q[4] + 'm' : '')));
        ol.appendChild(li);
      });
      body.appendChild(ol);
    }
    var more = el('p', 'hg-act');
    more.appendChild(link(place.url + (route ? '#s-' + route.school : ''), '요약 페이지에서 물어볼 것·인쇄', 'hg-btn'));
    if (route) {
      var all = link('?s=' + route.school, '이 학교 길 전부와 먼저 고칠 자리', 'hg-btn');
      all.onclick = function (ev) { ev.preventDefault(); goSchool(route.school, true); };
      more.appendChild(all);
    }
    body.appendChild(more);
  }

  function panelHome() {
    body.textContent = ''; body.parentNode.scrollTop = 0;
    titleBox.textContent = 'AI가 이름을 부른 학원까지, 걷는 길을 입체로';
    var n = index ? index.places.length : 0;
    body.appendChild(el('p', 'hg-sub', '노란 점 ' + n.toLocaleString('ko-KR') + '개는 이번 주(' + weekLabel(index && index.week) +
      ') AI가 동네 학원을 물었을 때 이름을 부른 곳입니다. 점이 클수록 부른 AI가 많습니다. 기둥은 보행 위험 등급입니다.'));
    body.appendChild(legend());
    if (index) {
      var top = index.places.filter(function (p) { return p[6]; }).sort(function (a, b) { return b[4] - a[4]; }).slice(0, 6);
      body.appendChild(el('h2', '', '이번 주 AI가 가장 많이 부른 곳'));
      var ul = el('ul', 'hg-list');
      top.forEach(function (p) {
        var li = el('li'), a = link('?p=' + p[0] + '&s=' + p[6], p[1]);
        a.onclick = function (ev) { ev.preventDefault(); go(p[0], p[6], true); };
        li.appendChild(a); li.appendChild(el('small', '', p[5] + ' · AI ' + p[4] + '곳'));
        ul.appendChild(li);
      });
      body.appendChild(ul);
    }
    var more = el('p', 'hg-act');
    more.appendChild(link(SITE + '/', '우리 학교 이름으로 찾기', 'hg-btn pri'));
    body.appendChild(more);
    var src = el('p', 'hg-src');
    src.appendChild(document.createTextNode('출처: GenRank.com API v2 · '));
    src.appendChild(link(GR + '/', 'genrank.com/ko-kr'));
    body.appendChild(src);
  }

  /* ---------- 5. 화면 위 이름표와 전국 점 ---------- */
  var marks = [];                       // [{x, y, node}] 길의 양 끝 이름표
  function setMarks(list) {
    chips.textContent = '';
    marks = list.map(function (m) {
      var n = el('span', 'hg-chip ' + m.cls, m.text);
      chips.appendChild(n);
      return { x: m.xy[0], y: m.xy[1], node: n };
    });
  }
  function placeMarks() {
    marks.forEach(function (m) {
      var p = rig.project(m.x, m.y, 0);
      if (!p) { m.node.hidden = true; return; }
      m.node.hidden = false;
      m.node.style.transform = 'translate(' + Math.round(p[0]) + 'px,' + Math.round(p[1]) + 'px)';
    });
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
    c.font = "700 13px 'Gothic A1', 'Malgun Gothic', sans-serif";
    c.lineJoin = 'round';
    for (var i = 0; i < pts.length; i++) {
      var q = pts[i];
      if (cur && q.id === cur.place.id) continue;
      var p = rig.project(q.x, q.y, 0);
      if (!p || p[0] < -20 || p[1] < -20 || p[0] > w + 20 || p[1] > h + 20) continue;
      var s = near ? 5 + q.ai : 1.5 + q.ai * 0.5;
      c.fillStyle = '#ffd400'; c.strokeStyle = '#000000'; c.lineWidth = near ? 2 : 1;
      c.beginPath(); c.rect(p[0] - s, p[1] - s, s * 2, s * 2); c.fill(); c.stroke();
      shown.push([p[0], p[1], q]);
    }
    if (near && shown.length <= 60) {      // 이름은 서로 겹치지 않는 것만 적는다
      var used = [];
      shown.forEach(function (t) {
        var x = t[0] + 12, y = t[1] + 4, tw = c.measureText(t[2].name).width;
        for (var k = 0; k < used.length; k++) {
          if (x < used[k][0] + used[k][2] + 6 && x + tw + 6 > used[k][0] && Math.abs(y - used[k][1]) < 18) return;
        }
        used.push([x, y, tw]);
        c.lineWidth = 4; c.strokeStyle = '#000000'; c.fillStyle = '#fff';
        c.strokeText(t[2].name, x, y); c.fillText(t[2].name, x, y);
      });
    }
  }
  function drawSchool(c) {              // 먼저 고칠 자리: 길(흰 선, 상위 3% 구간은 붉게)과 고른 칸(노란 테두리)
    var seg = function (a, b, color, width) {
      c.strokeStyle = color; c.lineWidth = width; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
    };
    c.lineCap = 'round';
    [['#000000', 6, 0], ['#ffffff', 2.5, 0], ['#de2016', 4.5, 1]].forEach(function (pass) {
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
      [['#000000', 8], ['#ffd400', 4]].forEach(function (s) {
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
    say('이 학원의 길을 불러오는 중입니다…', 'load');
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
          setMarks([{ xy: cur.a, cls: 'a', text: route.name + ' 정문' }, { xy: cur.b, cls: 'b', text: place.name }]);
          dirty = true;
        });
      });
    }).catch(function () {
      say('이번 주 측정에 없는 학원입니다. 주소가 바뀌었거나 이번 주에는 AI가 부르지 않았습니다.', 'none', ['처음 화면으로', SITE + '/']);
    });
  }
  function goSchool(sid, push) {        // 먼저 고칠 자리: 학교 한 곳에서 가는 길 전부
    if (push) history.pushState(null, '', '?s=' + sid);
    say('이 학교의 길을 불러오는 중입니다…', 'load');
    return getJSON(SITE + '/data/s/' + sid + '.json').then(function (s) {
      stopFly(); ribbon.clear(); cur = null;
      sch = {
        lines: s.lines.map(function (l) { return { xy: xyOf(l[1]), lv: l[1].map(function (q) { return q[2]; }) }; }),
        spots: s.spots.map(function (t) { var f = G.geo.forward(t[0], t[1]); return { x: f[0], y: f[1], n: t[2], cum: t[3], gate: t[4] }; })
      };
      var gate = G.geo.forward(s.gate[0], s.gate[1]);
      setMarks([{ xy: gate, cls: 'a', text: s.name + ' 정문' }].concat(sch.spots.map(function (t, i) {
        return { xy: [t.x, t.y], cls: 'spot', text: (i + 1) + ' · 길 ' + t.n + '개' };
      })));
      panelSchool(sid, s);
      say('');
      dirty = true;
      var done = function () { document.documentElement.dataset.view3d = 'school'; dirty = true; };
      if (!sch.lines.length) { done(); return rig.flyToExtent([gate[0] - 400, gate[1] - 400, gate[0] + 400, gate[1] + 400], { tiltDeg: 40, safeInsetPx: inset() }); }
      return Promise.resolve(rig.flyToExtent(extentOf(sch.lines.map(function (l) { return l.xy; }), 80),
        { tiltDeg: 38, paddingFrac: 0.12, safeInsetPx: inset(), maxDistanceM: 4200 })).then(done);
    }).catch(function () {
      say('이번 주 이 학교 주변에서 AI가 부른 학원이 없습니다.', 'none', ['처음 화면으로', SITE + '/']);
    });
  }
  function flySpot(t) {
    stopFly();
    rig.flyToExtent([t.x - 140, t.y - 140, t.x + 140, t.y + 140], { tiltDeg: 50, safeInsetPx: inset() });
  }
  function panelSchool(sid, s) {
    body.textContent = ''; body.parentNode.scrollTop = 0;
    titleBox.textContent = s.name + ' — 먼저 고칠 자리';
    var sub = el('p', 'hg-sub', '이 학교 정문에서 이번 주 AI가 부른 학원으로 가는 가장 짧은 길 ' + s.lines.length + '개를 흰 선으로 그었습니다. 붉은 부분이 위험 상위 3% 구간, 노란 테두리가 길이 가장 많이 겹치는 칸입니다 ');
    sub.appendChild(el('small', '', '(측정 주: ' + weekLabel(s.week) + ')'));
    body.appendChild(sub);
    if (sch.spots.length) {
      var ol = el('ul', 'hg-list');
      sch.spots.forEach(function (t, i) {
        var li = el('li'), b = el('a', '', (i + 1) + '. 정문에서 ' + t.gate + 'm — 길 ' + s.walks + '개 중 ' + t.n + '개가 지나는 칸');
        b.href = '#'; b.onclick = function (ev) { ev.preventDefault(); flySpot(t); };
        li.appendChild(b);
        li.appendChild(el('small', '', i ? '앞 자리와 합치면 길 ' + t.cum + '개' : '안전시설을 놓는다면 가장 많은 길에 닿는 곳'));
        ol.appendChild(li);
      });
      body.appendChild(ol);
    } else {
      body.appendChild(el('p', 'hg-note', '이 학교에서 가는 길 두 개 이상이 함께 지나는 위험 상위 3% 칸은 없었습니다.'));
    }
    body.appendChild(legend());
    body.appendChild(el('p', 'hg-note', '‘길’은 계산한 가장 짧은 길이고 실제 통행량이 아닙니다. 위험 등급은 모델 추정이라 현장 확인이 필요합니다.'));
    var act = el('p', 'hg-act');
    act.appendChild(link(SITE + '/s/' + sid + '/#spots', '건의 문구와 위치 보기', 'hg-btn pri'));
    act.appendChild(link(SITE + '/spots/', '전국 30곳', 'hg-btn'));
    body.appendChild(act);
    body.appendChild(el('h2', '', '걸어갈 수 있는 AI 추천 학원 ' + s.places.length + '곳'));
    var ul = el('ul', 'hg-list');
    s.places.forEach(function (q) {
      var li = el('li'), a = link('?p=' + q[0] + '&s=' + sid, q[1]);
      a.onclick = function (ev) { ev.preventDefault(); go(q[0], sid, true); };
      li.appendChild(a);
      li.appendChild(el('small', '', q[2] + ' · ' + q[3] + '분' + (q[4] ? ' · 상위 3% 구간 ' + q[4] + 'm' : '')));
      ul.appendChild(li);
    });
    body.appendChild(ul);
    var src = el('p', 'hg-src');
    src.appendChild(document.createTextNode('AI가 부른 학원: 출처 GenRank.com API v2 · '));
    src.appendChild(link(GR + '/', 'genrank.com/ko-kr'));
    body.appendChild(src);
  }
  function route() {
    var q = new URLSearchParams(location.search), pid = q.get('p'), sid = q.get('s');
    if (pid) return go(pid, sid, false);
    if (sid) return goSchool(sid);
    cur = null; sch = null; if (ribbon) ribbon.clear(); setMarks([]);
    panelHome(); say('');
    document.documentElement.dataset.view3d = 'home';
    dirty = true;
  }

  /* ---------- 시작 ---------- */
  if (!webgl()) {
    say('이 기기에서는 3D 화면을 띄울 수 없습니다(WebGL2 없음). 같은 내용을 요약 페이지에서 볼 수 있습니다.', 'fail', ['요약 페이지로', SITE + '/']);
    return;
  }
  say('3D 화면을 불러오는 중입니다. 처음에는 10~20초 걸립니다.', 'load');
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
    requestAnimationFrame(loop);
    return route();
  }).catch(function () {
    say('3D 화면을 띄우지 못했습니다. 같은 내용을 요약 페이지에서 볼 수 있습니다.', 'fail', ['요약 페이지로', SITE + '/']);
  });
})();
