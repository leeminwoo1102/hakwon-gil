"""GROV-3D 바이너리 파일을 읽습니다(헤더 16바이트, 목차 8바이트 × k, 열 단위 데이터)."""
import json, struct
import numpy as np

DT = {"u8": "<u1", "u16": "<u2", "u32": "<u4", "i16": "<i2", "i32": "<i4", "f32": "<f4", "f64": "<f8"}


def read(path, columns):
    buf = open(path, "rb").read()
    magic, ver, flags, c0, c1 = struct.unpack_from("<4sHHII", buf, 0)
    out = {"_magic": magic.decode(), "_count0": c0, "_count1": c1}
    for i, col in enumerate(columns):
        off, ln = struct.unpack_from("<II", buf, 16 + 8 * i)
        a = np.frombuffer(buf, dtype=DT[col["dtype"]], count=ln // np.dtype(DT[col["dtype"]]).itemsize, offset=off)
        comp = col.get("components", 1)
        if comp > 1:
            a = a.reshape(-1, comp)
        out[col["key"]] = a
    return out


def manifest(path):
    return json.load(open(path, encoding="utf-8"))
