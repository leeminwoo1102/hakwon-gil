/* 학원 가는 길 · map3d.js — ‘3D 지도에서 따라 걷기’ ([data-map] 버튼).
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
    var H = { 3: 46, 2: 22, 1: 7 }, C = { 3: '#e5341f', 2: '#f3a712', 1: '#f2df8c' };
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
      map.addLayer({ id: 'cells', type: 'fill-extrusion', source: 'cells', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-opacity': 0.62 } });
      if (r.safe) { map.addSource('safe', { type: 'geojson', data: ln(r.safe) }); map.addLayer({ id: 'safe', type: 'line', source: 'safe', paint: { 'line-color': '#15140f', 'line-width': 4, 'line-dasharray': [0.4, 1.6] }, layout: { 'line-cap': 'round' } }); }
      map.addSource('short', { type: 'geojson', data: ln(r.short) });
      map.addLayer({ id: 'short', type: 'line', source: 'short', paint: { 'line-color': '#15140f', 'line-width': 5 }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
      map.addSource('hot', { type: 'geojson', data: { type: 'FeatureCollection', features: hot } });
      map.addLayer({ id: 'hot', type: 'line', source: 'hot', paint: { 'line-color': '#e5341f', 'line-width': 9 }, layout: { 'line-cap': 'round' } });
      map.addSource('me', { type: 'geojson', data: { type: 'Point', coordinates: [r.short[0][0], r.short[0][1]] } });
      map.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 9, 'circle-color': '#ffd400', 'circle-stroke-color': '#15140f', 'circle-stroke-width': 3 } });
      var tag = function (p, t) { var el = document.createElement('div'); el.textContent = t; el.style.cssText = 'background:#15140f;color:#faf7f0;font:700 13px/1 sans-serif;padding:5px 7px'; new maplibregl.Marker({ element: el, anchor: 'bottom' }).setLngLat([p[0], p[1]]).addTo(map); };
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
