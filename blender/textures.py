"""Poly Haven(https://polyhaven.com)의 사진 재질과 하늘을 내려받음. 모두 CC0이므로 출처를 적지 않고도 쓸 수 있지만, 쓴 것을 여기와 README에 밝힘"""
import os, urllib.request
from where import TEX
A = ['concrete_pavers_02', 'concrete_pavement', 'granite_tile', 'brick_wall_09', 'long_white_tiles', 'painted_plaster_wall']; B = ['asphalt_pit_lane']
def get(url, to):
    if os.path.exists(to): return
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'hakwon-gil (https://github.com/leeminwoo1102/hakwon-gil)'}), timeout=120) as r: open(to, 'wb').write(r.read())
    print(os.path.basename(to), os.path.getsize(to)//1024, 'KB')
for d, L in (('a', A), ('b', B)):
    for n in L:
        for k in ('diff', 'ao', 'nor_gl'): get(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{n}/{n}_{k}_1k.jpg', f'{TEX}{d}/{n}_{k}_1k.jpg')
SKY = 'kloofendal_48d_partly_cloudy_puresky'      # 하늘: 반사에 쓰는 HDR과 배경에 쓰는 그림
get(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/{SKY}_1k.hdr', TEX+'sky_1k.hdr'); get(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{SKY}.jpg', TEX+'sky_ldr.jpg')
