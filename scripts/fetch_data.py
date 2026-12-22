"""yfinance로 시장 지표의 최근 1개월 일봉을 받아 data/markets.json 을 만든다.

실패한 심볼은 건너뛰지 않고 error 필드를 채워 남긴다(화면에서 '데이터 없음' 카드로 표시).
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yfinance as yf

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "markets.json"

# (id, 심볼 후보들, 이름, 그룹, 단위, 배수)
# 심볼 후보는 앞에서부터 시도하고 첫 성공을 쓴다.
SYMBOLS = [
    ("GSPC", ["^GSPC"], "S&P 500", "us", "pt", 1),
    ("IXIC", ["^IXIC"], "나스닥", "us", "pt", 1),
    ("DJI", ["^DJI"], "다우존스", "us", "pt", 1),
    ("RUT", ["^RUT"], "러셀 2000", "us", "pt", 1),
    ("KS11", ["^KS11"], "코스피", "kr", "pt", 1),
    ("KQ11", ["^KQ11"], "코스닥", "kr", "pt", 1),
    ("USDKRW", ["KRW=X"], "원/달러", "fx", "원", 1),
    ("JPYKRW", ["JPYKRW=X"], "원/엔(100엔)", "fx", "원", 100),
    ("EURKRW", ["EURKRW=X"], "원/유로", "fx", "원", 1),
    ("DXY", ["DX-Y.NYB"], "달러인덱스", "fx", "pt", 1),
    ("GOLD", ["GC=F"], "금", "cmd", "$/oz", 1),
    ("SILVER", ["SI=F"], "은", "cmd", "$/oz", 1),
    ("WTI", ["CL=F"], "WTI 원유", "cmd", "$/bbl", 1),
    ("COPPER", ["HG=F"], "구리", "cmd", "$/lb", 1),
    ("US10Y", ["^TNX"], "미국채 10년", "rate", "%", 1),
    ("US2Y", ["2YY=F", "^IRX"], "미국채 2년", "rate", "%", 1),
    ("VIX", ["^VIX"], "VIX 공포지수", "etc", "pt", 1),
    ("N225", ["^N225"], "니케이 225", "asia", "pt", 1),
    ("SSE", ["000001.SS"], "상해종합", "asia", "pt", 1),
    ("HSI", ["^HSI"], "항셍", "asia", "pt", 1),
    ("BTC", ["BTC-USD"], "비트코인", "etc", "$", 1),
    ("SOX", ["^SOX"], "필라델피아 반도체", "etc", "pt", 1),
]

GROUP_NAMES = {
    "us": "미국", "kr": "한국", "fx": "환율", "cmd": "원자재",
    "rate": "금리", "asia": "아시아", "etc": "기타",
}


def _clean(v):
    return None if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else v


def fetch_one(symbol: str, mult: float):
    hist = yf.Ticker(symbol).history(period="1mo", interval="1d", auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist:
        raise RuntimeError("빈 데이터")
    closes = hist["Close"].dropna()
    if len(closes) < 2:
        raise RuntimeError(f"종가 {len(closes)}개뿐")
    dates = [d.strftime("%Y-%m-%d") for d in closes.index]
    vals = [round(float(v) * mult, 4) for v in closes.values]
    last_ts = closes.index[-1]
    return dates, vals, last_ts


def build_record(id_, symbol, name, group, unit, dates, vals, last_ts, note=None):
    value, prev = vals[-1], vals[-2]
    change = value - prev
    pct = (change / prev * 100) if prev else None
    # 일봉 인덱스는 거래소 현지 자정이라 KST로 바꾸면 오해를 부른다 -> 거래일(현지) 그대로 표시
    asof = f"{last_ts.strftime('%Y-%m-%d')} 기준"
    rec = {
        "id": id_, "symbol": symbol, "name": name, "group": group,
        "groupName": GROUP_NAMES[group], "unit": unit,
        "value": round(value, 4), "prev": round(prev, 4),
        "change": round(change, 4), "changePct": _clean(round(pct, 4) if pct is not None else None),
        "closes": vals, "dates": dates, "asOf": asof, "error": None,
    }
    if note:
        rec["note"] = note
    return rec


def error_record(id_, symbols, name, group, unit, err):
    return {
        "id": id_, "symbol": symbols[0], "name": name, "group": group,
        "groupName": GROUP_NAMES[group], "unit": unit, "value": None, "prev": None,
        "change": None, "changePct": None, "closes": [], "dates": [], "asOf": None,
        "error": err,
    }


def spread_record(r10, r2):
    """장단기 금리차(10년-2년), 공통 날짜 기준. 단위 %p, 변화는 bp로도 보여줄 수 있게."""
    m2 = dict(zip(r2["dates"], r2["closes"]))
    dates, vals = [], []
    for d, v in zip(r10["dates"], r10["closes"]):
        if d in m2:
            dates.append(d)
            vals.append(round(v - m2[d], 4))
    if len(vals) < 2:
        raise RuntimeError("공통 날짜 부족")
    value, prev = vals[-1], vals[-2]
    return {
        "id": "SPREAD", "symbol": f"{r10['symbol']} - {r2['symbol']}",
        "name": "장단기 금리차(10Y-2Y)", "group": "rate", "groupName": GROUP_NAMES["rate"],
        "unit": "%p", "value": value, "prev": prev, "change": round(value - prev, 4),
        "changePct": None, "closes": vals, "dates": dates, "asOf": r10["asOf"], "error": None,
        "note": "계산값" + (" (2년물 대신 13주물 ^IRX 사용)" if r2["symbol"] == "^IRX" else ""),
    }


def main() -> int:
    records = []
    for id_, cands, name, group, unit, mult in SYMBOLS:
        last_err = None
        for i, sym in enumerate(cands):
            try:
                dates, vals, ts = fetch_one(sym, mult)
                note = f"{cands[0]} 대신 {sym} 사용" if i > 0 else None
                records.append(build_record(id_, sym, name, group, unit, dates, vals, ts, note))
                print(f"  OK   {sym:10s} {name} = {vals[-1]}")
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{sym}: {e}"
        else:
            records.append(error_record(id_, cands, name, group, unit, last_err))
            print(f"  FAIL {cands[0]:10s} {name} -> {last_err}")

    by_id = {r["id"]: r for r in records}
    try:
        if by_id["US10Y"]["error"] or by_id["US2Y"]["error"]:
            raise RuntimeError("10년/2년 데이터 없음")
        sp = spread_record(by_id["US10Y"], by_id["US2Y"])
    except Exception as e:  # noqa: BLE001
        sp = error_record("SPREAD", ["^TNX - 2Y"], "장단기 금리차(10Y-2Y)", "rate", "%p", str(e))
    idx = next(i for i, r in enumerate(records) if r["id"] == "US2Y")
    records.insert(idx + 1, sp)

    ok = [r for r in records if not r["error"]]
    out = {
        "generatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "source": "Yahoo Finance (yfinance)",
        "groups": GROUP_NAMES,
        "okCount": len(ok),
        "failCount": len(records) - len(ok),
        "markets": records,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {OUT} (성공 {len(ok)} / 전체 {len(records)})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
