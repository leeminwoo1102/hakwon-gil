"""브라우저에서 쓰는 재질 그림을 만들어 site/assets/street/에 저장(WebP).
  노면 다섯 가지(아스팔트, 보도블록, 바닥, 경계석, 잔디)와 노멀, 나뭇잎, 닳은 페인트, 점자블록, 차 밑의 그늘, 차의 앞뒤 그림
사진 재질은 Poly Haven(CC0)이고 textures.py로 내려받음. 잔디와 나뭇잎은 green.py와 street.py가 블렌더로 구운 그림"""
from PIL import Image, ImageFilter
import glob, numpy as np, os
from where import TEX, OUT, ART, STREET
A, B = TEX+'a/', TEX+'b/'
def save(im, f, q=82): im.save(STREET+f, 'WEBP', quality=q, method=6)
def read(p, mode='RGB'): a = np.asarray(Image.open(p).convert(mode)).astype(float); return a[..., None]/255 if mode == 'L' else a
def grey(d, keep): m = d.mean(2, keepdims=True); return m+(d-m)*keep      # 색을 눌러 재질끼리 어울리게
def image(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def normal(p, f, size=512, q=82): save(Image.open(p).convert('RGB').resize((size, size), Image.LANCZOS), f, q)

# 보도블록, 바닥, 경계석: 틈의 그늘(AO)을 색에 곱해 둠
for name, src, gain, keep, size in (('paver', 'concrete_pavers_02', 1.25, .4, 1024), ('ground', 'concrete_pavement', 1.1, .15, 512), ('curb', 'granite_tile', 2.0, .25, 512)):
    d = np.clip(read(f'{A}{src}_diff_1k.jpg')*gain*(.35+.65*read(f'{A}{src}_ao_1k.jpg', 'L')), 0, 255); save(image(grey(d, keep)).resize((size, size), Image.LANCZOS), name+'.webp', 80); normal(f'{A}{src}_nor_gl_1k.jpg', name+'_n.webp')
# 아스팔트: 넓은 얼룩을 줄여 반복이 보이지 않게
d = read(B+'asphalt_pit_lane_diff_1k.jpg')*(.35+.65*read(B+'asphalt_pit_lane_ao_1k.jpg', 'L')); lo = np.asarray(image(np.tile(d, (3, 3, 1))).filter(ImageFilter.GaussianBlur(70)).crop((1024, 1024, 2048, 2048))).astype(float)
d = grey(d-lo*.75+lo.mean((0, 1))*.75, .22); d *= 74/d.mean(); save(image(74+(d-74)*1.15), 'asphalt.webp', 74); normal(B+'asphalt_pit_lane_nor_gl_1k.jpg', 'asphalt_n.webp', 512, 80)
# 잔디
im = Image.open(OUT+'grass.png').convert('RGB'); a = np.asarray(im.resize((768, 768), Image.LANCZOS)).astype(float); m = a.mean((0, 1)); save(image((a-m)*1.12+m*np.array([1.34, 1.26, 1.22])), 'lawn.webp', 74)
def bump(h, k):
    w = np.pad(h, 1, 'wrap'); gx, gy = (w[1:-1, 2:]-w[1:-1, :-2])*k, (w[2:, 1:-1]-w[:-2, 1:-1])*k; n = np.stack([-gx, gy, np.ones_like(gx)], 2); return image((n/np.linalg.norm(n, axis=2, keepdims=True)*.5+.5)*255)
save(bump(np.asarray(im.resize((512, 512), Image.LANCZOS).convert('L').filter(ImageFilter.GaussianBlur(1.2))).astype(float)/255, 3.2), 'lawn_n.webp', 78)
# 나뭇잎: 가장자리에 검은 테가 생기지 않도록 색을 바깥으로 번지게 함
a = np.asarray(Image.open(OUT+'leaf.png').convert('RGBA')).astype(float); rgb, al = a[..., :3], a[..., 3:]/255; b, w = image(rgb*al), Image.fromarray((al[..., 0]*255).astype(np.uint8)); acc, ww = rgb*al, al.copy()
for r in (2, 4, 8, 16, 32):
    bb = np.asarray(b.filter(ImageFilter.GaussianBlur(r))).astype(float); wb = np.asarray(w.filter(ImageFilter.GaussianBlur(r))).astype(float)[..., None]/255; fill = ww < .05; acc = np.where(fill, bb/np.maximum(wb, 1e-3)*.05, acc); ww = np.where(fill & (wb > .01), .05, ww)
Image.fromarray(np.concatenate([np.clip(acc/np.maximum(ww, 1e-3), 0, 255), al*255], 2).astype(np.uint8), 'RGBA').save(STREET+'leaf.webp', 'WEBP', quality=84, method=6, exact=True)
# 닳은 페인트: 밝기 0.8~1 사이의 얼룩(횡단보도와 차선)
r = np.random.default_rng(3); n = np.zeros((512, 512))
for s, k in ((4, .35), (16, .3), (64, .2), (256, .35)): g = np.asarray(Image.fromarray(np.tile((r.random((s, s))*255).astype(np.uint8), (3, 3))).resize((1536, 1536), Image.BICUBIC)).astype(float)[512:1024, 512:1024]/255; n += g*k
n = (n-n.min())/(n.max()-n.min()); al = np.clip((n-.20)/.16, 0, 1)*.9+.1; save(Image.fromarray(((.8+.2*al)*255).astype(np.uint8)).convert('RGB'), 'worn.webp', 80)
# 점자블록: 30cm 블록 네 장, 블록마다 점 36개
S = 512; y, x = np.mgrid[0:S, 0:S]/S*12; d = np.hypot((x % 1)-.5, (y % 1)-.5); dot = np.clip((.36-d)/.1, 0, 1); gap = np.minimum(np.minimum(x % 6, 6-x % 6), np.minimum(y % 6, 6-y % 6)); j = np.clip(gap/.12, 0, 1)
save(image(np.stack([214+dot*22, 158+dot*18, 22+dot*8], 2)*(.55+.45*j)[..., None]*(.93+.07*n[..., None])), 'tactile.webp', 84); h = dot*6+j*4; gx, gy = np.gradient(h, axis=1), np.gradient(h, axis=0); q = np.stack([-gx, gy, np.ones_like(h)], 2); save(image((q/np.linalg.norm(q, axis=2, keepdims=True)*.5+.5)*255), 'tactile_n.webp', 86)
# 차 밑의 그늘
y, x = np.mgrid[0:256, 0:256]/255; e = np.minimum(np.minimum(x, 1-x)*5.7, np.minimum(y, 1-y)*2.9); save(Image.fromarray((np.clip((e-.08)/.62, 0, 1)**1.1*255).astype(np.uint8)).convert('RGB').filter(ImageFilter.GaussianBlur(3)), 'under.webp', 88)
# 차의 앞뒤 그림(front_art.py)
for f in ('sedan_front', 'sedan_back', 'van_front'): im = Image.open(f'{ART}{f}.png').convert('RGBA'); im.resize((1280, round(im.height*1280/im.width)), Image.LANCZOS).save(f'{STREET}{f}.webp', 'WEBP', quality=84, method=6)
print('재질', sum(os.path.getsize(p) for p in glob.glob(STREET+'*.webp'))//1024, 'KB')
