"""외벽 그림 한 장(facade.webp)으로 묶기: 한 칸 544px(512px + 둘레 16px), 가로 4칸 세로 4칸. 순서는 street3d/street.js의 WALLS와 같아야 함.
유리는 블렌더에서 어두운 면으로 구워지므로, 여기에서 하늘이 비치는 밝기와 금속성을 넣어 three.js의 환경 반사가 보이게 한다"""
from PIL import Image, ImageFilter
import numpy as np, sys
from where import OUT as O, STREET
F = O+'facade/'; OUT = sys.argv[1] if len(sys.argv) > 1 else STREET
WALLS = ['tile1', 'tile2', 'brick1', 'brick2', 'paint1', 'paint2', 'apt', 'stone', 'shop1', 'shop2', 'shop3', 'shop4', 'aptside', 'aptback', 'aptbase', 'aptdoor']
N, P = 512, 16; C = N + 2*P; A = np.zeros((C*4, C*4, 3)); R = np.zeros((C*4, C*4, 3))
for k, n in enumerate(WALLS):
    c = np.asarray(Image.open(F+n+'_c.png').convert('RGB').resize((N, N), Image.LANCZOS)).astype(float)
    r = np.asarray(Image.open(F+n+'_r.png').convert('RGB').filter(ImageFilter.MedianFilter(3)).resize((N, N), Image.BILINEAR)).astype(float)
    flat = {'aptside': .42, 'aptback': .5, 'apt': .55, 'paint1': .7, 'paint2': .55}.get(n)      # 얼룩이 층마다 반복되어 보이지 않도록 벽의 얼룩을 옅게
    g = 1-np.clip((r[..., 1]-20)/46, 0, 1); glass = np.asarray(Image.fromarray((g*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))).astype(float)[..., None]/255; wall = r[..., 1] > 200
    if flat:
        m = np.median(c[wall], axis=0); d = np.abs(c-m).max(2); w = (wall & (d < 46))[..., None]; c = np.where(w, m+(c-m)*flat, c)
    y = np.linspace(1, 0, N)[:, None, None]; x = np.linspace(0, 1, N)[None, :, None]; lum = c.mean(2, keepdims=True)
    sky = np.array([54., 64., 74.])*(1-y)+np.array([138., 155., 170.])*y; sky = sky*(1+.10*np.sin(x*5.1+k))
    c = c*(1-glass)+sky*(.55+.45*np.clip(lum/52, .6, 1.5))*glass; r = r*(1-glass)+np.array([255., 46., 120.])*glass
    i, j = divmod(k, 4); y0, x0 = i*C, j*C
    for dst, src in ((A, c), (R, r)): dst[y0:y0+C, x0:x0+C] = np.pad(src, ((P, P), (P, P), (0, 0)), 'edge')
Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).save(OUT+'facade.webp', 'WEBP', quality=84, method=6)
Image.fromarray(np.clip(R, 0, 255).astype(np.uint8)).resize((C*2, C*2), Image.BOX).save(OUT+'facade_r.webp', 'WEBP', quality=80, method=6)
import os; print('외벽 그림', A.shape, os.path.getsize(OUT+'facade.webp')//1024, 'KB', os.path.getsize(OUT+'facade_r.webp')//1024, 'KB')
