#!/bin/bash
# 블렌더에서 내보낸 모델(.glb)을 gltfpack으로 줄여 사이트 폴더에 저장. 재질 이름(-km)과 부품 이름(-kn)은 street3d/street.js에서 찾아 쓰므로 그대로 둠
# 쓰기: blender/pack_models.sh [작업 폴더]   (먼저 street3d에서 npm install)
cd "$(dirname "$0")"; WEB="${1:-${BLENDER_WORK:-$PWD/work}}/web"; TO="${STREET_OUT:-$PWD/../site/assets/street/}"; P="$PWD/../street3d/node_modules/.bin/gltfpack"; K="-kn -km -kv -vtf -vn 8"
for n in sedan van; do "$P" -i "$WEB/$n.glb" -o "$TO/$n.glb" $K -vp 14; done
"$P" -i "$WEB/sedan.glb" -o "$TO/sedan_lo.glb" $K -vp 14 -si 0.16 -sa                     # 멀리 있는 차
for n in tree tree2 tree_lo hedge hedge_lo bush bush_lo pole signal kid; do "$P" -i "$WEB/$n.glb" -o "$TO/$n.glb" $K -vp 12; done
ls -l "$TO"/*.glb | awk '{print $9, int($5/1024) " KB"}' | sed 's#.*/##'
