"""국가교통정보센터 CCTV 목록을 받아 data/ 폴더에 지역별 파일로 나눈다. GitHub 자동 작업에서 돈다.
키는 GitHub 비밀 보관함(ITS_KEY)에서만 읽고, 화면이나 파일에 남기지 않는다."""
import concurrent.futures, json, math, os, pathlib, sys, time, urllib.parse, urllib.request

API = "https://openapi.its.go.kr:9443/cctvInfo"
HOST = "https://cctvsec.ktict.co.kr/"          # 이 주소의 영상만 싣는다
LIVE = "https://leesujung81-netizen.github.io/cctv-map/data/all.json"
XS, YS = range(249, 264), range(66, 78)         # 0.5도 칸 번호(경도*2, 위도*2)


def ask(key, kind):
    q = urllib.parse.urlencode(dict(apiKey=key, type=kind, cctvType=4, minX=124.5, maxX=131.9, minY=33, maxY=38.7, getType="json"))
    why = ""
    for n in range(3):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
                data = json.load(r)["response"].get("data") or []
            return data if isinstance(data, list) else [data]
        except Exception as e:                  # 오류 글에 주소(키)가 섞일 수 있어 종류만 남긴다
            why = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
            time.sleep(4 * (n + 1))
    raise RuntimeError(why)


def reach():
    """키가 없을 때: 공개 체험용 키로 교통센터까지 연결만 되는지 본다."""
    q = urllib.parse.urlencode(dict(apiKey="test", type="ex", cctvType=4, minX=126.8, maxX=127.3, minY=37.3, maxY=37.7, getType="json"))
    try:
        with urllib.request.urlopen(f"{API}?{q}", timeout=40) as r:
            return f"연결됨 {r.status}, {len(r.read())}바이트"
    except Exception as e:
        return f"연결 안 됨 {type(e).__name__} {getattr(e, 'reason', '')}"


def collect(key):
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        ex, its = pool.map(lambda k: ask(key, k), ["ex", "its"])
    out = []
    for kind, rows in (("ex", ex), ("its", its)):
        for r in rows:
            url = str(r.get("cctvurl") or "").replace("http://", "https://", 1)
            try:
                x, y = float(r["coordx"]), float(r["coordy"])
            except (KeyError, TypeError, ValueError):
                continue
            if url.startswith(HOST) and math.isfinite(x) and math.isfinite(y):
                out.append([kind, x, y, str(r.get("cctvname") or ""), url[len(HOST):]])
    if len(out) < 3000:                         # 평소 1만 1천 곳. 너무 적으면 잘못 받은 것으로 본다
        raise RuntimeError(f"목록이 너무 적음 {len(out)}")
    return {"t": int(time.time()), "c": out}


def write(d, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save = lambda name, rows: (folder / name).write_text(json.dumps({"t": d["t"], "c": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tiles = {(x, y): [] for x in XS for y in YS}
    for c in d["c"]:
        tiles.setdefault((math.floor(c[1] * 2), math.floor(c[2] * 2)), []).append(c)
    save("all.json", d["c"])
    for (x, y), rows in tiles.items():
        save(f"{x}_{y}.json", rows)


def main():
    folder, key = pathlib.Path(sys.argv[1]), os.environ.get("ITS_KEY", "").strip()
    d = None
    if key:
        try:
            d = collect(key)
            print("새 목록", len(d["c"]), "곳")
        except Exception as e:
            print("::warning::새 목록을 못 받음", e if isinstance(e, RuntimeError) else type(e).__name__)
    else:
        print("::warning::ITS_KEY가 아직 없음. 교통센터", reach())
    if d is None:                               # 실패하면 지금 공개된 목록을 그대로 다시 싣는다
        try:
            with urllib.request.urlopen(LIVE, timeout=30) as r:
                d = json.load(r)
            print("이전 목록 유지", len(d["c"]), "곳")
        except Exception:
            print("이전 목록도 없음")
            return
    write(d, folder)


if __name__ == "__main__":
    main()
