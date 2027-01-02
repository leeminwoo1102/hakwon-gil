/* 아이 눈높이로 걷는 3D 거리. 블렌더로 만든 부품(blender/)을 지도에 있는 실제 도로와 건물 자리에 놓고 three.js로 그립니다.
   좌표는 site/assets/app.js의 HG.town과 같습니다: 땅은 [x, y](x는 북쪽, y는 동쪽, m), 위는 z. three.js에서는 (y, z, -x).

     const W = await Street(canvas, '…/assets/street/')     재질과 부품을 한 번만 받음. 받지 못한 파일은 다시 받음
     W.build(T); await W.ready()                             HG.town의 결과로 거리를 세우고, 셰이더를 미리 준비하며 이 기기의 속도를 잼
     W.size(w, h, dpr); W.draw({ x, y, z, yaw, … })          HG.eye와 같은 투영으로 그리므로, 위에 겹치는 2D 글자와 윤곽선의 자리가 맞음. 느린 기기에서는 움직이는 동안의 화소만 줄임

   50m 격자의 보행 위험도: 사고 위험 구간(상위 3%)은 빨간 바닥과 반투명한 빨간 벽으로 둘러싸고, 주의 구간(상위 7%)은 주황 빗금으로 표시 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const V = (x, y, z) => new THREE.Vector3(y, z, -x), DEG = Math.PI / 180;
const WALLS = ['tile1', 'tile2', 'brick1', 'brick2', 'paint1', 'paint2', 'apt', 'stone', 'shop1', 'shop2', 'shop3', 'shop4', 'aptside', 'aptback', 'aptbase', 'aptdoor'];      /* 외벽 그림(facade.webp)에 놓인 순서: 가로 4칸, 세로 4칸 */
const HOT = 0xe5281c, WARM = 0xff9a1f, SAFE = 0x00a067, INK = 0x14202b, MARK = 0xffd23d;
/* 지도의 땅 종류(HG.town의 land) → 바닥의 재질 */
const LAND = { school: 'sand', grass: 'lawn', wood: 'lawn', pitch: 'turf', play: 'rubber', square: 'paver', water: 'pond' };
/* 자리에 따라 늘 같은 값이 나오는 난수: 다시 그려도 건물의 색과 나무의 모양이 바뀌지 않음 */
const random = s => { let a = s >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const span = (x, y) => Math.sqrt(x * x + y * y);      /* Math.hypot보다 열 배쯤 빠름 */
const toLine = (a, b, q) => { const u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * u + (q[1] - a[1]) * v) / (u * u + v * v || 1))); return span(a[0] + u * t - q[0], a[1] + v * t - q[1]); };
const local = (o, x, y) => [o[0] + x * o[2] - y * o[3], o[1] + x * o[3] + y * o[2]];      /* 횡단보도 기준의 자리 → 거리의 자리 */
const list = m => Array.isArray(m) ? m : [m];
const within = (P, q) => { let hit = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) hit = !hit; } return hit; };
const gapTo = (P, q) => { if (within(P, q)) return 0; let d = 1e9; for (let i = 0; i < P.length; i++) d = Math.min(d, toLine(P[i], P[(i + 1) % P.length], q)); return d; };

export async function Street(canvas, base, opt = {}) {
  /* alpha: false. 겹쳐 칠한 노면 표시의 투명도가 화면에 남아 뒤쪽 배경이 비치는 것을 막음 */
  const made = { alpha: false, antialias: opt.aa !== false, stencil: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !opt.any, preserveDrawingBuffer: !!opt.keep }, context = canvas.getContext('webgl2', made); if (!context) throw new Error('WebGL 2');
  const gl = new THREE.WebGLRenderer(Object.assign({ canvas, context }, made));
  gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.22; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.shadowMap.autoUpdate = false;
  const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(46, 1, .08, 700), pics = new THREE.TextureLoader(), parts = new GLTFLoader(), aniso = Math.min(8, gl.capabilities.getMaxAnisotropy());
  /* 파일 하나가 늦거나 끊겨도 3D가 통째로 빠지지 않도록, 받지 못한 파일은 잠시 뒤에 세 번까지 다시 받음 */
  let got = 0; const again = (get, n = 3) => get().then(v => { got++; if (opt.step) opt.step(got / 35); return v; }, e => n ? new Promise(r => setTimeout(r, 700 * (4 - n))).then(() => again(get, n - 1)) : Promise.reject(e));
  const tex = (f, srgb = true) => again(() => new Promise((ok, no) => pics.load(base + f + '.webp', t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; ok(t); }, undefined, no)));
  const part = f => again(() => new Promise((ok, no) => parts.load(base + f + '.glb', g => ok(g.scene), undefined, no)));
  const std = o => new THREE.MeshStandardMaterial(o);

  /* ---- 재질과 부품 받기 ---- */
  const GROUND = { ground: [4, 0xc6c9cc, .93, .25, 0], paver: [1.7, 0xffffff, .93, .2, 1], curb: [1.5, 0xffffff, .85, .1, 2], asphalt: [3.2, 0xb4b7bb, .93, .32, 3] };      /* [한 장의 크기(m), 색, 거칠기, 얼룩의 진하기, 그리는 순서] */
  GROUND.lawn = [1.9, 0xffffff, .96, .34, .4];
  const [glare, sky, face, faceR, worn, dot, dotN, leaf, under, sedan, van, kid, t1, t2, t0, pole, signal, hedge, bush, hedge0, bush0, sedan0, face1, face2, face3, ...flat] = await Promise.all([
    tex('env', false), tex('sky'), tex('facade'), tex('facade_r', false), tex('worn', false), tex('tactile'), tex('tactile_n', false), tex('leaf'), tex('under', false),
    ...['sedan', 'van', 'kid', 'tree', 'tree2', 'tree_lo', 'pole', 'signal', 'hedge', 'bush', 'hedge_lo', 'bush_lo', 'sedan_lo'].map(part), ...['sedan_front', 'sedan_back', 'van_front'].map(f => tex(f)), ...Object.keys(GROUND).flatMap(k => [tex(k), tex(k + '_n', false)])]);

  /* ---- 하늘과 햇빛: 학원 가는 오후 ---- */
  sky.mapping = THREE.EquirectangularReflectionMapping; sc.background = sky; sc.fog = new THREE.Fog(0xc9d5de, 90, 520);
  const mirror = new THREE.PMREMGenerator(gl);      /* 하늘과 거리가 비치는 정도를 거칠기에 따라 미리 계산. env.webp는 밝기 0~6을 담은 그림 */
  { const s = new THREE.Scene(), g = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { m: { value: glare } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform sampler2D m;varying vec2 u;void main(){gl_FragColor=vec4(pow(texture2D(m,vec2(1.-u.x,u.y)).rgb,vec3(2.2))*6.,1.);}' })); s.add(g); sc.environment = mirror.fromScene(s, 0, .1, 50).texture; sc.environmentIntensity = 1.62; g.geometry.dispose(); g.material.dispose(); glare.dispose(); }
  const sunAt = V(-.30, .62, .72).normalize(), sun = new THREE.DirectionalLight(0xffe6c4, 4.2), half = 36; sun.castShadow = true; sun.shadow.mapSize.setScalar(opt.shadow || 2048); Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 1, far: 190 }); sun.shadow.bias = -.0004; sun.shadow.normalBias = .03; sc.add(sun, sun.target);

  /* ---- 바닥의 재질. 바닥은 깊이를 쓰지 않고 정한 순서대로 겹쳐 그림: 먼 곳에서도 깜박이지 않음 ---- */
  const layer = (m, n) => { m.depthWrite = m.depthTest = false; if (m.transparent) { m.transparent = false; m.blending = THREE.CustomBlending; m.blendSrc = THREE.SrcAlphaFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.forceSinglePass = true; m.defines = Object.assign(m.defines || {}, { KEEP_ALPHA: 1 }); } else if (n < 5) { m.stencilWrite = true; m.stencilRef = 1; m.stencilFunc = THREE.NotEqualStencilFunc; m.stencilZPass = THREE.ReplaceStencilOp; } m.userData.n = n; return m; };      /* 투명한 층도 불투명한 물체보다 먼저 그려야 차와 건물을 덮지 않음 */
  const turn = (n, back) => n < 5 && !back ? -55 - n : n - 50;      /* 불투명한 바닥(0~4)은 맨 위층부터 그리고, 칠한 자리를 스텐실에 적어 아래층에서는 건너뜀: 겹친 네다섯 층을 모두 칠하지 않아 그리는 시간이 절반으로 줄어듦. 스텐실이 없는 그림(shine)에서는 아래층부터 */
  const blot = (m, tone) => {      /* 같은 그림이 반복되어 보이지 않도록 넓은 얼룩을 겹침 */
    m.onBeforeCompile = s => { s.uniforms.tone = { value: tone };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;uniform float tone;float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}')
        .replace('#include <map_fragment>', `#include <map_fragment>\nfloat bl=n2(vW.xz*.35)*.55+n2(vW.xz*1.3)*.3+n2(vW.xz*5.)*.15;diffuseColor.rgb*=mix(1.-tone,1.+tone*.7,bl);`);
    }; m.customProgramCacheKey = () => 'blot'; return m;
  };
  const M = {}; Object.keys(GROUND).forEach((k, i) => { const [, color, roughness, tone, n] = GROUND[k]; M[k] = layer(blot(std({ map: flat[i * 2], normalMap: flat[i * 2 + 1], color, roughness, normalScale: new THREE.Vector2(.8, .8) }), tone), n); });
  const same = (k, color, tone, n, more) => { const i = Object.keys(GROUND).indexOf(k); return layer(blot(std(Object.assign({ map: flat[i * 2], normalMap: flat[i * 2 + 1], color, roughness: .94, normalScale: new THREE.Vector2(.7, .7) }, more)), tone), n); };
  const glow = (color, opacity, n) => layer(new THREE.MeshBasicMaterial({ color, transparent: true, opacity, toneMapped: false, fog: true }), n), paint = (color, n, opacity = .97) => layer(std({ color, alphaMap: worn, transparent: true, opacity, roughness: .6 }), n);
  Object.assign(M, { pitC: layer(std({ color: 0xa7a8a8, roughness: .9 }), 4), pit: layer(std({ color: 0x4a3d31, roughness: 1 }), 4), sand: same('ground', 0xdcc39a, .3, .2), turf: same('lawn', 0xdfe9c9, .2, .5), rubber: same('asphalt', 0xc9745c, .15, .6), pond: layer(std({ color: 0x36505c, roughness: .07, metalness: .25 }), .7), line: glow(0xffffff, .62, 6),
    tac: layer(blot(std({ map: dot, normalMap: dotN, roughness: .7 }), 0), 7), white: paint(0xefeee8, 8), yellow: paint(0xe3a510, 8), room: glow(MARK, .92, 9),
    edge: layer(std({ color: 0xffffff, roughness: .6 }), 10), safe: layer(new THREE.MeshBasicMaterial({ color: SAFE, toneMapped: false }), 11), short: layer(new THREE.MeshBasicMaterial({ color: 0x46535f, toneMapped: false }), 11), mark: layer(new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), 12) });
  /* 위험도의 칸: 구역의 가장자리는 진하고 안쪽은 옅은 빗금이라, 어디부터 위험한지 보이면서 아래의 노면과 그림자도 비쳐 보임. 사고 위험 구간은 바닥 전체를 붉게, 주의 구간은 가는 주황 빗금으로.
     fill 바탕의 진하기, line 빗금의 진하기, duty 빗금의 굵기(한 줄 간격 1.5m에 대한 비율), rim 가장자리의 진하기. f는 이웃한 칸과 이어지지 않는 변 */
  const risk = (color, fill, line, duty, rim, n) => { const m = layer(new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(color).convertLinearToSRGB() }, a: { value: new THREE.Vector4(fill, line, duty, rim) } }, vertexShader: 'attribute vec4 f;varying vec2 u;varying vec4 e;void main(){u=uv;e=f;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform vec3 c;uniform vec4 a;varying vec2 u;varying vec4 e;void main(){vec4 d=mix(vec4(99.),vec4(u.x,50.-u.x,u.y,50.-u.y),step(.5,e));float m=min(min(d.x,d.y),min(d.z,d.w)),s=(u.x+u.y)/1.5,w=max(fwidth(s),1e-4),t=abs(fract(s)-.5),h=mix(1.-smoothstep(a.z*.5-w*.6,a.z*.5+w*.6,t),a.z,smoothstep(.3,.9,w)),l=1.-smoothstep(.16,.16+fwidth(m)*1.3,m),q=clamp(a.x+a.y*h+a.w*exp(-m*.7)+.5*l,0.,.94);gl_FragColor=vec4(c*q*1.12,q*.92);}' }), n); m.blendSrc = THREE.OneFactor; return m; };
  M.rim = layer(std({ color: 0xa9aaa8, roughness: .9 }), .3); M.hot = risk(HOT, .25, .12, .42, .34, 5); M.warm = risk(WARM, .07, .52, .1, .42, 5);
  /* 사고 위험 구간을 둘러싼 벽: 바닥 쪽이 진하고 위로 갈수록 투명해짐 */
  M.wall = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(HOT).convertLinearToSRGB() } }, vertexShader: 'varying vec2 vU;varying float vD;void main(){vU=uv;vec4 p=modelViewMatrix*vec4(position,1.);vD=-p.z;gl_Position=projectionMatrix*p;}',
    fragmentShader: 'uniform vec3 c;varying vec2 vU;varying float vD;void main(){float w=fwidth(vU.x)*1.2,l=1.-smoothstep(0.,w,abs(fract(vU.x/5.+.5)-.5)*5.-.03),t=1.-smoothstep(0.,fwidth(vU.y)*1.5,abs(vU.y-1.)-.012);float a=(.50*pow(1.-vU.y,1.25)+.07+.25*l*(1.-vU.y)+.45*t)*smoothstep(.5,3.,vD)*(1.-smoothstep(150.,260.,vD));gl_FragColor=vec4(mix(c,vec3(1.),.10+.12*t),a);}' });

  /* ---- 블렌더 부품 ----
     부품은 재질마다 나뉘어 있어 그대로 그리면 차 한 대에 열두 번, 전봇대 하나에 여섯 번을 그리고 셰이더도 그만큼 준비해야 함. 색, 거칠기, 금속성, 밝기를 꼭짓점에 옮겨 담아(bake) 재질 하나(solid)로 한 번에 그림 */
  const loose = g0 => { const g = new THREE.BufferGeometry(); Object.keys(g0.attributes).forEach(k => { const a = g0.attributes[k], n = a.itemSize, f = new Float32Array(a.count * n); for (let i = 0; i < a.count; i++) for (let j = 0; j < n; j++) f[i * n + j] = a.getComponent(i, j); g.setAttribute(k, new THREE.BufferAttribute(f, n)); }); if (g0.index) g.setIndex(g0.index); return g; };      /* 압축한 좌표를 풀어서 위치를 옮길 수 있게 함 */
  const pick = (root, want) => { const P = []; root.updateMatrixWorld(true); root.traverse(o => { if (o.isMesh && want(list(o.material)[0].name)) P.push([loose(o.geometry).applyMatrix4(o.matrixWorld), list(o.material)[0]]); }); return P; };
  const bake = (root, want = () => true) => {
    const G = pick(root, want).map(([g, m]) => {
      const n = g.attributes.position.count, v = g.attributes.color, c = new Float32Array(n * 3), q = new Float32Array(n * 3); let k = m.color.clone(), r = m.roughness, e = m.metalness, l = 0;
      if (/^glass/.test(m.name)) { k.set(0x59646c); r = .03; e = .55; } if (/^led/.test(m.name)) { k.set(0xffffff); l = .9; } if (m.name === 'siggreen') { k.set(0x19e072); l = 1.6; }
      for (let i = 0; i < n; i++) { c[i * 3] = k.r * (v && !l ? v.getX(i) : 1); c[i * 3 + 1] = k.g * (v && !l ? v.getY(i) : 1); c[i * 3 + 2] = k.b * (v && !l ? v.getZ(i) : 1); q.set([r, e, l], i * 3); }
      ['uv', 'uv1', 'tangent', 'color'].forEach(a => g.deleteAttribute(a)); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.setAttribute('pbr', new THREE.BufferAttribute(q, 3)); return g;
    }); return mergeGeometries(G);
  };
  const solid = () => { const m = std({ vertexColors: true, roughness: 1, metalness: 1, side: THREE.DoubleSide }); m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 pbr;varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=pbr;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <roughnessmap_fragment>', 'float roughnessFactor=vP.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=vP.y;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=vColor.rgb*vP.z;'); }; m.customProgramCacheKey = () => 'solid'; return m; };
  const solidM = solid(), bodyM = solid(), shiny = [bodyM], cast = (g, m, far) => { const o = new THREE.Mesh(g, m); o.castShadow = !far; o.receiveShadow = true; return o; };      /* bodyM: 차의 유리와 차체. 횡단보도마다 그 자리의 거리가 비침(shine) */
  const shade = new THREE.MeshBasicMaterial({ color: 0, alphaMap: under, transparent: true, opacity: .85, depthWrite: false });
  const art = {}; Object.entries({ front_sedan: face1, back_sedan: face2, front_van: face3 }).forEach(([k, t]) => { t.flipY = false; t.needsUpdate = true; art[k] = std({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, roughness: .24, metalness: .3, vertexColors: true, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: .16 }); shiny.push(art[k]); });      /* 전조등, 그릴, 번호판: front_art.py로 그린 투명한 그림 */
  const isArt = n => /^(front|back)_/.test(n), isPaint = n => /^paint/.test(n), car = (src, L, W) => {      /* 앞 범퍼가 원점. 색(col)만 바꾸어 여러 대를 만듦 */
    const body = bake(src, n => !isArt(n) && !isPaint(n)), skin = mergeGeometries(pick(src, isPaint).map(([g]) => { Object.keys(g.attributes).forEach(k => /^(position|normal|color)$/.test(k) || g.deleteAttribute(k)); return g; })), pics = pick(src, isArt), floor = new THREE.PlaneGeometry(L + 1, W + 1);
    return col => { const g = new THREE.Group(), o = new THREE.Group(), s = new THREE.Mesh(floor, shade), p = new THREE.MeshPhysicalMaterial({ color: col, metalness: .35, roughness: .42, clearcoat: 1, clearcoatRoughness: .03, vertexColors: !!skin.attributes.color }); shiny.push(p); o.add(cast(body, bodyM), cast(skin, p), ...pics.map(([q, m]) => cast(q, art[m.name], 1))); o.rotation.y = Math.PI / 2; s.rotation.x = -Math.PI / 2; s.position.set(-L / 2, .01, 0); s.renderOrder = -20; g.add(o, s); return g; };
  };
  const CAR = [0x39424c, 0xb9bdc1, 0x1c2026], far = CAR.map(car(sedan0, 4.7, 1.83)), row = [car(sedan, 4.7, 1.83)(CAR[0]), far[1], far[2]], bus = car(van, 5.25, 2)(0xf2f2ee), now = new THREE.Group(); now.add(...row, bus); sc.add(now);
  /* 오는 차의 노란 윤곽선: 면을 바깥으로 조금 부풀린 뒷면만 그림. 주차된 차에 가려진 부분은 보이지 않음 */
  const rim = new THREE.MeshBasicMaterial({ color: MARK, side: THREE.BackSide, transparent: true, toneMapped: false, fog: false }); rim.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed=position;').replace('#include <project_vertex>', 'vec4 mvPosition=modelViewMatrix*vec4(transformed,1.);vec3 en=normalize(normalMatrix*normal);mvPosition.xyz+=en*max(.045,-mvPosition.z*.0042);gl_Position=projectionMatrix*mvPosition;'); };
  { const G = pick(van, n => /^(paint|glass|trim)/.test(n)).map(([g]) => { Object.keys(g.attributes).forEach(k => k !== 'position' && g.deleteAttribute(k)); return g; }), g = mergeVertices(mergeGeometries(G), .012); g.computeVertexNormals(); const o = new THREE.Mesh(g, rim); o.rotation.y = Math.PI / 2; o.renderOrder = 5; bus.add(o); bus.userData.rim = o; }
  /* 횡단보도 앞에 선 아이. 주차된 차에 가려진 부분은 노란 그림자로 비침 */
  const child = new THREE.Group(), haze = new THREE.MeshBasicMaterial({ color: MARK, transparent: true, opacity: 0, depthFunc: THREE.GreaterDepth, depthWrite: false, toneMapped: false, fog: false }); { const g = bake(kid), h = new THREE.Mesh(g, haze); h.renderOrder = 30; child.add(cast(g, solidM), h); child.visible = false; sc.add(child); }
  const leafM = std({ map: leaf, alphaTest: .4, side: THREE.DoubleSide, roughness: .85, vertexColors: true }); leafM.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;'); };
  const plantOf = src => pick(src, n => n === 'leaf').map(([g]) => [g, leafM]).concat([[bake(src, n => n !== 'leaf'), solidM]]), LOW = opt.small ? 170 : 360, tree = [t1, t2, t0].map(plantOf), shrub = [hedge, bush, hedge0, bush0].map(plantOf), post = bake(pole), lamp = bake(signal);
  const wallM = std({ map: face, roughnessMap: faceR, metalnessMap: faceR, roughness: 1, metalness: 1, envMapIntensity: 1.1, vertexColors: true }), roofM = std({ color: 0x8b8d8c, roughness: .95, side: THREE.DoubleSide }), wireM = new THREE.LineBasicMaterial({ color: 0x3c4248 });
  /* 외벽은 면 하나에 창 한 칸의 그림을 셰이더에서 반복해 그림: 창마다 면을 나누면 건물만으로 삼각형이 수십만 개가 되어 휴대폰에서 느려짐. cell은 그림에서의 자리 둘(두 번째는 열에 셋꼴로 섞어 씀) */
  wallM.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 cell;attribute vec2 tile;varying vec4 vC;varying vec2 vT;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvC=cell;vT=tile;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vC;varying vec2 vT;').replace('#include <map_fragment>', 'vec2 tc=floor(vT),tx=dFdx(vT)*.233456,ty=dFdy(vT)*.233456,ta=(fract(sin(dot(tc+floor(vC.zw*64.),vec2(12.9898,78.233)))*43758.5453)<.3?vC.zw:vC.xy)+(18.+(vT-tc)*508.)/2176.;diffuseColor*=textureGrad(map,ta,tx,ty);')
      .replace('#include <roughnessmap_fragment>', 'vec4 tr=textureGrad(roughnessMap,ta,tx,ty);float roughnessFactor=roughness*tr.g;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=metalness*tr.b;');
  }; wallM.customProgramCacheKey = () => 'wall'; const goalM = wallM.clone(); goalM.onBeforeCompile = wallM.onBeforeCompile; goalM.customProgramCacheKey = wallM.customProgramCacheKey; goalM.emissive = new THREE.Color(0x6a4a00); goalM.emissiveIntensity = .4;

  let T = null, root = null, floor = [] /* 불투명한 바닥 */, ways = [], rows = [], room = [], pool = [], trees = [], low = [], lows = [], near = null, shadowAt = '', glass = {}, seen = null;
  const S = { x: 0, y: 0, z: 1.1, yaw: 0, fov: 72, zoom: 1, hx: .48, hy: .44, k: 0, at: null, kid: null };

  /* ---- 거리 세우기 ---- */
  function build(next) {
    if (root) { sc.remove(root); root.traverse(o => { if (o.userData.own) o.geometry.dispose(); if (o.isInstancedMesh) o.dispose(); }); }
    T = next; root = new THREE.Group(); sc.add(root); floor = []; ways = []; rows = []; room = []; near = null; shadowAt = ''; Object.values(glass).forEach(t => t.dispose()); glass = {}; seen = null; shiny.forEach(m => { m.envMap = null; });
    const own = o => { o.userData.own = 1; root.add(o); return o; }, pos = {};
    /* 바닥의 면을 재질별로 모았다가(put) 한 번에 올림(flush) */
    const put = (k, pts, size) => { const c = pos[k] = pos[k] || { p: [], u: [], t: [] }, i = c.p.length / 3, s = size || (GROUND[k] || [2.4])[0]; pts.forEach(q => { c.p.push(q[1], 0, -q[0]); c.u.push(q[1] / s, q[0] / s); }); const a = pts[1], b = pts[0], d = pts[2], up = (a[1] - b[1]) * (d[0] - b[0]) - (a[0] - b[0]) * (d[1] - b[1]) > 0; for (let j = 1; j < pts.length - 1; j++) up ? c.t.push(i, i + j, i + j + 1) : c.t.push(i, i + j + 1, i + j); };
    const strip = (k, a, b, r0, r1 = -r0) => { const l = span(b[0] - a[0], b[1] - a[1]) || 1, u = -(b[1] - a[1]) / l, v = (b[0] - a[0]) / l; put(k, [[a[0] + u * r1, a[1] + v * r1], [b[0] + u * r1, b[1] + v * r1], [b[0] + u * r0, b[1] + v * r0], [a[0] + u * r0, a[1] + v * r0]]); };
    const area = (k, ring, holes = []) => { const P = ring.concat(...holes), c = pos[k] = pos[k] || { p: [], u: [], t: [] }, i = c.p.length / 3, s = (GROUND[k] || [2.4])[0], v = q => new THREE.Vector2(q[1], q[0]); P.forEach(q => { c.p.push(q[1], 0, -q[0]); c.u.push(q[1] / s, q[0] / s); }); THREE.ShapeUtils.triangulateShape(ring.map(v), holes.map(h => h.map(v))).forEach(([a, b, d]) => { const A = P[a], B = P[b], D = P[d], up = (B[1] - A[1]) * (D[0] - A[0]) - (B[0] - A[0]) * (D[1] - A[1]) > 0; up ? c.t.push(i + a, i + b, i + d) : c.t.push(i + a, i + d, i + b); }); };
    const disc = (k, c, r, n = 20) => { const P = []; for (let i = 0; i < n; i++) { const t = i / n * 2 * Math.PI; P.push([c[0] + Math.cos(t) * r, c[1] + Math.sin(t) * r]); } put(k, P); }, rect = (k, o, x0, x1, y0, y1) => put(k, [local(o, x0, y0), local(o, x1, y0), local(o, x1, y1), local(o, x0, y1)]);
    const flush = (k, m = M[k]) => { const c = pos[k]; if (!c) return null; delete pos[k]; const g = new THREE.BufferGeometry(), n = new Float32Array(c.p.length); for (let i = 1; i < n.length; i += 3) n[i] = 1; g.setAttribute('position', new THREE.Float32BufferAttribute(c.p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(c.u, 2)); g.setIndex(c.t); const o = own(new THREE.Mesh(g, m)); o.receiveShadow = true; o.renderOrder = turn(m.userData.n); o.frustumCulled = false; if (m.userData.n < 5) floor.push(o); return o; };

    const walks = T.walk.map((w, k) => { const at = []; for (let s = 0; s < w.len + 1.5; s += 1.5) at.push(w.at(Math.min(s, w.len))); return { at, len: w.len, b: w.b || [], zeb: w.zeb || [], lit: w.lit || [], big: (w.big || []).filter(z => z.at[5]), key: (T.ks || [])[k] || 'short' }; });
    const zs = walks.flatMap(w => w.zeb.concat(w.lit, w.big)), road = T.road.filter(r => !(r.up && r.w > 19)), cars = road.filter(r => r.w > 4); road.forEach(r => { r.c = r.c || [(r.a[0] + r.b[0]) / 2, (r.a[1] + r.b[1]) / 2]; r.r = r.r || span(r.a[0] - r.b[0], r.a[1] - r.b[1]) / 2; });
    /* 도로와 보도 */
    put('ground', [[-900, -900], [-900, 900], [900, 900], [900, -900]].map(q => [q[0] + T.goal[0] / 2, q[1] + T.goal[1] / 2]));
    T.bld.forEach(b => { if (b.c) return; const n = b.p.length; b.c = b.p.reduce((c, q) => [c[0] + q[0] / n, c[1] + q[1] / n], [0, 0]); b.r = Math.max(...b.p.map(q => span(q[0] - b.c[0], q[1] - b.c[1]))); });
    const land = T.land || []; land.forEach(l => { if (LAND[l.k]) area(LAND[l.k], l.p, l.h); });
    /* 잔디와 울타리, 나무를 놓아도 되는 자리인지: 도로, 건물, 걷는 길, 횡단보도에서 떨어진 곳. 울타리는 아이 눈높이보다 낮고, 나무는 횡단보도 가까이에 놓지 않아 오는 차를 가리지 않음 */
    const bare = z => !cars.some(r => toLine(r.a, r.b, local(z.o, z.W / 2, 0)) < r.w / 2 + 1), lane = road.concat(zs.filter(bare).map(z => { const n = z.row === undefined ? 9 : 24; return { a: local(z.o, z.W / 2, -n), b: local(z.o, z.W / 2, n), c: local(z.o, z.W / 2, 0), r: n, w: Math.max(4.1, z.W) }; }));
    const clear = q => !zs.some(z => { const e = local(z.o, z.W, 0); return span(z.o[0] - q[0], z.o[1] - q[1]) < 15 || span(e[0] - q[0], e[1] - q[1]) < 10; });
    const steps = walks.flatMap(w => w.at.filter((q, i) => i % 2 === 0)), fill = infill(land, lane, steps, clear), busy = T.bld.concat(fill), free = (q, r, self) => clear(q) && !lane.some(e => span(q[0] - e.c[0], q[1] - e.c[1]) < e.r + e.w / 2 + r + 3 && toLine(e.a, e.b, q) < e.w / 2 + r + (e.w > 8 ? 4.5 : e.w > 4 ? 2.2 : 0)) && !steps.some(a => Math.abs(a[0] - q[0]) < r + 1.4 && Math.abs(a[1] - q[1]) < r + 1.4) && !busy.some(b => b !== self && span(q[0] - b.c[0], q[1] - b.c[1]) < b.r + r && gapTo(b.p, q) < r);
    const green = [], low1 = [], wide = { s: [] };
    T.bld.forEach(b => {
      if (b.goal || b.h < 24 || !b.c) return; const r = random(Math.round(b.c[0] * 7 + b.c[1] * 3)), P = b.p, n = P.length; let a = 0; for (let k = 0; k < n; k++) a += P[k][0] * P[(k + 1) % n][1] - P[(k + 1) % n][0] * P[k][1]; const Q = a < 0 ? P.slice().reverse() : P, E = [];
      for (let k = 0; k < n; k++) {
        const u = Q[k], v = Q[(k + 1) % n], l = span(v[0] - u[0], v[1] - u[1]), e = [(v[0] - u[0]) / (l || 1), (v[1] - u[1]) / (l || 1)], m = [e[1], -e[0]], at = (t, d) => [u[0] + e[0] * t + m[0] * d, u[1] + e[1] * t + m[1] * d]; let D = 0;
        if (l > 3.5) for (const d of [4.6, 3.2, 2]) if ([0, .25, .5, .75, 1].every(t => free(at(t * l, d), .2, b))) { D = d; break; }
        E.push({ u, v, l, m, D, at });
      }
      E.forEach((e, k) => {
        if (!e.D) return; const f = E[(k + 1) % n]; put('rim', [e.at(0, 0), e.at(e.l, 0), e.at(e.l, e.D + .16), e.at(0, e.D + .16)]); put('lawn', [e.at(0, 0), e.at(e.l, 0), e.at(e.l, e.D), e.at(0, e.D)]);
        if (f.D && e.m[0] * f.u[1] !== undefined && (e.v[0] - e.u[0]) * (f.v[1] - f.u[1]) - (e.v[1] - e.u[1]) * (f.v[0] - f.u[0]) > 0) { const c = e.v, g = [c[0] + (e.m[0] * e.D + f.m[0] * f.D), c[1] + (e.m[1] * e.D + f.m[1] * f.D)]; put('rim', [c, [c[0] + e.m[0] * (e.D + .16), c[1] + e.m[1] * (e.D + .16)], [g[0] + (e.m[0] + f.m[0]) * .16, g[1] + (e.m[1] + f.m[1]) * .16], [c[0] + f.m[0] * (f.D + .16), c[1] + f.m[1] * (f.D + .16)]]); put('lawn', [c, [c[0] + e.m[0] * e.D, c[1] + e.m[1] * e.D], g, [c[0] + f.m[0] * f.D, c[1] + f.m[1] * f.D]]); }
        const ang = Math.atan2(e.v[1] - e.u[1], e.v[0] - e.u[0]); for (let t = .9; t < e.l - .6; t += 1.18) if (r() > .05) low1.push([e.at(t, e.D - .42), 0, ang, .92 + r() * .16]);
        for (let t = 1.2 + r() * 2; t < e.l - 1; t += 1.9 + r() * 3.2) low1.push([e.at(t, .75 + r() * .35), 1, r() * 6.28, .8 + r() * .55]);
        if (e.D > 3) for (let t = 3 + r() * 5; t < e.l - 2.5; t += 7.5 + r() * 5) green.push([e.at(t, e.D * .56), .62 + r() * .3]);
      });
    });
    /* 큰길의 보도 뒤로 건물이 없이 비어 있는 곳에는 잔디와 낮은 울타리 */
    cars.filter(e => (e.w >= 10 || e.big) && !e.up).forEach(e => {
      const l = e.r * 2, u = [(e.b[0] - e.a[0]) / (l || 1), (e.b[1] - e.a[1]) / (l || 1)], r = random(Math.round(e.a[0] * 5 + e.a[1] * 11)), ang = Math.atan2(u[1], u[0]); if (l < 4) return;
      [1, -1].forEach(k => { const d0 = e.w / 2 + 4.6, at = (t, d) => [e.a[0] + u[0] * t - u[1] * k * d, e.a[1] + u[1] * t + u[0] * k * d]; for (let t = 0; t + 1.2 <= l; t += 1.2) { const q = at(t + .6, d0 + 1.5); if (!free(q, 1.25) || !free(at(t + .6, d0 + 2.6), .3) || land.some(g => g.k !== 'grass' && g.k !== 'wood' && within(g.p, q))) continue; put('rim', [at(t, d0 - .14), at(t + 1.2, d0 - .14), at(t + 1.2, d0 + 3.14), at(t, d0 + 3.14)]); put('lawn', [at(t, d0), at(t + 1.2, d0), at(t + 1.2, d0 + 3), at(t, d0 + 3)]); low1.push([at(t + .6, d0 + .46), 0, ang, .92 + r() * .16]); if (r() < .22) low1.push([at(t + .6, d0 + 1.5 + r() * .7), 1, r() * 6.28, .8 + r() * .6]); if (r() < .07) green.push([at(t + .6, d0 + 2), .6 + r() * .3]); } });
    });
    /* 공원과 숲: 면적에 맞춰 나무를 심고, 사이사이에 떨기나무를 놓음 */
    land.forEach((l, i) => { if (l.k !== 'grass' && l.k !== 'wood') return; const r = random(i * 97 + Math.round(l.p[0][0])), X = l.p.map(q => q[0]), Y = l.p.map(q => q[1]), x0 = Math.min(...X), x1 = Math.max(...X), y0 = Math.min(...Y), y1 = Math.max(...Y), N = Math.min(90, (x1 - x0) * (y1 - y0) / (l.k === 'wood' ? 42 : 95)); for (let k = 0; k < N; k++) { const q = [x0 + r() * (x1 - x0), y0 + r() * (y1 - y0)]; if (!within(l.p, q) || l.h.some(h => within(h, q))) continue; if (r() < .62) { if (free(q, 1.6) && !green.some(g => span(g[0][0] - q[0], g[0][1] - q[1]) < 3.6)) green.push([q, .7 + r() * .45]); } else if (free(q, .7)) low1.push([q, 1, r() * 6.28, .8 + r() * .7]); } });
    /* 좁은 길(7m 미만)은 보도가 있는지 지도에 나와 있지 않으므로 보도와 턱을 그리지 않고, 길가에 흰 선만 그음. 아이는 선 바깥쪽 길 가장자리로 걸음 */
    const thin = r => r.w < 7 && !r.big && !r.one;
    cars.forEach(r => { const p = r.w / 2 + (r.w > 8 ? 4.5 : 2.2), c = r.w / 2 + .2; (thin(r) ? [['asphalt', r.w / 2 + .35]] : [['paver', p], ['curb', c], ['asphalt', r.w / 2]]).forEach(([k, q]) => { strip(k, r.a, r.b, q); disc(k, r.a, q); disc(k, r.b, q); }); });
    road.filter(r => r.w <= 4).forEach(r => strip('paver', r.a, r.b, r.w / 2));
    zs.forEach(z => { const n = z.row === undefined ? 9 : 24; if (bare(z)) { rect('paver', z.o, -2.4, z.W + 2.4, -n, n); rect('curb', z.o, -.2, z.W + .2, -n, n); rect('asphalt', z.o, 0, z.W, -n, n); } });      /* 지도에 도로가 없는 횡단보도에는 짧은 차도를 깖 */
    T.prop.filter(q => q[2] === 'tree').forEach(q => { rect('pitC', [q[0], q[1], 1, 0], -.55, .55, -.55, .55); rect('pit', [q[0], q[1], 1, 0], -.44, .44, -.44, .44); });
    ['ground', 'sand', 'rim', 'lawn', 'turf', 'rubber', 'pond', 'paver', 'curb', 'asphalt', 'pitC', 'pit'].forEach(k => flush(k));

    /* 50m 격자의 보행 위험도: 바닥의 색, 격자선, 사고 위험 구간을 둘러싼 벽 */
    const cell = T.cell || [], id = c => Math.round(c[0] / 50) + ',' + Math.round(c[1] / 50), lv = {}; cell.forEach(c => { lv[id(c)] = c[2]; });
    if (cell.length) {
      const line = {}, wall = { p: [], u: [], t: [] }, zone = { hot: { p: [], u: [], f: [], t: [] }, warm: { p: [], u: [], f: [], t: [] } };
      cell.forEach(c => {
        const [x, y, v] = c, g = zone[v === 3 ? 'hot' : 'warm'], out = (a, b) => (lv[id([x + a * 50, y + b * 50])] || 1) >= v ? 0 : 1, F = [out(-1, 0), out(1, 0), out(0, -1), out(0, 1)], i0 = g.p.length / 3; [[0, 0], [50, 0], [50, 50], [0, 50]].forEach(q => { g.p.push(y + q[1], 0, -(x + q[0])); g.u.push(q[0], q[1]); g.f.push(...F); }); g.t.push(i0, i0 + 1, i0 + 2, i0, i0 + 2, i0 + 3);
        [[0, 0, 50, 0, 0, -1], [0, 50, 50, 50, 0, 1], [0, 0, 0, 50, -1, 0], [50, 0, 50, 50, 1, 0]].forEach(e => {
          const a = [x + e[0], y + e[1]], b = [x + e[2], y + e[3]], key = a.concat(b).map(Math.round).join(); if (!line[key]) { line[key] = 1; strip('line', a, b, .05); }
          if (v !== 3 || lv[id([x + e[4] * 50, y + e[5] * 50])] === 3) return; const i = wall.p.length / 3; [[a, 0, 0], [b, 50, 0], [b, 50, 1], [a, 0, 1]].forEach(([q, u, h]) => { const w = V(q[0], q[1], h * 3.2); wall.p.push(w.x, w.y, w.z); wall.u.push(u, h); }); wall.t.push(i, i + 1, i + 2, i, i + 2, i + 3);
        });
      });
      ['warm', 'hot'].forEach(k => { const c = zone[k]; if (!c.t.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(c.p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(c.u, 2)); g.setAttribute('f', new THREE.Float32BufferAttribute(c.f, 4)); g.setIndex(c.t); const o = own(new THREE.Mesh(g, M[k])); o.renderOrder = turn(M[k].userData.n); o.frustumCulled = false; }); flush('line');
      if (wall.t.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(wall.p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(wall.u, 2)); g.setIndex(wall.t); const o = own(new THREE.Mesh(g, M.wall)); o.renderOrder = 20; }
    }

    /* 노면 표시: 중앙선, 차선, 길가의 선, 횡단보도, 정지선, 점자블록 */
    const inside = (q, skip, m) => cars.some(r => r !== skip && span(q[0] - r.c[0], q[1] - r.c[1]) < r.r + r.w && toLine(r.a, r.b, q) < r.w / 2 + m && Math.abs((r.b[0] - r.a[0]) * (skip.b[1] - skip.a[1]) - (r.b[1] - r.a[1]) * (skip.b[0] - skip.a[0])) > .35 * 4 * r.r * skip.r);
    const onZebra = q => zs.some(z => { const a = q[0] - z.o[0], b = q[1] - z.o[1], x = a * z.o[2] + b * z.o[3], y = b * z.o[2] - a * z.o[3]; return x > -2 && x < z.W + 2 && Math.abs(y) < 5.2; });
    cars.filter(r => r.w >= 6).forEach(r => {
      const l = r.r * 2, n = Math.max(1, Math.round(l / 1.5)), at = t => [r.a[0] + (r.b[0] - r.a[0]) * t, r.a[1] + (r.b[1] - r.a[1]) * t], ok = []; for (let i = 0; i < n; i++) { const q = at((i + .5) / n); ok.push(!inside(q, r, 1.5) && !onZebra(q)); }
      for (let i = 0; i < n; i++) {
        if (!ok[i]) continue; let j = i; while (j + 1 < n && ok[j + 1]) j++; const a = at(i / n), b = at((j + 1) / n);
        if (!r.one) { if (r.w >= 13) { strip('yellow', a, b, .24, .12); strip('yellow', a, b, -.12, -.24); } else if (r.w >= 7) strip('yellow', a, b, .075); }
        if (r.w >= 7) [1, -1].forEach(s => strip(r.w > 12 ? 'white' : 'yellow', a, b, s * (r.w / 2 - .5), s * (r.w / 2 - .35)));
        if (thin(r)) [1, -1].forEach(s => strip('white', a, b, s * (r.w / 2 - 1.6), s * (r.w / 2 - 1.48)));
        if (r.w >= 13) (r.one ? [0] : [-1, 1]).forEach(s => { for (let m = 0; m * 8 < (j + 1 - i) * l / n - 3; m++) { const u = i / n + m * 8 / l, v = Math.min((j + 1) / n, u + 3 / l); strip('white', at(u), at(v), s * r.w / 4 + .06, s * r.w / 4 - .06); } });
        i = j;
      }
    });
    const done = {}; zs.forEach(z => {
      const key = z.o.slice(0, 2).map(v => Math.round(v / 3)).join(); if (done[key]) return; done[key] = 1; const o = z.o, W = z.W;
      for (let i = .35; i + .5 < W - .1; i += .95) rect('white', o, i, i + .5, -2.2, 2.2); rect('white', o, .6, W / 2 - .2, -5.1, -4.6); rect('white', o, W / 2 + .2, W - .6, 4.6, 5.1);
      [[-.95, -.35], [W + .35, W + .95]].forEach(([a, b]) => { const c = pos.tac = pos.tac || { p: [], u: [], t: [] }, i = c.p.length / 3; [[a, -2.4], [b, -2.4], [b, 2.4], [a, 2.4]].forEach(q => { const w = local(o, ...q); c.p.push(w[1], 0, -w[0]); c.u.push(q[1] / .6, q[0] / .6); }); c.t.push(i, i + 2, i + 1, i, i + 3, i + 2); });
    });
    ['white', 'yellow', 'tac'].forEach(k => flush(k));
    /* 횡단보도 앞 10m를 비웠을 때의 빗금: 처음 횡단보도에만 */
    if (zs[0]) for (let y = .4; y < 10; y += 1.1) { put('r', [[.16, y], [2.1, Math.min(10, y + 1.3)], [2.1, Math.min(10, y + 1.72)], [.16, Math.min(10, y + .42)]].map(q => local(zs[0].o, q[0], -2.2 - q[1]))); const o = flush('r', M.room); o.visible = false; room.push([y, o]); }

    /* 걷는 길: 안전경로는 초록, 최단경로는 먹색. 2m마다 가는 방향의 꺾쇠. 횡단보도를 확인해야 하는 큰길에서는 점선 */
    ways = walks.map(w => {
      const at = w.at, off = g => w.b.some(q => g > q[0] && g < q[0] + q[1]), G = [];
      for (let i = 1; i < at.length; i++) { const g = (i - .5) * 1.5; if (off(g) && i % 2) continue; [['edge', .235], [w.key, .165]].forEach(([n, r]) => { strip(n, at[i - 1], at[i], r); if (!off(g)) disc(n, at[i], r, 12); }); }
      for (let g = 1.5; g < w.len - 1; g += 2) { if (off(g)) continue; const i = Math.min(at.length - 2, Math.max(0, Math.round(g / 1.5) - 1)), p = at[Math.min(at.length - 1, Math.round(g / 1.5))], d = [at[i + 1][0] - at[i][0], at[i + 1][1] - at[i][1]], l = span(...d) || 1, o = [p[0], p[1], d[0] / l, d[1] / l]; [1, -1].forEach(s => put('mark', (s > 0 ? [[.16, 0], [.05, .11], [-.06, .11], [.05, 0]] : [[.05, 0], [-.06, -.11], [.05, -.11], [.16, 0]]).map(q => local(o, ...q)))); }
      ['edge', w.key, 'mark'].forEach(k => G.push(flush(k))); return G.filter(Boolean);
    });

    /* 건물: 지도에 있는 모양과 높이에 맞춰 외벽 그림을 한 칸(폭 3.4m, 높이 3.1m)씩 붙임. 실제 건물의 사진이 아님.
       아파트(30m 초과)는 남쪽을 보는 긴 면에 베란다, 반대쪽에 작은 창과 현관, 짧은 면은 창이 없는 벽. 지붕에는 난간벽과 옥탑을 세움 */
    const sets = [0, 1].map(() => ({ p: [], n: [], u: [], c: [], e: [], t: [] })), roof = [], C = 544 / 2176, spot = k => { const s = WALLS.indexOf(k); return [(s % 4) * C, 1 - Math.floor(s / 4) * C - C]; };
    /* 벽의 한 구역: 그림 k를 가로 nu칸, 세로 nv층 반복. k2를 주면 두 그림을 섞음 */
    const quad = (c, k, a, b, z0, z1, nx, ny, nu, nv, tone, k2 = k) => {
      const i = c.p.length / 3, n = V(nx, ny, 0), m = spot(k).concat(spot(k2)); nu *= .9999; nv *= .9999; [[a, z0, 0, 0], [b, z0, nu, 0], [b, z1, nu, nv], [a, z1, 0, nv]].forEach(([q, z, u, v]) => { const w = V(q[0], q[1], z); c.p.push(w.x, w.y, w.z); c.n.push(n.x, n.y, n.z); c.u.push(u, v); c.c.push(...tone); c.e.push(...m); }); c.t.push(i, i + 1, i + 2, i, i + 2, i + 3);
    };
    const lid = (Q, h) => { const s = new THREE.ShapeGeometry(new THREE.Shape(Q.map(p => new THREE.Vector2(p[1], p[0])))); s.rotateX(-Math.PI / 2); s.translate(0, h, 0); s.deleteAttribute('uv'); roof.push(s); };
    const box = (c, o, e, a, b, z0, z1, tone) => { const Q = [[-a, -b], [a, -b], [a, b], [-a, b]].map(q => [o[0] + e[0] * q[0] - e[1] * q[1], o[1] + e[1] * q[0] + e[0] * q[1]]); Q.forEach((u, k) => { const v = Q[(k + 1) % 4], l = span(v[0] - u[0], v[1] - u[1]); quad(c, 'aptside', v, u, z0, z1, (v[1] - u[1]) / l, (u[0] - v[0]) / l, 1, 1, tone); }); lid(Q, z1); };
    const PAINT = [[.58, .68, .70], [.82, .64, .50], [.56, .62, .76], [.74, .71, .58], [.66, .72, .60]];
    busy.forEach(b => {
      const P = b.p, n = P.length, h = b.h, r = random(b.k || Math.round(P[0][0] * 31 + P[0][1] * 17) + n * 7); let area = 0; for (let k = 0; k < n; k++) area += P[k][0] * P[(k + 1) % n][1] - P[(k + 1) % n][0] * P[k][1]; if (Math.abs(area) < 8) return;
      const Q = area < 0 ? P.slice().reverse() : P, floors = Math.max(1, Math.round(h / 3.1)), fh = h / floors, tall = !b.goal && h > 30, st = b.goal ? 'paint2' : tall ? 'apt' : ['tile', 'brick', 'paint1', 'paint2', 'stone', 'tile'][Math.floor(r() * 6)], side = st === 'tile' ? 'tile1' : st === 'brick' ? 'brick1' : st, mix = st === 'tile' ? 'tile2' : st === 'brick' ? 'brick2' : side;
      const lit = .9 + r() * .14, hue = (r() - .5) * .05, tone = b.goal ? [1.5, 1.02, .12] : [lit + hue, lit, lit - hue], c = sets[b.goal ? 1 : 0];      /* 건물마다 색을 조금씩 다르게. 추천 학원이 있는 건물은 노란색 */
      let E = [1, 0], best = 0; for (let k = 0; k < n; k++) { const u = Q[k], v = Q[(k + 1) % n], l = span(v[0] - u[0], v[1] - u[1]); if (l > best) { best = l; E = [(v[0] - u[0]) / l, (v[1] - u[1]) / l]; } }
      const block = b.c || P[0], dye = PAINT[Math.floor(random(Math.round(block[0] / 220) * 31 + Math.round(block[1] / 220) * 7 + 3)() * PAINT.length)];      /* 같은 단지의 아파트는 같은 색 띠 */
      for (let k = 0; k < n; k++) {
        const u = Q[k], v = Q[(k + 1) % n], l = span(v[0] - u[0], v[1] - u[1]); if (l < .25) continue;
        const nx = (v[1] - u[1]) / l, ny = (u[0] - v[0]) / l, bays = Math.max(1, Math.round(l / 3.4)), at = t => [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t], mid = at(.5), shop = l > 5 && h < 34 && cars.some(q => (!b.fill || q.w >= 9) && toLine(q.a, q.b, [mid[0] + nx * 4, mid[1] + ny * 4]) < q.w / 2 + 9);
        const along = Math.abs(((v[0] - u[0]) * E[0] + (v[1] - u[1]) * E[1]) / l) > .75, blank = tall && (!along && l < 17 || l < 3), south = nx < .12 || !along, stripe = blank && bays > 2 ? (nx * E[1] - ny * E[0] > 0 ? 0 : bays - 1) : -1;
        const run = (k, q0, q1, f0, f1, t, k2) => { if (q1 > q0 && f1 > f0) quad(c, k, at(q1 / bays), at(q0 / bays), f0 * fh, f1 * fh, nx, ny, q1 - q0, f1 - f0, t, k2); }, ink = tall ? dye.map((d, i) => d * tone[i] * 1.06) : tone;
        if (l < 1.9) { quad(c, side, v, u, 0, h, nx, ny, .1, floors, tone); }
        else if (!tall) { const f0 = shop ? 1 : 0; if (shop) for (let q = 0; q < bays; q++) run('shop' + (1 + Math.floor(r() * 4)), q, q + 1, 0, 1, tone); run(side, 0, bays, f0, floors, tone, mix); }
        else if (blank) { const e = stripe < 0 ? 0 : stripe === 0 ? 1 : 0, g = stripe > 0 ? bays - 1 : bays; if (stripe >= 0) run('aptside', stripe, stripe + 1, 0, floors, ink); run('aptside', e, g, 0, floors - 2, tone); run('aptside', e, g, floors - 2, floors, ink); }
        else { const k = south ? 'apt' : 'aptback'; let from = 0; for (let q = 0; q <= bays; q++) if (q === bays || !south && q % 7 === 3) { run(shop ? 'shop3' : 'aptbase', from, q, 0, 1, tone); if (q < bays) run('aptdoor', q, q + 1, 0, 1, tone); from = q + 1; } run(k, 0, bays, 1, floors - 2, tone); run(k, 0, bays, floors - 2, floors, ink); }
        quad(c, 'aptside', v, u, h, h + (tall ? 1.3 : .9), nx, ny, Math.min(1, l / 3.4), .4, tall ? dye.map((d, i) => d * tone[i]) : b.goal ? tone : tone.map(t => t * .9));      /* 옥상의 난간벽 */
      }
      lid(Q, h); const o = b.c; if (!o || Math.abs(area) < 120) return; const fit = (q, a, d) => [[-a, -d], [a, -d], [a, d], [-a, d]].every(m => within(Q, [q[0] + E[0] * m[0] - E[1] * m[1], q[1] + E[1] * m[0] + E[0] * m[1]]));
      if (tall) for (let t = -best / 2 + 12; t < best / 2 - 6; t += 26) { const q = [o[0] + E[0] * t, o[1] + E[1] * t]; if (fit(q, 3.4, 2.6)) box(c, q, E, 3.4, 2.6, h, h + 4.4, dye.map((d, i) => d * tone[i])); }
      else for (const t of [.5, .25, -.3]) { const q = [o[0] + E[0] * best * t * .6, o[1] + E[1] * best * t * .6]; if (fit(q, 2.1, 1.7)) { box(c, q, E, 2.1, 1.7, h, h + 2.7, b.goal ? tone : tone.map(t => t * .95)); break; } }
    });
    sets.forEach((c, i) => { if (!c.t.length) return; const g = new THREE.BufferGeometry(); [['position', c.p, 3], ['normal', c.n, 3], ['uv', c.u, 2], ['tile', c.u, 2], ['color', c.c, 3], ['cell', c.e, 4]].forEach(a => g.setAttribute(a[0], new THREE.Float32BufferAttribute(a[1], a[2]))); g.setIndex(c.t); const o = own(new THREE.Mesh(g, i ? goalM : wallM)); o.castShadow = o.receiveShadow = true; });
    if (roof.length) own(new THREE.Mesh(mergeGeometries(roof), roofM)).castShadow = true;

    /* 가로수: 가까운 것은 자세한 모양, 먼 것은 간단한 모양. 걷는 동안 34m를 기준으로 다시 나눔(plant) */
    trees = T.prop.filter(q => q[2] === 'tree').concat(green.map(g => [g[0][0], g[0][1], 'tree', g[1]])).map(q => { const r = random(Math.round(q[0] * 13 + q[1] * 7)), s = q[3] || .9 + r() * .28; return { q, m: new THREE.Matrix4().compose(V(q[0], q[1], 0), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), r() * 6.28), new THREE.Vector3(s, s, s)), k: r() < .5 ? 0 : 1 }; });
    low = low1.map(([q, k, a, m]) => ({ q, k, m: new THREE.Matrix4().compose(V(q[0], q[1], 0), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), k ? a : Math.PI / 2 - a), new THREE.Vector3(m, k ? m : .94 + (m - .92) * .6, m)) }));
    lows = shrub.map(P => P.map(([g, m]) => { const I = new THREE.InstancedMesh(g, m, LOW); I.castShadow = I.receiveShadow = true; I.frustumCulled = false; I.count = 0; root.add(I); return I; }));
    pool = tree.map((P, k) => P.map(([g, m]) => { const I = new THREE.InstancedMesh(g, m, k < 2 ? 70 : Math.max(1, trees.length)); I.castShadow = I.receiveShadow = true; I.frustumCulled = false; I.count = 0; root.add(I); return I; }));
    /* 전봇대와 전선: 같은 길의 이웃한 전봇대끼리 늘어진 전선으로 이음. 신호등은 횡단보도 양쪽에 */
    const spots = { post: [], lamp: [] }, stand = (k, x, y, a) => spots[k].push(new THREE.Matrix4().compose(V(x, y, 0), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), a), new THREE.Vector3(1, 1, 1)));
    const posts = T.prop.filter(q => q[2] === 'pole').map(q => { let b = 1e9, e = [1, 0]; cars.forEach(r => { const d = toLine(r.a, r.b, q); if (d < b) { b = d; const l = r.r * 2 || 1; e = [(r.b[0] - r.a[0]) / l, (r.b[1] - r.a[1]) / l]; } }); return { q, e }; }), wire = [];
    posts.forEach((p, i) => { stand('post', p.q[0], p.q[1], Math.atan2(-p.e[0], p.e[1]) + Math.PI / 2); posts.forEach((o, j) => { if (j <= i) return; const d = [o.q[0] - p.q[0], o.q[1] - p.q[1]], l = span(...d); if (l < 20 || l > 42 || Math.abs(d[0] * p.e[0] + d[1] * p.e[1]) < l * .93) return; [[-.8, 9.1], [.4, 9.1], [.8, 9.1], [-.6, 8.4], [0, 6.2]].forEach(([s, z]) => { const a = V(p.q[0] - p.e[1] * s, p.q[1] + p.e[0] * s, z), b = V(o.q[0] - p.e[1] * s, o.q[1] + p.e[0] * s, z); let w = a; for (let k = 1; k <= 12; k++) { const t = k / 12, q = a.clone().lerp(b, t); q.y -= Math.sin(Math.PI * t) * .5; wire.push(w, q); w = q; } }); }); });
    if (wire.length) own(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(wire), wireM));
    const lit = {}, foot = q => walks.some(w => w.at.some(p => span(p[0] - q[0], p[1] - q[1]) < 1.15));      /* 횡단보도를 건너 곧바로 꺾이는 경로에서는 신호등이 걷는 길 위에 서지 않게 옆으로 옮김 */
    walks.forEach(w => w.lit.forEach(z => { const key = z.o.slice(0, 2).map(v => Math.round(v / 3)).join(); if (lit[key]) return; lit[key] = 1; const a = Math.atan2(z.o[3], z.o[2]); [[z.W + .9, -2.9, 0], [z.W + .9, 2.9, 0], [-.9, -2.9, Math.PI], [-.9, 2.9, Math.PI]].forEach(([x, y, t]) => { const q = [1, 1.45, 1.9].map(k => local(z.o, x, y * k)).find(q => !foot(q)); if (q) stand('lamp', q[0], q[1], -a + t); }); }));
    [[post, spots.post], [lamp, spots.lamp]].forEach(([g, A]) => { if (!A.length) return; const I = new THREE.InstancedMesh(g, solidM, A.length); A.forEach((m, i) => I.setMatrixAt(i, m)); I.castShadow = I.receiveShadow = true; I.frustumCulled = false; root.add(I); });
    /* 길가에 주차된 차: row인 횡단보도마다 세 대. 지금 서 있는 횡단보도의 차는 now가 대신 그림 */
    walks.forEach((w, k) => w.zeb.forEach((z, i) => { if (!z.row) return; const g = new THREE.Group(); far.forEach((c, n) => { const o = c.clone(true); place(o, z.o, 1.12, -2.6 - n * 5.6); g.add(o); }); g.userData.at = [k, i, z.o]; root.add(g); rows.push(g); }));
    S.walks = walks; T.fill = fill.length;
  }
  /* 지도에 건물이 하나도 그려지지 않은 주택가가 있음. 좁은 길이 촘촘한데(반경 90m 안에 260m 넘게) 주변에 건물이 거의 없는 곳에는 길을 따라 3~5층 건물을 채움. 실제 건물이 아니므로 시작 화면에 밝힘 */
  function infill(land, lane, steps, clear) {
    const ends = T.walk.map(w => w.at(w.len)), out = [], lots = lane.filter(e => e.w >= 6 && e.w < 7.5 && !e.up), grid = (q, d) => lots.reduce((m, e) => m + (span(e.c[0] - q[0], e.c[1] - q[1]) < d ? e.r * 2 : 0), 0);
    lots.forEach(e => {
      const l = e.r * 2, u = [(e.b[0] - e.a[0]) / (l || 1), (e.b[1] - e.a[1]) / (l || 1)], r = random(Math.round(e.c[0] * 9 + e.c[1] * 5)); if (l < 8 || out.length > 260) return;
      [1, -1].forEach(k => {
        const d0 = e.w / 2 + 3.1, at = (t, d) => [e.a[0] + u[0] * t - u[1] * k * d, e.a[1] + u[1] * t + u[0] * k * d];
        for (let t = 1.5; t < l - 7;) {
          const W = Math.min(l - t - 1, 8.5 + r() * 5), D = 8.5 + r() * 3.5, c = at(t + W / 2, d0 + D / 2), P = [at(t, d0), at(t + W, d0), at(t + W, d0 + D), at(t, d0 + D)], t0 = t; t += W + 1.3 + r() * 1.4; if (W < 7) continue;
          if (ends.some(e => toLine(e, T.goal, c) < span(W, D) / 2 + 2)) continue;      /* 도착해서 학원을 바라보는 자리는 비움 */
          if (T.bld.reduce((n, b) => n + (span(b.c[0] - c[0], b.c[1] - c[1]) < 50 + b.r * .5 ? b.h > 30 ? 3 : 1 : 0), 0) > 2 || grid(c, 90) < 260) continue;
          const Q = P.concat([c, at(t0 + W / 2, d0), at(t0 + W / 2, d0 + D), at(t0, d0 + D / 2), at(t0 + W, d0 + D / 2)]);
          if (!clear(P[0]) || !clear(P[1]) || Q.some(q => lane.some(o => span(q[0] - o.c[0], q[1] - o.c[1]) < o.r + o.w / 2 + 4 && toLine(o.a, o.b, q) < o.w / 2 + (o.w > 4 ? 2.9 : .6)) || land.some(g => within(g.p, q)) || T.bld.some(b => span(q[0] - b.c[0], q[1] - b.c[1]) < b.r + 2 && gapTo(b.p, q) < 1.5) || out.some(b => span(q[0] - b.c[0], q[1] - b.c[1]) < b.r + 1 && gapTo(b.p, q) < 1)) || steps.some(a => span(a[0] - c[0], a[1] - c[1]) < 12 && gapTo(P, a) < 1.2)) continue;
          out.push({ p: P, h: 3.1 * (3 + Math.floor(r() * 2.6)), c, r: span(W, D) / 2, fill: true });
        }
      });
    });
    return out;
  }
  function place(g, o, x, y, flip) { const p = local(o, x, y); g.visible = true; g.position.copy(V(p[0], p[1], 0)); g.rotation.y = -Math.atan2(o[3], o[2]) + (flip ? Math.PI : 0); }
  function plant(x, y) { if (near && span(near[0] - x, near[1] - y) < 6) return; near = [x, y]; const n = [0, 0, 0]; trees.forEach(t => { const d = span(t.q[0] - x, t.q[1] - y); if (d > 230) return; const k = d < (opt.small ? 20 : 30) && n[t.k] < 70 ? t.k : 2; pool[k].forEach(I => I.setMatrixAt(n[k], t.m)); n[k]++; }); pool.forEach((P, k) => P.forEach(I => { I.count = n[k]; I.instanceMatrix.needsUpdate = true; }));
    const c = [0, 0, 0, 0], L = low.map(t => [span(t.q[0] - x, t.q[1] - y), t]).filter(t => t[0] < 85).sort((a, b) => a[0] - b[0]); L.forEach(([d, t]) => { const k = t.k + (d < 17 ? 0 : 2); if (c[k] < LOW) lows[k].forEach(I => I.setMatrixAt(c[k], t.m)), c[k]++; }); lows.forEach((P, k) => P.forEach(I => { I.count = c[k]; I.instanceMatrix.needsUpdate = true; })); }
  /* 횡단보도에 선 차에는 그 자리의 실제 건물과 하늘, 도로가 비침: 횡단보도마다 한 번만 주변을 여섯 방향으로 그려 계산 */
  const around = () => root.children.filter(o => !(o.userData.at || o.isLine || o.isGroup || o.material.userData.n >= 6)), mirrored = go => { const keep = new Set(around()), hide = root.children.concat(now, child).filter(o => o.visible && !keep.has(o)); hide.forEach(o => { o.visible = false; }); floor.forEach(o => { o.renderOrder = turn(o.material.userData.n, 1); }); const v = go(); hide.forEach(o => { o.visible = true; }); floor.forEach(o => { o.renderOrder = turn(o.material.userData.n); }); return v; };
  function shine(key, x, y) {
    if (seen === key) return; seen = key;
    if (!glass[key]) glass[key] = mirrored(() => mirror.fromScene(sc, 0, .3, 420, { size: 256, position: V(x, y, 1) }));
    shiny.forEach(m => { m.envMap = glass[key].texture; m.envMapIntensity = 1.15; });
  }

  /* ---- 기기에 맞추기 ----
     움직이는 동안에는 기기가 1초에 30장 넘게 그릴 수 있는 만큼만 화소를 쓰고(budget), 멈추면 곧바로 한 장을 선명하게 다시 그림. 느려지면 화소를 줄일 뿐 3D를 끄지는 않음 */
  let w = 1, h = 1, full = 1, budget = 4.6e6, top = 4.6e6, speed = 0 /* 백만 화소를 그리는 데 걸리는 시간(ms) */, slow = 0, good = 0, worst = 0, skip = 0, idle = 0, last = null;
  const LEAST = opt.least || 3.2e5, MOST = 4.6e6, ratio = px => Math.min(full, Math.sqrt(px / (w * h))), fit = r => { const c = gl.getSize(new THREE.Vector2()); if (c.x !== w || c.y !== h || Math.abs(gl.getPixelRatio() - r) > .02) gl.setDrawingBufferSize(w, h, r); };
  const clear = () => Math.min(5.2e6, speed ? Math.max(3.2e5, 400 / speed * 1e6) : 5.2e6);      /* 멈췄을 때 한 장에 쓸 화소: 0.4초 안에 그릴 수 있는 만큼. 그보다 느린 컴퓨터에서도 32만 화소는 씀 */
  function pace(dt) {
    if (opt.fix || skip-- > 0) return; worst = budget <= LEAST && dt > .3 ? worst + 1 : 0; if (worst > 12 && opt.tired) { worst = 0; return opt.tired(); } slow = Math.max(0, slow + (dt > .045 ? 1 : dt < .03 ? -.5 : 0)); good = dt < .022 ? good + 1 : 0;
    if (slow > 7 && budget > LEAST) { top = Math.min(budget, w * h * full * full) * .85; budget = Math.max(LEAST, top * .7); slow = 0; skip = 6; } else if (good > 300 && budget < top * .98) { budget = Math.min(top, budget * 1.5); good = 0; skip = 6; }
  }
  const wait = ms => new Promise(ok => setTimeout(ok, ms)), sync = () => { const c = gl.getContext(); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, new Uint8Array(4)); };
  const W = {
    gl, build, canvas, scene: sc,
    size(a, b, dpr) { w = Math.max(1, a); h = Math.max(1, b); full = dpr; skip = 6; fit(ratio(budget)); },
    /* 처음 보일 때 멈칫하지 않도록 셰이더를 한꺼번에 준비하고, 보이지 않는 곳에서 몇 장을 그려 이 기기의 속도를 잼. 첫 횡단보도의 차에 비칠 거리도 미리 계산 */
    async ready() {
      const compile = (what, to) => Promise.race([gl.compileAsync(what, cam, to), wait(15000)]), shot = async r => { gl.setDrawingBufferSize(w, h, r); gl.render(sc, cam); sync(); let t = 1e9; for (let i = 0; i < 3; i++) { await wait(0); const t0 = performance.now(); gl.render(sc, cam); sync(); t = Math.min(t, performance.now() - t0); } return [t, canvas.width * canvas.height / 1e6]; };
      await compile(sc);
      const k = S.walks.findIndex(q => q.zeb.length), t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }), m = gl.toneMapping, v = S.walks[0], a = v.at[0], b = v.at[Math.min(5, v.at.length - 1)];
      const S0 = { x: a[0], y: a[1], z: 1.1, yaw: v.at.length > 1 ? Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG : 0, fov: 72, hx: .48, hy: .44 }; gl.setDrawingBufferSize(w, h, .25); W.paint(S0); sync(); await wait(0);
      if (k >= 0) { gl.setRenderTarget(t); gl.toneMapping = THREE.NoToneMapping; const p = compile({ traverse: f => around().forEach(f), traverseVisible() {} }, sc); gl.setRenderTarget(null); gl.toneMapping = m; await p; t.dispose(); const z = S.walks[k].zeb[0], q = local(z.o, 3, -5), e = local(z.o, -.35, 0); plant(...q); shine(k + ':0', ...q); await wait(0);
        gl.setDrawingBufferSize(w, h, .25); W.paint({ x: e[0], y: e[1], z: 1.1, yaw: Math.atan2(z.o[3], z.o[2]) / DEG - 70, fov: 60, k, kid: [1.22, .5], at: [0, { W: z.W, gap: 2.6, van: 9, side: -1, mark: 1, room: 9 }] }); sync(); await wait(0); W.paint(S0); }
      if (opt.fix) { budget = top = 1e9; return Object.assign(W.state, { least: 0 }); }      /* 촬영할 때: 늘 가장 선명하게 */
      let A = await shot(.25), B = await shot(.5); if (B[0] < 90 && full > .9) { A = B; B = await shot(1); } const [t1, p1] = A, [t2, p2] = B; speed = Math.max(.5, (t2 - t1) / (p2 - p1)); budget = Math.max(LEAST, Math.min(MOST, Math.max(4, 24 - Math.max(0, t1 - speed * p1)) / speed * 1e6)); top = MOST; skip = 10; fit(ratio(budget)); return W.state;
    },
    /* HG.eye와 같은 투영: f 초점 거리(px), 지평선은 화면 높이의 hy, 정면은 폭의 hx.
       at [횡단보도의 순서, { W, gap 주차된 차의 앞 범퍼, van 오는 차에서 정지선까지, side, mark 윤곽선의 진하기, room 빗금의 길이 }] · kid [아이의 키, 가려졌을 때 비치는 진하기] · dt 앞 장을 그린 뒤로 지난 시간(초). 이어서 움직일 때만 적음 */
    draw(o) {
      if (o.dt) pace(o.dt); last = o; clearTimeout(idle); fit(ratio(budget)); W.paint(o);
      if (ratio(budget) < ratio(clear()) - .06) idle = setTimeout(() => { if (last !== o || !canvas.isConnected) return; fit(ratio(clear())); W.paint(o); }, 260);
    },
    paint(o) {
      Object.assign(S, { at: null, kid: null, k: 0, zoom: 1 }, o); const f = Math.min(w / (2 * Math.tan(S.fov * Math.PI / 360)), h * .95) * S.zoom, n = cam.near, a = S.yaw * DEG;
      cam.projectionMatrix.makePerspective(-S.hx * w / f * n, (1 - S.hx) * w / f * n, S.hy * h / f * n, -(1 - S.hy) * h / f * n, n, cam.far); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.position.copy(V(S.x, S.y, S.z)); cam.up.set(0, 1, 0); cam.lookAt(V(S.x + Math.cos(a), S.y + Math.sin(a), S.z)); cam.updateMatrixWorld();
      ways.forEach((g, k) => g.forEach(m => { m.visible = k === S.k; })); plant(S.x, S.y);
      const E = S.at, z = E && S.walks[S.k].zeb[E[0]], q = E && E[1]; rows.forEach(g => { const t = g.userData.at; g.visible = t[0] === S.k && !(E && t[1] === E[0]) && span(t[2][0] - S.x, t[2][1] - S.y) < 95; });
      row.forEach((g, i) => { g.visible = false; if (z && q.gap) place(g, z.o, 1.12, -q.gap - i * 5.6); }); bus.visible = false;
      if (z && q.van !== null && q.van !== undefined) { const right = q.side > 0; place(bus, z.o, right ? Math.max(q.W / 2 + 1.3, q.W * .75) : Math.min(q.W - 1.3, 3.5), right ? 4.9 + q.van : -4.9 - q.van, right); rim.opacity = q.mark || 0; bus.userData.rim.visible = q.mark > .02; }
      room.forEach(r => { r[1].visible = !!(q && q.room > r[0]); }); child.visible = !!S.kid; if (S.kid && z) { const p = local(z.o, -.35, 0), s = S.kid[0] / 1.22; child.position.copy(V(p[0], p[1], 0)); child.rotation.y = -Math.atan2(z.o[3], z.o[2]); child.scale.setScalar(s); haze.opacity = S.kid[1] * .9; }
      /* 그림자는 6m 넘게 움직이거나 차가 바뀔 때만 다시 계산: 휴대폰에서 그리는 양을 절반으로 줄임 */
      const near6 = v => Math.round(v / 6) * 6, ahead = S.zoom > 1.6 ? 10 : 15, gx = near6(S.x + Math.cos(a) * ahead), gy = near6(S.y + Math.sin(a) * ahead), id = [gx, gy, S.k, E ? [E[0], q.gap, q.van, q.side].join() : '', S.kid && S.kid[0]].join();
      if (id !== shadowAt) { shadowAt = id; const c = V(gx, gy, 0); sun.target.position.copy(c); sun.position.copy(c).addScaledVector(sunAt, 90); sun.target.updateMatrixWorld(); gl.shadowMap.needsUpdate = true; }
      if (z && (q.gap || bus.visible)) { const p = local(z.o, 3, -5); shine(S.k + ':' + E[0], p[0], p[1]); }
      gl.render(sc, cam);
    },
    /* 공유할 그림에 넣을 한 장 */
    shot(a, b, r, o) { clearTimeout(idle); last = null; const was = [w, h]; w = a; h = b; gl.setDrawingBufferSize(a, b, r); W.paint(o); [w, h] = was; return canvas; },
    get state() { return { speed, budget, ratio: gl.getPixelRatio(), least: speed * Math.min(LEAST, w * h) / 1e6 /* 화소를 가장 적게 쓸 때 한 장에 걸리는 시간(ms) */ }; },
    stop() { clearTimeout(idle); last = null; gl.dispose(); }
  };
  return W;
}
window.Street = Street;
