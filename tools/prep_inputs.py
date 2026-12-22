"""One-off: turn the GROV-3D pack and the public store register into the compact inputs this repo uses.
Run on the machine that holds the source data; the outputs go to inputs/ (published as release assets)."""
import sys, json, sqlite3, glob, gzip, csv, unicodedata, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline"))
import g3d

SRC = sys.argv[1]            # .../grov-3d/app/public/data
STORES = sys.argv[2]         # folder with PedRisk_상가_*.db
OUT = sys.argv[3]
os.makedirs(OUT, exist_ok=True)
m = g3d.manifest(f"{SRC}/manifest.json")

# 1) risk cells: gx, gy, grade (1..3) of the 619,675 graded cells
b = g3d.read(f"{SRC}/core/base.bin", m["files"]["core/base.bin"]["columns"])
np.savez_compressed(f"{OUT}/cells.npz", gx=b["gx"].astype(np.int32), gy=b["gy"].astype(np.int32),
                    grade=b["grade"].astype(np.uint8), risk10=b["risk10"].astype(np.uint16))
print("cells", len(b["gx"]), np.bincount(b["grade"]))

# 2) elementary-school gates (grade A, present in the 2024 snapshot)
e = g3d.read(f"{SRC}/facilities/entrances.bin", m["files"]["facilities/entrances.bin"]["columns"])
fj = json.load(open(f"{SRC}/facilities/facilities.json", encoding="utf-8"))
print("facility columns", list(fj["columns"].keys()))
keep = (e["kind"] == 1) & (e["grade"] == 1) & ((e["yearMask"] & 32) > 0)
np.savez_compressed(f"{OUT}/school_gates.npz", x=e["x"][keep], y=e["y"][keep], facility=e["facility"][keep])
cols = fj["columns"]
fac = sorted(set(int(i) for i in e["facility"][keep]))
with gzip.open(f"{OUT}/schools.json.gz", "wt", encoding="utf-8") as f:
    json.dump({str(i): {k: cols[k][i] for k in cols} for i in fac}, f, ensure_ascii=False)
print("schools", len(fac), "gates", int(keep.sum()))
print("sample", {k: cols[k][fac[0]] for k in cols})

# 3) education stores of the public store register (name, branch, class, address, lon/lat)
rows = 0
with gzip.open(f"{OUT}/stores_edu.csv.gz", "wt", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name", "branch", "mid", "sub", "sido", "sigungu", "dong", "addr", "lat", "lon"])
    for p in sorted(glob.glob(f"{STORES}/*.db")):
        if "상가" not in unicodedata.normalize("NFC", p):
            continue
        con = sqlite3.connect(f"file:{p}?mode=ro&immutable=1", uri=True)
        for r in con.execute("select 상호명,지점명,상권업종중분류명,상권업종소분류명,시도명,시군구명,행정동명,도로명주소,위도,경도 "
                             "from store_상가 where 상권업종대분류명='교육'"):
            w.writerow(r); rows += 1
        con.close()
print("stores_edu", rows)
