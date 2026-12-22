"""SOXL 리액터 시세 수집(야후, GitHub 클라우드에서 돈다) → raw.json. 키·계좌 정보는 쓰지 않는다.

- 일봉 1년, 정규장 30분봉 330개, 정규장 5분봉 240개, 시간외(프리마켓·애프터마켓) 5분봉을 받는다.
- 프리마켓이 열렸으면 오늘 프리마켓만, 아니면 마지막 거래일 애프터마켓을 ext 로 넣는다.
"""
import sys, json, time, datetime as dt, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "nightdesk-soxl/1.0 (personal dashboard)", "Accept": "application/json"}


def chart(sym, interval, rng, ext=False):
    q = f"/v8/finance/chart/{urllib.parse.quote(sym)}?interval={interval}&range={rng}&includePrePost={'true' if ext else 'false'}"
    err = None
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://query{1 + i % 2}.finance.yahoo.com{q}", headers=UA), timeout=20) as r:
                x = json.load(r)["chart"]["result"][0]
            z = x["indicators"]["quote"][0]
            return [(dt.datetime.fromtimestamp(t, NY), *(round(float(z[k][j] if z[k][j] is not None else z["close"][j]), 4) for k in ("open", "high", "low", "close")), float(z["volume"][j] or 0))
                    for j, t in enumerate(x.get("timestamp") or []) if z["close"][j] is not None]
        except Exception as e:  # noqa: BLE001
            err = e; time.sleep(2 * (i + 1))
    raise RuntimeError(f"{sym} {interval}: {err}")


mins = lambda t: t.hour * 60 + t.minute
reg = lambda t: 570 <= mins(t) < 960


def bars(rows, step):
    """step 분 칸으로 묶는다(마지막 진행 중 봉의 어긋난 시각도 제 칸에 넣는다)."""
    out = {}
    for t, o, h, l, c, v in rows:
        k = mins(t) // step * step; key = f"{t:%m-%d} {k // 60:02d}:{k % 60:02d}"; b = out.get(key)
        if b:
            b[2], b[3], b[4], b[5] = max(b[2], h), min(b[3], l), c, b[5] + v
        else:
            out[key] = [key, o, h, l, c, v]
    return list(out.values())


def fill(b, keys):
    """거래가 없어 빠진 봉은 직전 종가로 채워 모든 종목의 봉 수를 맞춘다."""
    d = {r[0]: r for r in b}; out, pc = [], b[0][1]
    for k in keys:
        r = d.get(k) or [k, pc, pc, pc, pc, 0]; out.append(r); pc = r[4]
    return out


def one(sym):
    d, m, f = chart(sym, "1d", "1y"), chart(sym, "30m", "60d"), chart(sym, "5m", "5d", True)
    return sym, d, [r for r in m if reg(r[0])], f


def main(out="raw.json"):
    W = json.loads((HERE / "weights.json").read_text(encoding="utf-8"))
    syms = ["SOXL", *W["w"], "^SOX", "^IXIC"]
    with ThreadPoolExecutor(4) as ex:
        A = {s: (d, m, f) for s, d, m, f in ex.map(one, syms)}
    d, m, f = A["SOXL"]; last = m[-1][0].date(); now = f[-1][0]
    k30 = [b[0] for b in bars(m, 30)]; k5 = [b[0] for b in bars([r for r in f if reg(r[0])], 5)]
    kind = "pre" if now.date() > last and mins(now) < 570 else "post" if now.date() == last and mins(now) >= 960 else None
    D = {}
    for s, (d, m, f) in A.items():
        e = [r for r in f if kind == "pre" and r[0].date() == now.date() and 240 <= mins(r[0]) < 570 or kind == "post" and r[0].date() == last and 960 <= mins(r[0]) < 1200] if s[0] != "^" else []
        D[s] = dict(d=[[f"{r[0]:%Y-%m-%d}", *r[1:]] for r in d if r[0].date() <= last], m=fill(bars(m, 30), k30)[-330:],
                    f=fill(bars([r for r in f if reg(r[0])], 5), k5)[-240:], ext=bars(e, 5), ext30=bars(e, 30),
                    pre=[e[-1][0].isoformat(), e[-1][4]] if e else None, name=s)
        if D[s]["d"][-1][0] != f"{last}":
            raise SystemExit(f"{s}: 일봉 마지막 날짜 {D[s]['d'][-1][0]} ≠ {last}")
    D["_"] = dict(kind=kind, at=now.isoformat(), open=kind is None and dt.datetime.now(NY).date() == last and mins(dt.datetime.now(NY)) < 960)
    Path(out).write_text(json.dumps(D), encoding="utf-8")
    print(f"야후 시세 {len(A)}종목 · 일봉 {last} · 30분봉 {len(k30)}개 · 시간외 {kind} {len(D['SOXL']['ext'])}봉 · 기준 {now:%m-%d %H:%M} 뉴욕")


if __name__ == "__main__":
    main(*sys.argv[1:])
