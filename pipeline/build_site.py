#!/usr/bin/env python3
"""옮겼습니다 → site/build.py  (예전 경로로 불러도 그대로 돌도록 남긴 연결)"""
import pathlib, runpy, sys

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
sys.path.insert(0, str(SITE))
runpy.run_path(str(SITE / "build.py"), run_name="__main__")
