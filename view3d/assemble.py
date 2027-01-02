#!/usr/bin/env python3
"""view3d/ -> dist/3d/ : GROV-3D 화면을 사이트의 /3d/ 주소에 추가합니다 (python view3d/assemble.py)

site/render.py 다음에 실행합니다.
  1. view3d/pack/engine.tar.gz   GROV-3D 엔진(빌드 파일)을 dist/3d/에 풉니다.
  2. view3d/pack/grid.tar.gz     격자 위치와 등급, 행정구역 이름  -> dist/3d/data/
     view3d/pack/tiles-ped.tar.gz, buildings.tar.gz   OpenStreetMap으로 만든 보행로와 건물 타일(ODbL)
  3. 엔진의 index.html에 제목과 설명, 사이트의 머리말과 옆 패널(view3d/overlay.js, overlay.css)을 넣습니다.
GenRank.com 측정값은 여기서 다루지 않습니다. 화면이 열린 뒤 overlay.js가 site/render.py에서 만든
dist/data/p/{학원}.json과 dist/data/3d.json을 읽습니다. API 키도 여기서 사용하지 않습니다.
"""
import pathlib, re, shutil, tarfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "view3d"
OUT = ROOT / "dist" / "3d"
SITE = "https://leeminwoo1102.github.io/hakwon-gil"
TITLE = "GROV-3D로 보는 AI 추천 학원 가는 길과 위험 구간 | 학원 가는 길"
DESC = ("초등학교 정문에서 AI가 추천한 동네 학원까지 가는 길을 3D 보행 위험 지도에서 보여 줍니다. "
        "최단경로와 안전경로, AI별 최근 4주 추천 기록, GenRank.com 원문 링크를 볼 수 있습니다.")

HEAD = f"""    <meta name="description" content="{DESC}" />
    <title>{TITLE}</title>
    <link rel="canonical" href="{SITE}/3d/" />
    <meta property="og:title" content="{TITLE}" />
    <meta property="og:description" content="{DESC}" />
    <meta property="og:image" content="{SITE}/3d/preview.jpg" />
    <link rel="stylesheet" href="../assets/type.css" />
    <link rel="stylesheet" href="../assets/type-more.css" />
    <link rel="stylesheet" href="./overlay.css" />
"""

# 지도의 주소 목록이나 격자 파일을 하나라도 받지 못하면 화면이 빈 채로 남으므로, 연결이 잠깐 끊긴 경우 두 번까지 다시 받음(엔진보다 먼저 실행)
AGAIN = """
    <script>(function (get) { window.fetch = function (q, o) { var n = 0, off = (o && o.signal) || (q && q.signal); return (function go() { return get(q, o).catch(function (e) { if ((off && off.aborted) || ++n > 2) throw e; return new Promise(function (ok) { setTimeout(ok, 700 * n); }).then(go); }); })(); }; })(window.fetch);</script>"""

BODY = """    <header class="hg-band">
      <a class="hg-logo" href="../"><svg viewBox="0 0 26 26" aria-hidden="true"><path d="M6 20.5V11a4 4 0 0 1 4-4h9.5" stroke="#007a50" stroke-width="4.4" stroke-linecap="round"/><circle cx="6" cy="20" r="4.6" fill="#14202b"/><path d="M15.6 2.6h8.2v8.2h-8.2z" fill="#14202b"/></svg>학원 가는 길</a>
      <nav aria-label="주 메뉴"><a href="../#find">학교 찾기</a><a href="../r/">지역</a><a href="../c/">과목</a><a href="../about/">계산 방법</a></nav>
    </header>
    <canvas id="hg-dots" aria-hidden="true"></canvas>
    <div id="hg-chips" aria-hidden="true"></div>
    <div id="hg-tool" hidden><button type="button" class="hg-btn" id="hg-all">전국 보기</button><button type="button" class="hg-btn" id="hg-flat">평면으로 보기</button></div>
    <div id="hg-key"><b>50m 격자의 보행 위험도</b><span><i class="c g1"></i>사고 위험 상위 3%</span><span><i class="c g2"></i>주의 상위 7%</span><span><i class="c g3"></i>상위 20%</span><span><i class="c dot"></i>AI가 추천한 학원</span></div>
    <aside id="hg-panel" aria-label="경로 비교">
      <p class="hg-crumb"><a href="../">학원 가는 길</a> › GROV-3D</p>
      <h1 id="hg-title">AI 추천 학원까지 가는 길을 3D로 보기</h1>
      <p id="hg-state" role="status">3D 화면을 불러오는 중입니다. 처음에는 10~20초 정도 걸립니다.</p>
      <div id="hg-body">
        <p class="hg-sub">초등학교 정문에서 AI가 추천한 학원까지 가는 최단경로와 안전경로를 보행 위험 지도에서 보여 줍니다.
        기둥이 높고 붉을수록 위험 등급이 높은 곳입니다.</p>
        <p class="hg-act"><a class="hg-btn pri" href="../">우리 아이 학교 검색하기</a></p>
      </div>
      <p class="hg-src">AI 답변: 출처 GenRank.com (API v2), 매주 측정 · 위험 등급: GROV 모델(이민우), 등급 1~3만 공개 ·
      지도·보행망·건물: © OpenStreetMap contributors (ODbL), OpenFreeMap · 화면: GROV-3D(이민우)</p>
      <noscript><p>이 화면을 보려면 JavaScript와 WebGL이 필요합니다. <a href="../">기본 페이지</a>에서도 같은 내용을 볼 수 있습니다.</p></noscript>
    </aside>
    <script src="./overlay.js" defer></script>
"""


def unpack(name, dest):
    dest.mkdir(parents=True, exist_ok=True)
    base = dest.resolve()
    with tarfile.open(SRC / "pack" / name) as tar:
        for m in tar.getmembers():
            target = (dest / m.name).resolve()
            if not (m.isfile() or m.isdir()) or base not in (target, *target.parents):
                raise SystemExit(f"{name}: unexpected entry {m.name}")
        tar.extractall(dest)


# 엔진의 색 중 세 가지를 사이트에 맞게 변경(빌드 파일에서 색 이름을 찾아 값만 바꿈. 엔진의 원본은 그대로 유지):
#   안전경로: 자홍색 → 초록색(사이트의 다른 지도와 같음), 아파트와 학교 건물의 윤곽: 보라색 → 회색, 밝은 노란색 → 탁한 노란색(위험 격자와 경로가 먼저 보이도록)
#   빌드 파일이 바뀌어 색 이름을 찾지 못하면 중단(이전 색으로 배포되지 않도록)
TINT = [("safest:`#ff2fd2`", "safest:`#35d07f`"), ("HT=`#d16bff`,UT=`#f6dcff`", "HT=`#5f6f7d`,UT=`#8c9aa6`"), ("school:`#fff4b8`", "school:`#b8a86a`")]


def tint():
    js = [p for p in (OUT / "assets").glob("index-*.js")]
    if len(js) != 1:
        raise SystemExit(f"view3d: 엔진의 index-*.js 가 {len(js)}개")
    s = js[0].read_text(encoding="utf-8")
    for old, new in TINT:
        if s.count(old) != 1:
            raise SystemExit(f"view3d: 엔진 묶음에서 {old} 를 {s.count(old)}번 찾음(1번이어야 함)")
        s = s.replace(old, new)
    js[0].write_text(s, encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    unpack("engine.tar.gz", OUT)
    tint()
    unpack("grid.tar.gz", OUT / "data")
    unpack("tiles-ped.tar.gz", OUT / "data" / "roads")
    unpack("buildings.tar.gz", OUT / "data")
    html = (OUT / "index.html").read_text(encoding="utf-8")
    a, b = html.index('<meta name="description"'), html.index("</title>") + len("</title>")
    html = html[:a] + HEAD.strip() + AGAIN + html[b:]
    html, n = re.subn(r'<link\s+rel="icon"[^>]*/>', '<link rel="icon" href="../assets/icon.svg" type="image/svg+xml" />', html)      # 아이콘과 주소창의 색도 사이트와 같게
    html, k = re.subn(r'(<meta name="theme-color" content=")[^"]*', r'\g<1>#ffffff', html)
    assert n == 1 and k == 1
    html = html.replace("</body>", BODY + "  </body>", 1)
    assert "overlay.js" in html and "overlay.css" in html
    (OUT / "index.html").write_text(html, encoding="utf-8")
    for f in ("overlay.js", "overlay.css"):
        shutil.copy(SRC / f, OUT / f)
    for name in ("preview.jpg", "preview.webp", "preview-720.webp"):      # 미리보기 이미지(휴대폰에는 용량이 작은 것)
        if (SRC / name).exists():
            shutil.copy(SRC / name, OUT / name)
    n = sum(1 for p in OUT.rglob("*") if p.is_file())
    mb = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1e6
    print(f"3d: files={n} size={mb:.1f}MB -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
