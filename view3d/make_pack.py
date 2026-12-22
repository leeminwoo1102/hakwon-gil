"""GROV-3D 공개용 데이터 묶음 만들기 (작성자 PC에서만 실행: 원본 묶음이 있어야 함).

원본 묶음(app/public/data)에서 공개해도 되는 것만 남긴다.
  남기는 것   격자 위치(gx, gy)와 위험 등급(1~3), 행정구역 이름·중심·범위,
              OpenStreetMap에서 만든 보행망 타일과 건물 타일(ODbL)
  빼는 것     격자별 원자료 열(인구·사업체·사고 수 등), 원점수(등급 대표값으로 바꿈),
              core/layers.bin, core/movement.bin, 차량 도로망·그래프, 출입구 자료,
              모델 계수, 시군구별 사고·인구·교통량 집계, 원자료 파일 이름
보행 그래프(graph/ped)는 저장소의 inputs/ped 를 그대로 쓰므로 여기서 복사하지 않는다.

사용: python make_pack.py <원본 data 폴더> <출력 폴더>
"""
import hashlib, json, os, shutil, struct, sys
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
BAND = {1: 985, 2: 950, 3: 865}          # 등급 대표값(등급 구간 970·930·800의 가운데)
KEEP_COLS = {"gx", "gy", "risk10", "grade"}
NP = {"u8": "<u1", "u16": "<u2", "u32": "<u4", "i16": "<i2", "i32": "<i4", "f32": "<f4", "f64": "<f8"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def slim_base(man):
    spec = man["files"]["core/base.bin"]
    buf = bytearray(open(os.path.join(SRC, "core/base.bin"), "rb").read())
    assert buf[:4] == b"G3DK"
    n = struct.unpack_from("<I", buf, 8)[0]
    cols = {}
    for i, c in enumerate(spec["columns"]):
        off, ln = struct.unpack_from("<II", buf, 16 + 8 * i)
        cols[c["key"]] = (off, ln, NP[c["dtype"]])
    off, ln, dt = cols["grade"]
    grade = np.frombuffer(bytes(buf[off:off + ln]), dt)
    assert len(grade) == n and set(np.unique(grade)) <= {1, 2, 3}
    risk = np.zeros(n, "<u2")
    for g, v in BAND.items():
        risk[grade == g] = v
    for key, (off, ln, dt) in cols.items():
        if key == "risk10":
            buf[off:off + ln] = risk.tobytes()
        elif key not in KEEP_COLS:
            buf[off:off + ln] = bytes(ln)
    os.makedirs(os.path.join(OUT, "core"), exist_ok=True)
    p = os.path.join(OUT, "core/base.bin")
    open(p, "wb").write(buf)
    spec["sha256"] = sha(p)
    off, ln, dt = cols["gx"]; gx = np.frombuffer(bytes(buf[off:off + ln]), dt)
    off, ln, dt = cols["gy"]; gy = np.frombuffer(bytes(buf[off:off + ln]), dt)
    return gx, gy, grade, risk


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    man = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
    gx, gy, grade, risk = slim_base(man)

    # 타일: 보행망과 건물만
    for kind in ("roads/ped", "buildings"):
        shutil.copytree(os.path.join(SRC, kind), os.path.join(OUT, kind))

    # manifest: 없는 파일의 항목과 원자료 이름을 지움
    for k in ("core/layers.bin", "core/movement.bin", "facilities/commute_2024.bin",
              "facilities/commute_load_2024.bin", "facilities/entrances.bin", "graph", "roads"):
        man["files"].pop(k, None)
    man["graph"] = []
    man["registry"] = []
    man["sources"] = []
    man["accidents"] = {"labelWindows": [], "sealedWindow": "", "years": []}
    man["population"] = {"years": []}
    man["traffic"] = {"years": []}
    order = np.arange(len(grade))
    for ch in man["chunks"]:
        s, c = ch["cellStart"], ch["cellCount"]
        ch["meanRisk10"] = round(float(risk[s:s + c].mean()), 4) if c else 0
    for t in man["tiles"]:
        t["accCells"] = 0
        t["hotspots"] = 0
        t["links"] = 0
        t["points"] = {}
        t["bytes"] = {k: v for k, v in t.get("bytes", {}).items() if k in ("roads/ped", "buildings")}
    man["edition"] = {"name": "hakwon-gil", "note": "public pack: grid position and grade only; OSM-derived pedestrian network and buildings (ODbL)"}

    # regions: 이름·위치·등급 수만
    reg = json.load(open(os.path.join(SRC, "regions.json"), encoding="utf-8"))
    keep_common = {"bins", "cells", "center", "centerXY", "code", "extentXY", "g1", "g2", "g3", "idx", "nameKo", "nameEn", "sidoIdx", "sgg", "binsNearestCentre", "binsStoreMajority"}
    for lvl in ("sgg", "sido"):
        for r in reg[lvl]:
            for k in list(r.keys()):
                if k not in keep_common:
                    del r[k]
            tot = r["g1"] + r["g2"] + r["g3"]
            r["sumRisk10"] = r["g1"] * BAND[1] + r["g2"] * BAND[2] + r["g3"] * BAND[3]
            r["meanRisk10"] = round(r["sumRisk10"] / tot, 4) if tot else 0
            r["pedacc"] = 0
            r["pedhot"] = 0
            r["population"] = {}
            if lvl == "sgg":
                r["accidentLabels"] = {}
                r["households"] = {}
                r["aadtCellsByYear"] = {}
                r["aadtMeanByYear"] = {}
    nat = reg["national"]
    nat["sumRisk10"] = int(risk.sum()); nat["meanRisk10"] = round(float(risk.mean()), 4)
    nat["pedacc"] = 0; nat["pedhot"] = 0; nat["population"] = {}
    reg["infra"] = {"features": [], "note": "", "populationYear": 0, "stats": []}
    reg["unmatched"] = {"populationSgg": [], "storeSgg": []}
    reg["phaseB"] = {"labelWindows": [], "note": "", "provenance": "derived", "stages": [], "trafficYears": [], "version": reg.get("phaseB", {}).get("version", "")}
    json.dump(reg, open(os.path.join(OUT, "regions.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tot = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
    print("pack", OUT, round(tot / 1e6, 1), "MB", "cells", len(grade), "grades", [int((grade == g).sum()) for g in (1, 2, 3)])


main()
