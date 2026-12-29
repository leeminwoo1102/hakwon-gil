#!/usr/bin/env python3
"""genrank_weekly.py 를 이 컴퓨터 안의 가짜 GenRank.com API에 붙여 실제로 돌려 본다. 진짜 API는 부르지 않고 진짜 키도 쓰지 않는다.

  python test_weekly.py        (10초쯤. 하나라도 어기면 종료 코드 1)

가짜 API는 진짜와 같은 두 경로만 받는다:  /regions  ·  /questions/{leaf}--{region}/results
측정 주, 요일, 응답 코드, 하루 한도를 바꿔 가며 genrank_weekly.py 를 임시 폴더에서 실행하고, 종료 코드·호출 수·남은 파일을 본다.
내 질문 고르기(questions)와 계산(build)을 바꾼 뒤에도 1~11번이 통과하는지 먼저 본다. 12~15번은 화면 만들기 본보기(build_site.py)와 배포 뒤 기다림(wait_live.py)의 점검이다.
"""
import http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading

HERE = pathlib.Path(__file__).resolve().parent
KEY = "starter-test-not-a-real-key"
LEAF = "services-education-english"
OLD, NEW, NEWER, NEWEST = "2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"
MON, SUN = "2026-12-28T01:10:00+00:00", "2026-12-27T01:10:00+00:00"


class Api:
    """week = 지금 알려 줄 측정 주 · n = 지역 수(= 질문 수) · fail = 모든 응답을 이 코드로 · quota = 질문을 이만큼 준 뒤 하루 한도 초과 · busy = 다음 질문 한 번은 429(Retry-After)"""
    def __init__(self):
        self.week, self.n, self.fail, self.quota, self.busy = OLD, 12, 0, None, 0
        self.calls, self.bad_auth, self.key_in_url, self.served = [], 0, 0, 0

    def serve(api):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def send(self, code, obj, headers=()):
                body = json.dumps(obj).encode()
                self.send_response(code); self.send_header("Content-Type", "application/json")
                for k, v in headers: self.send_header(k, v)
                self.end_headers(); self.wfile.write(body)
            def do_GET(self):
                path = self.path.split("?")[0]
                api.calls.append(path)
                if self.headers.get("Authorization") != "Bearer " + KEY: api.bad_auth += 1
                if KEY in self.path: api.key_in_url += 1
                if api.fail: return self.send(api.fail, {"code": "SERVER_ERROR"})
                if path == "/regions":
                    return self.send(200, {"regions": [{"slug": f"r{i:03d}", "leaves": [{"key": LEAF, "published": True}, {"key": "other-leaf", "published": True}]} for i in range(api.n)]})
                if path.startswith("/questions/") and path.endswith("/results"):
                    if api.busy:
                        api.busy -= 1
                        return self.send(429, {"code": "RATE_LIMITED"}, [("Retry-After", "0")])
                    if api.quota is not None and api.served >= api.quota:
                        return self.send(429, {"code": "QUOTA_EXCEEDED"}, [("Retry-After", "3600"), ("X-Quota-Remaining", "0")])
                    api.served += 1
                    return self.send(200, {"week_start": api.week, "entities": [{"name": "가"}, {"name": "나"}], "question": path.split("/")[2]})
                self.send(404, {"code": "NOT_FOUND"})
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv


def main():
    api = Api(); srv = api.serve()
    box = pathlib.Path(tempfile.mkdtemp(prefix="genrank-starter-"))
    shutil.copy(HERE / "genrank_weekly.py", box / "genrank_weekly.py")
    env = dict(os.environ, GENRANK_API_KEY=KEY, GENRANK_API_BASE=f"http://127.0.0.1:{srv.server_address[1]}", GENRANK_MIN_GAP="0", GENRANK_SUNDAY_GAP="0")
    rows = []

    def run(now=MON, *args):
        api.calls.clear(); api.served = 0
        r = subprocess.run([sys.executable, str(box / "genrank_weekly.py"), *args], capture_output=True, text=True, env=dict(env, GENRANK_NOW=now))
        return r.returncode, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]

    def week(): return json.loads((box / "data/week.json").read_text())["week"] if (box / "data/week.json").exists() else None
    def status(): return json.loads((box / "data/status.json").read_text())
    def raw(w): return len(list((box / "raw" / w / "q").glob("*.json"))) if (box / "raw" / w / "q").exists() else 0
    def check(name, ok, note): rows.append((name, bool(ok), note)); print(("통과" if ok else "실패"), name, "—", note)

    rc, last = run()
    check("1. 처음 실행(저장한 주 없음)", rc == 0 and week() == OLD and len(api.calls) == 1 + 1 + 1 + 12 and (box / "data/questions.json").exists(),
          f"종료 {rc} · 호출 {len(api.calls)}건(지역 1 + 측정 주 확인 1 + 지역 1 + 질문 12) · 저장한 주 {week()} · build() 가 data/questions.json 을 만듦")
    rc, last = run()
    check("2. 같은 주", rc == 3 and len(api.calls) == 1, f"종료 {rc} · 호출 {len(api.calls)}건 · “{last}”")
    api.week, api.n = NEW, 120
    rc, last = run(SUN)
    check("3. 새 주인데 일요일, 질문 120개", rc == 4 and week() == OLD and len(api.calls) == 2 and raw(NEW) == 0, f"종료 {rc} · 호출 {len(api.calls)}건 · 저장한 주 {week()} 그대로 · “{last}”")
    api.n = 12
    rc, last = run(SUN)
    check("4. 새 주인데 일요일, 질문 12개", rc == 0 and week() == NEW and raw(NEW) == 12, f"종료 {rc} · 한도 안이라 받음 · 저장한 주 {week()}")
    api.fail = 500
    rc, last = run()
    check("5. API가 답하지 않음(HTTP 500)", rc == 2 and week() == NEW and status()["ok"] is False and status()["tried"]["http"] == 500, f"종료 {rc} · 저장한 주 {week()} 그대로 · status.json 에 실패({status()['tried']['http']}) 적음")
    api.fail = 0
    rc, last = run()
    check("6. 그 뒤 API가 다시 답함", rc == 5 and status()["ok"] is True and status()["tried"] is None, f"종료 {rc} · 실패 알림 지움 · “{last}”")
    api.week, api.n, api.quota = NEWER, 40, 25                      # 측정 주 확인 1건 + 질문 24건을 주고 하루 한도 초과
    rc, last = run()
    got = raw(NEWER)
    check("7. 새 주를 받다가 하루 한도 초과", rc == 2 and week() == NEW and got == 24 and status()["ok"] is False, f"종료 {rc} · 40개 중 {got}개만 받음 · 저장한 주 {week()} 그대로")
    api.quota, api.busy = None, 1                                   # 다음 날, 받은 응답(raw/)이 남아 있는 같은 폴더에서: 한도가 풀렸고, 한 번은 ‘잠깐 뒤에’(429 Retry-After)
    rc, last = run()
    asked = sum(1 for c in api.calls if c.startswith("/questions/")) - 1
    check("8. 같은 폴더에서 다시 실행(raw/ 남음) + 429 Retry-After 한 번", rc == 0 and week() == NEWER and raw(NEWER) == 40 and asked == 16 + 1, f"종료 {rc} · 남은 16개만 물음(다시 물은 것 1건 포함 {asked}건) · 저장한 주 {week()}")
    api.week, api.quota = NEWEST, 25                                # 그다음 주도 받다가 한도 초과. 이번에는 GitHub Actions 처럼: 다음 실행은 새로 받아 온 저장소(raw/ 없음)에서 돈다
    run()
    shutil.rmtree(box / "raw", ignore_errors=True)
    api.quota = None
    rc, last = run()
    asked = sum(1 for c in api.calls if c.startswith("/questions/")) - 1
    check("9. 새 러너에서 다시 실행(raw/ 없음, GitHub Actions)", rc == 0 and week() == NEWEST and raw(NEWEST) == 40 and asked == 40 and status()["ok"] is True,
          f"종료 {rc} · 40개를 처음부터 다시 받음({asked}건) · 저장한 주 {week()} · 실패 알림 지움")
    check("10. 키는 Authorization 머리말로만", api.bad_auth == 0 and api.key_in_url == 0, f"머리말 없는 호출 {api.bad_auth}건 · 주소에 키가 든 호출 {api.key_in_url}건")
    r = subprocess.run([sys.executable, "-c", "import genrank_weekly as g; print(g.BASE)"], capture_output=True, text=True, cwd=box, env=dict(env, GENRANK_API_BASE="https://example.com/api"))
    check("11. 다른 주소로 바꿔치기 거절", r.stdout.strip() == "https://www.genrank.com/api/v2", f"GENRANK_API_BASE 에 이 컴퓨터 밖의 주소를 넣으면 무시함 → {r.stdout.strip()}")
    # ---- 화면 만들기 본보기와 배포 뒤 기다림
    import time
    for f in ("build_site.py", "wait_live.py"):
        shutil.copy(HERE / f, box / f)
    r = subprocess.run([sys.executable, str(box / "build_site.py")], capture_output=True, text=True, env=dict(env, BUILD_ID="b2"))
    page = (box / "dist/index.html").read_text(encoding="utf-8") if (box / "dist/index.html").exists() else ""
    check("12. 화면 만들기 본보기", r.returncode == 0 and "출처:" in page and f"{NEWEST} 주 측정" in page and "genrank.com/ko-kr/q/" in page and (box / "dist/build.txt").read_text() == "b2",
          "측정 주, “출처: GenRank.com” 링크, 질문 페이지 링크가 있고 dist/build.txt 에 판 표시를 적음")
    st = status(); st.update(ok=False, tried={"at": "x", "asked": 40, "received": 24, "http": 429}); (box / "data/status.json").write_text(json.dumps(st))
    subprocess.run([sys.executable, str(box / "build_site.py")], capture_output=True, text=True, env=dict(env, BUILD_ID="b2"))
    check("13. 다 못 읽은 주의 화면", "다시 읽지 못했습니다" in (box / "dist/index.html").read_text(encoding="utf-8"), "화면 위에 ‘물은 40건 중 24건 받음, HTTP 429’ 알림")
    t0 = [None]
    class Old(http.server.SimpleHTTPRequestHandler):            # 배포 직후처럼: 처음 2초는 지난 판의 build.txt 를 돌려준다
        def __init__(self, *a, **k): super().__init__(*a, directory=str(box / "dist"), **k)
        def log_message(self, *a): pass
        def do_GET(self):
            if t0[0] is None: t0[0] = time.time()
            if self.path == "/build.txt" and time.time() - t0[0] < 2:
                self.send_response(200); self.end_headers(); self.wfile.write(b"b1"); return
            super().do_GET()
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Old); threading.Thread(target=web.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{web.server_address[1]}"
    r = subprocess.run([sys.executable, "-c", f"import sys, wait_live; sys.exit(wait_live.main('{url}', 'b2', 0.5, 8))"], capture_output=True, text=True, cwd=box)
    check("14. 배포 뒤: 지난 판이 2초 남아 있음", r.returncode == 0 and "is live after" in r.stdout, r.stdout.strip().replace("\n", " · "))
    r = subprocess.run([sys.executable, "-c", f"import sys, wait_live; sys.exit(wait_live.main('{url}', 'b3', 0.5, 2))"], capture_output=True, text=True, cwd=box)
    check("15. 배포 뒤: 끝내 새 판이 보이지 않음", r.returncode == 1 and "FAIL" in r.stdout, r.stdout.strip()[:90])
    web.shutdown()
    srv.shutdown(); shutil.rmtree(box, ignore_errors=True)
    bad = [n for n, ok, _ in rows if not ok]
    print(f"test_weekly: {len(rows) - len(bad)}/{len(rows)} 통과")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
