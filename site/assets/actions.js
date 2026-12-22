/* 학원 가는 길 · actions.js — 결과를 본 뒤 화면에서 바로 이어서 하는 일.
   길 하나(article.walk)마다 ‘이제 할 일’ 버튼이 있다 (site/templates/_m.html 의 walk 매크로).

   1. [data-map]   3D 지도에서 정문→학원을 따라 걷기            → map3d.js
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
