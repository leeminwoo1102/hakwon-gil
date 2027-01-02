"""하늘 그림(sky.webp)과 반사에 쓰는 환경(env.webp). 원본은 Poly Haven의 CC0 하늘(sky_ldr.jpg, sky_1k.hdr)
sky.webp: 파란색이 짙은 원본을 맑은 오후의 밝기로 고치고, 지평선 가까이는 옅은 안개 색으로. env.webp: 지평선에 건물과 나무의 윤곽, 아래쪽에 도로 색을 넣어 차와 유리에 거리가 비치게 함"""
from PIL import Image, ImageFilter
import numpy as np, os, sys
from where import TEX as T, STREET
OUT = sys.argv[1] if len(sys.argv) > 1 else STREET
Image.MAX_IMAGE_PIXELS = None
a = np.asarray(Image.open(T+'sky_ldr.jpg').convert('RGB').resize((2048, 1024), Image.LANCZOS)).astype(float)/255; lin = a**2.2; lum = lin.mean(2, keepdims=True)
lin = lum+(lin-lum)*.80; lin = lin*np.array([1.0, 1.14, 1.05])*1.42; lin = lin/(1+.16*lin)
y = (np.arange(1024)/1024)[:, None, None]; hz = np.exp(-((.5-y)/.052).clip(0)**1.15); haze = np.array([.60, .675, .745]); lin = lin*(1-.72*hz)+haze*.72*hz
lin = np.where(y > .5, haze*(1-.55*((y-.5)/.5)), lin); Image.fromarray((np.clip(lin, 0, 1)**(1/2.2)*255).astype(np.uint8)).save(OUT+'sky.webp', 'WEBP', quality=82, method=6)
def rgbe(p):
    d = open(p, 'rb').read(); i = d.index(b'\n\n')+2; j = d.index(b'\n', i); t = d[i:j].split(); H, W = int(t[1]), int(t[3]); b = np.frombuffer(d[j+1:], np.uint8); o = np.zeros((H, W, 4), np.uint8); k = 0
    for r in range(H):
        k += 4
        for c in range(4):
            x = 0
            while x < W:
                n = int(b[k]); k += 1
                if n > 128: n -= 128; o[r, x:x+n, c] = b[k]; k += 1
                else: o[r, x:x+n, c] = b[k:k+n]; k += n
                x += n
    return np.where(o[..., 3:] > 0, o[..., :3].astype(float)*2.**(o[..., 3:].astype(float)-136), 0)
E = rgbe(T+'sky_1k.hdr'); E = np.minimum(E, 6.); E = E.reshape(256, 2, 512, 2, 3).mean((1, 3)); E = E*.98*np.array([1.02, 1.05, .97]); m = E.mean(2, keepdims=True); E = m+(E-m)*.58
r = np.random.default_rng(7); H, W = 256, 512; x = 0
for row in range(128, 256): t = (row-128)/127; E[row] = np.array([.30, .30, .305])*(1-t)**.5+np.array([.145, .145, .15])*(1-(1-t)**.5)
while x < W:      # 지평선의 건물: 폭 10~40칸, 높이 4~20도
    w = int(r.integers(10, 40)); el = r.uniform(4, 9) if r.random() < .55 else r.uniform(10, 21); top = 128-int(el/180*256); c = np.array([.46, .455, .45])*r.uniform(.55, 1.25); E[top:128, x:x+w] = c; E[top+1:128:3, x+1:x+w:3] *= .5; E[top+1:128:3, x+2:x+w:3] *= .5
    if r.random() < .6: g = x+w; E[122:128, g:g+8] = np.array([.10, .16, .06])*r.uniform(.8, 1.4); x += 8
    x += w
Image.fromarray((np.clip(E/6, 0, 1)**(1/2.2)*255+.5).astype(np.uint8)).save(OUT+'env.webp', 'WEBP', quality=92, method=6)      # 밝기 0~6을 한 장의 그림에 담음. street3d/street.js에서 되돌림
print('하늘', os.path.getsize(OUT+'sky.webp')//1024, 'KB · 환경', os.path.getsize(OUT+'env.webp')//1024, 'KB', E.mean((0, 1)).round(3))
