/* 학원 가는 길 · list.js — 학교 페이지: 고른 조건에 따라 학원 목록이 바뀐다.
   종목(칩) · 순서(가까운 순 / 위험 구간 짧은 순 / AI가 많이 부른 순) · 성인 대상 빼기 · 4주 만에 처음 불린 곳만.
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
      var ok = (!leaf || (leaf === '@new' ? li.dataset.new === '1' : li.dataset.leaf.split(' ').indexOf(leaf) >= 0)) && !(hide && li.dataset.adult === '1');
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
  if (cur && cur.id === save.dataset.sid) save.textContent = '저장한 학교입니다 (다시 누르면 이번 주로 갱신)';
  save.addEventListener('click', function () {
    HG.store('hg.school', { id: save.dataset.sid, name: save.dataset.name, week: HG.WEEK, pids: items.map(function (li) { return li.dataset.pid; }) });
    save.textContent = HG.store('hg.school') ? '저장했습니다. 첫 화면에서 새로 불린 학원을 알려 드립니다.' : '이 브라우저는 저장을 막아 두었습니다.';
  });
})();
