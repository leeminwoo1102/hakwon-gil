"""차의 앞모습 그림(전조등, 그릴, 공기 흡입구, 번호판). 실제로 있는 차종이 아니라 이 서비스를 위해 그린 모양이고, 번호판은 쓰이지 않는 번호(00가 0000).
투명한 바탕의 그림으로 만들어 차체 앞면에 붙임(make_cars.py의 fascia). 단위 mm, 가운데가 x=0, 위가 z"""
import sys, os
from where import ART as OUT
from playwright.sync_api import sync_playwright
def both(s): return s+f'<g transform="scale(-1,1)">{s}</g>'
DEFS = '''<defs>
<linearGradient id="hs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b323a"/><stop offset=".45" stop-color="#11151a"/><stop offset="1" stop-color="#0a0d10"/></linearGradient>
<linearGradient id="chr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f7f9"/><stop offset=".5" stop-color="#8b949c"/><stop offset="1" stop-color="#3b4249"/></linearGradient>
<linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6d757d"/><stop offset=".35" stop-color="#2a2f35"/><stop offset="1" stop-color="#0b0d10"/></linearGradient>
<radialGradient id="eye" cx=".42" cy=".35" r=".75"><stop offset="0" stop-color="#eef6ff"/><stop offset=".25" stop-color="#9fb4c6"/><stop offset=".6" stop-color="#2d3a46"/><stop offset="1" stop-color="#0b0f13"/></radialGradient>
<pattern id="mesh" width="44" height="26" patternUnits="userSpaceOnUse"><rect width="44" height="26" fill="#07090b"/><path d="M0 13L22 0L44 13L22 26Z" fill="none" stroke="#3c444c" stroke-width="5"/><path d="M0 11L22 -2L44 11" fill="none" stroke="#77818a" stroke-width="1.6"/></pattern>
<pattern id="slat" width="40" height="34" patternUnits="userSpaceOnUse"><rect width="40" height="34" fill="#08090b"/><rect width="40" height="8" y="4" fill="#2b3036"/><rect width="40" height="2" y="4" fill="#565e66"/></pattern>
</defs>'''
def plate(x, y): return f'<g transform="translate({x},{y})"><rect x="-268" y="-62" width="536" height="124" rx="10" fill="#15181b"/><rect x="-260" y="-55" width="520" height="110" rx="8" fill="#f2f4f3" stroke="#1b2b4a" stroke-width="3"/><text x="0" y="31" font-family="Pretendard,Noto Sans CJK KR,Nanum Gothic,sans-serif" font-weight="700" font-size="88" text-anchor="middle" letter-spacing="3" fill="#18233c">00가 0000</text></g>'
def sedan():      # x -860~860, z 200~760 → y = 760-z
    lamp = '<path d="M418 168L640 142L846 92L858 118L842 186L640 222L452 214Z" fill="url(#hs)" stroke="#05070a" stroke-width="5"/><path d="M430 176L642 152L842 103" fill="none" stroke="#f7fbff" stroke-width="13" stroke-linecap="round"/><path d="M842 103L832 172" fill="none" stroke="#e8f2fb" stroke-width="10" stroke-linecap="round"/>'+''.join(f'<rect x="{x}" y="{y}" width="58" height="34" rx="6" transform="rotate(-6 {x} {y})" fill="url(#eye)" stroke="#56626d" stroke-width="2.5"/>' for x, y in ((520, 178), (606, 168), (692, 156)))
    side = '<path d="M668 336L806 300L820 420L700 462L662 440Z" fill="#090b0d" stroke="#1d2227" stroke-width="5"/><path d="M690 350L790 322" stroke="#dfe9f2" stroke-width="9" stroke-linecap="round"/>'
    seam = '<path d="M400 236C520 262 700 262 858 236" fill="none" stroke="#05070a" stroke-width="5" opacity=".75"/>'
    return (-860, 0, 1720, 560), both(seam+lamp+side)+'<path d="M-404 190L404 190L356 372L-356 372Z" fill="url(#mesh)"/><path d="M-404 190L404 190L356 372L-356 372Z" fill="none" stroke="url(#chr)" stroke-width="13" stroke-linejoin="round"/><path d="M-620 430L620 430L540 520L-540 520Z" fill="url(#slat)" stroke="#15191d" stroke-width="6"/><path d="M-560 528L560 528" stroke="#8b949c" stroke-width="9"/>'+plate(0, 372)
def van():      # x -1000~1000, z 240~1060 → y = 1060-z
    lamp = '<path d="M640 300L900 282L956 296L950 486L880 522L668 510Z" fill="url(#hs)" stroke="#05070a" stroke-width="5"/>'+''.join(f'<rect x="{x}" y="{y}" width="92" height="62" rx="10" fill="url(#eye)" stroke="#56626d" stroke-width="3"/>' for x, y in ((694, 326), (812, 322), (700, 424), (812, 420)))+'<path d="M560 186L770 182L962 150" fill="none" stroke="#f7fbff" stroke-width="15" stroke-linecap="round"/>'
    return (-1000, 0, 2000, 820), '<path d="M-566 186L566 186" stroke="#f7fbff" stroke-width="15"/>'+both(lamp+'<path d="M640 590L900 566L880 664L690 690Z" fill="#090b0d" stroke="#1d2227" stroke-width="5"/>')+'<path d="M-590 268L590 268L560 560L-560 560Z" fill="#07090b"/>'+''.join(f'<rect x="{-580+i*3}" y="{284+i*44}" width="{1160-i*6}" height="20" rx="6" fill="url(#chr)"/>' for i in range(6))+'<path d="M-590 268L590 268L560 560L-560 560Z" fill="none" stroke="#8b949c" stroke-width="8"/><path d="M-700 640L700 640L620 742L-620 742Z" fill="url(#slat)" stroke="#15191d" stroke-width="6"/>'+plate(0, 604)
def back():      # 승용차의 뒷모습. x -880~880, z 260~980 → y = 980-z
    red = '<path d="M600 96L846 84L872 120L858 232L640 226L560 176L300 172L300 118Z" fill="#2a0606" stroke="#0d0202" stroke-width="5"/><path d="M300 146L590 146L850 112" fill="none" stroke="#ff3524" stroke-width="17" stroke-linecap="round"/><path d="M660 196L846 196" stroke="#c81f14" stroke-width="20" stroke-linecap="round"/><path d="M700 162L846 148" stroke="#f0b27a" stroke-width="12" stroke-linecap="round" opacity=".8"/>'
    return (-880, 0, 1760, 720), '<path d="M-300 118L300 118L300 172L-300 172Z" fill="#2a0606" stroke="#0d0202" stroke-width="5"/><path d="M-300 146L300 146" stroke="#ff3524" stroke-width="17"/>'+both(red+'<path d="M618 232L596 420" stroke="#05070a" stroke-width="6" opacity=".8"/><path d="M0 424L596 420" stroke="#05070a" stroke-width="6" opacity=".8"/><path d="M640 520L800 500" stroke="#8d1610" stroke-width="20" stroke-linecap="round"/>')+'<path d="M-660 560L660 560L600 676L-600 676Z" fill="url(#slat)" stroke="#15191d" stroke-width="6"/>'+plate(0, 330)
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, f in (('sedan_front', sedan), ('van_front', van), ('sedan_back', back)):
        (x, y, w, h), body = f(); W = 1536; H = round(W*h/w); pg = b.new_page(viewport={'width': W, 'height': H}); pg.set_content(f'<body style="margin:0;background:transparent"><svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="{x} {y} {w} {h}">{DEFS}{body}</svg>'); pg.screenshot(path=OUT+n+'.png', omit_background=True); pg.close(); print(n, W, H)
    b.close()
