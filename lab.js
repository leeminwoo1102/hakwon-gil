/* 그리는 속도 재기: 저장한 거리(T)를 따라 걸으며 한 장을 그리는 데 걸리는 시간(ms) */
window.LAB = (function () {
  var L = {}, BASE;
  L.load = async function (base, t) {
    BASE = base; await new Promise(function (ok, no) { var s = document.createElement('script'); s.src = base + 'street.js'; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
    var T = L.T = await (await fetch(t)).json(); T.walk.forEach(function (w) { w.at = function (g) { var P = w.pts, f = Math.max(0, Math.min(P.length - 1, g / .5)), i = Math.min(P.length - 2, Math.floor(f)), k = f - i; return [P[i][0] + (P[i + 1][0] - P[i][0]) * k, P[i][1] + (P[i + 1][1] - P[i][1]) * k]; }; }); return T.walk.map(function (w) { return w.len; });
  };
  L.make = async function (opt) {
    var cv = document.createElement('canvas'); cv.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:99999;background:#000'; document.body.appendChild(cv); var t0 = performance.now(), W = await window.Street(cv, BASE, Object.assign({ any: true }, opt)), t1 = performance.now(); W.build(L.T); var t2 = performance.now();
    L.W = W; L.cv = cv; L.made = { load: Math.round(t1 - t0), build: Math.round(t2 - t1) }; return L.made;
  };
  L.drop = function () { if (!L.W) return; L.W.stop(); var x = L.W.gl.getContext && L.W.gl.getContext().getExtension('WEBGL_lose_context'); if (x) x.loseContext(); L.cv.remove(); L.W = null; };
  L.at = function (k, g) { var w = L.T.walk[k], p = w.at(g), a = w.at(Math.max(0, g - 2.5)), b = w.at(g + 8), yaw = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI; return { x: p[0], y: p[1], z: 1.1, yaw: yaw, fov: 72, hx: .48, hy: .44, k: k }; };
  L.sync = function () { var c = L.W.gl.getContext(), b = new Uint8Array(4); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, b); };
  /* n장을 이어서 그리고 한 장마다 그리기가 끝날 때까지 기다림 */
  L.time = function (w, h, dpr, n, from, stride, k) { L.W.size(w, h, dpr); var a = []; for (var i = 0; i < n; i++) { var t = performance.now(); L.W.draw(L.at(k || 0, (from || 0) + i * (stride || .35))); L.sync(); a.push(performance.now() - t); } var s = a.slice(1).sort(function (x, y) { return x - y; }); return { first: +a[0].toFixed(1), med: +s[s.length >> 1].toFixed(1), p90: +s[Math.floor(s.length * .9)].toFixed(1), max: +s[s.length - 1].toFixed(1), px: Math.round(L.W.gl.domElement.width * L.W.gl.domElement.height / 1e4) / 100 }; };
  /* 화면 갱신에 맞춰 그릴 때의 간격 */
  L.pace = function (w, h, dpr, n, from, stride) { L.W.size(w, h, dpr); return new Promise(function (ok) { var a = [], was = 0, i = 0; (function f(t) { if (was) a.push(t - was); was = t; if (i++ >= n) { var s = a.slice().sort(function (x, y) { return x - y; }); return ok({ med: +s[s.length >> 1].toFixed(1), p90: +s[Math.floor(s.length * .9)].toFixed(1), max: +s[s.length - 1].toFixed(1), slow45: a.filter(function (v) { return v > 45; }).length, n: a.length }); } L.W.draw(L.at(0, (from || 0) + i * (stride || .35))); requestAnimationFrame(f); })(performance.now()); }); };
  L.info = function () { var r = L.W.gl.info.render; return { calls: r.calls, tris: r.triangles }; };
  return L;
})();
