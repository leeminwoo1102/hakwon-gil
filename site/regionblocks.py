"""지역으로 찾기: 지역 56곳을 우리나라 지도처럼 배치합니다(첫 화면 맨 아래와 404 화면의 .blocks).

지역 이름을 가나다순으로 나열하면 우리 동네를 찾기 위해 목록을 모두 읽어야 합니다. 우리 동네가 지도에서 어디쯤인지는 누구나 알기 때문에 위치로 찾을 수 있게 했습니다.
실제 지도에 점을 찍으면 수도권에서는 지역이 겹칩니다. 그래서 모든 지역에 같은 크기의 칸을 주고, 이웃한 지역이 서로 붙어 있도록 직접 배치했습니다.
한 줄에 일곱 칸인 이유: 폭 350px(휴대폰 390)에서 한 칸이 46px 정도여서 손가락으로 누르기 좋습니다.
"""
LAYOUT = """
.      파주   .      의정부  .      춘천   .
김포   일산   .      노원    다산   .      강릉
부평   마포   신촌   종로    구리   하남   .
인천   부천   목동   서초    강남   송파   .
송도   광명   평촌   분당    .      .      원주
.      안산   산본   수원    용인   .      .
.      .      .      평택    동탄   .      .
.      아산   천안   청주    .      .      .
.      .      세종   대전    구미   .      포항
.      익산   전주   .       대구   수성구 울산
상무지구 광주 .      진주    창원   김해   양산
목포   .      순천   여수    서면   부산   해운대
.      제주   .      .       .      .      .
"""


def lay(rows):
    """rows: 지역 목록(label, slug, top3, g). 배치할 위치(col, row)를 붙인 목록과 줄 수를 돌려줍니다. 위 배치에 없는 지역(새로 측정한 곳)은 맨 아래 줄에 차례로 놓습니다."""
    where = {n: (c + 1, r + 1) for r, line in enumerate(LAYOUT.strip().splitlines()) for c, n in enumerate(line.split()) if n != "."}
    last, out, extra = max(r for _, r in where.values()), [], 0
    for x in rows:
        pre, _, short = x["label"].partition(" ")
        if not short:
            pre, short = "", x["label"]
        if short not in where or any(b["short"] == short for b in out):
            at = (extra % 7 + 1, last + 1 + extra // 7); extra += 1
        else:
            at = where[short]
        out.append(dict(slug=x["slug"], pre=pre, short=short, col=at[0], row=at[1], top3=x["top3"], base=x["baseTop3"], n=x["g"]["located"]))
    out.sort(key=lambda b: (b["row"], b["col"]))
    return out
