"""지역으로 찾기: 지역 하나를 보도블록 한 장으로, 우리나라 모양대로 깐다 (첫 화면 맨 아래와 404 화면의 .blocks).

왜: 지역 이름 56개를 가나다순으로 늘어놓으면 자기 동네를 찾으려고 목록을 다 읽어야 한다. 동네가 어디쯤인지는 누구나 아니까, 그 자리에서 찾게 한다.
수도권에 지역이 몰려 있어 실제 지도에 점을 찍으면 겹친다. 그래서 지역마다 같은 크기의 칸을 주고, 이웃한 곳끼리 이웃하게 손으로 놓았다.
칸이 일곱 줄인 까닭: 폭 358px(휴대폰 390)에서 한 칸이 50px 남짓이라 손가락으로 누를 수 있다.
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
    """rows: 지역 줄(label · slug · top3 · g). 돌려주는 것: 놓을 자리(col, row)를 붙인 블록들과 줄 수. 위 그림에 없는 지역(새로 측정한 곳)은 맨 아래 줄에 차례로 놓는다."""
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
