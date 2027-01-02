"""렌더 그림 다듬기: 모형 밖의 그림자를 옅게 하고, 그림 가장자리에서 그림자가 잘려 보이지 않게 사라지게 함. 쓰기: post.py 원본.png 결과이름 폭 [폭 …]"""
import sys, numpy as np, os
from PIL import Image, ImageFilter
src, name, *px = sys.argv[1:]; im = Image.open(src).convert('RGBA'); a = np.asarray(im).astype(np.float32) / 255; rgb, al = a[..., :3], a[..., 3]; h, w = al.shape
solid = np.asarray(Image.fromarray((al > .985).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))).astype(np.float32) / 255
y, x = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(x, w - 1 - x) / (w * .05), np.minimum(y, h - 1 - y) / (h * .05)).clip(0, 1); edge = edge * edge * (3 - 2 * edge)
sh = (al - .03).clip(0, 1) * .52 * edge; out = np.where(solid > .5, al, sh); col = np.where((solid > .5)[..., None], rgb, np.array([.10, .16, .22])[None, None]); R = Image.fromarray((np.dstack([col, out]) * 255 + .5).astype(np.uint8), 'RGBA')
for p in px:
    p = int(p); f = f'{os.path.dirname(os.path.abspath(__file__))}/../../site/assets/{name}-{p}.webp'; R.resize((p, round(h * p / w)), Image.LANCZOS).save(f, 'WEBP', quality=74 if p < 900 else 80, alpha_quality=80 if p < 900 else 86, method=6); print(f.split('/')[-1], os.path.getsize(f) // 1024, 'KB')
