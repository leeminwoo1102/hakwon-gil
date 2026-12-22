/* 학원 가는 길 · core.js — 모든 페이지가 먼저 읽는 작은 공통 부분.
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
