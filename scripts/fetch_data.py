"""시장 지표(1년 일봉)와 경제 일정을 받아 data/markets.json 을 만든다.

- 미국 국채 금리(10년·2년, 금리차): 미국 재무부 Daily Treasury Par Yield Curve CSV(공식, 키 없음).
  실패하면 Yahoo 로 대신하고 그 지표에 임시 출처(src="yahoo")를 남긴다.
- 나머지 지표: yfinance 1년 일봉(임시 출처, 비영리 시험용) -> 현재값/전일대비 + 이동평균·52주 범위·
  수익률·변동성 통계, 스파크라인용 최근 1개월 종가. 실패한 심볼은 error 필드를 채워 남긴다.
- 일정: 공식 발표 일정만. BEA 발표일 JSON(GDP·PCE, 자동) + data/events_manual.json(BLS·FOMC·금통위,
  공식 일정표에서 옮김). 발표된 실제 수치는 BLS 공개 API v1(키 없음)에서만. 예상치는 쓰지 않는다.
- 각 출처는 data/SOURCES.md 에 이용 조건과 함께 정리. 화면 하단 출처 표시는 sources 목록으로 만든다.
"""
from __future__ import annotations

import argparse
import json
import os
import math
import statistics
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yfinance as yf

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "markets.json"
MANUAL_EVENTS = ROOT / "data" / "events_manual.json"

SPARK_DAYS = 22  # 스파크라인: 최근 약 1개월(거래일)
BIG_MOVE_PCT = 1.0  # "하루 1% 넘게 움직인 날" 세기 기준
# 한국 투자자별 순매수·오른/내린 종목 수: 네이버 증권 모바일 API(키 없음, 비공식·문서 없음).
# 약관·차단 위험이 있으면 False 로 끄면 화면에서 해당 칸만 사라진다.
KR_FLOW_ENABLED = False  # 공개 사이트에서는 끔(비공식 API). 개인용으로만 켤 것

# 관심 종목 후보(미국·한국 대형주 30개). 화면에서 최대 5개 골라 등록.
STOCKS = [
    ("AAPL", "애플", "us"), ("MSFT", "마이크로소프트", "us"), ("NVDA", "엔비디아", "us"),
    ("AMZN", "아마존", "us"), ("GOOGL", "알파벳(구글)", "us"), ("META", "메타", "us"),
    ("TSLA", "테슬라", "us"), ("AVGO", "브로드컴", "us"), ("BRK-B", "버크셔 해서웨이", "us"),
    ("JPM", "JP모건", "us"), ("LLY", "일라이 릴리", "us"), ("V", "비자", "us"),
    ("NFLX", "넷플릭스", "us"), ("COST", "코스트코", "us"), ("AMD", "AMD", "us"),
    ("005930.KS", "삼성전자", "kr"), ("000660.KS", "SK하이닉스", "kr"), ("373220.KS", "LG에너지솔루션", "kr"),
    ("207940.KS", "삼성바이오로직스", "kr"), ("005380.KS", "현대차", "kr"), ("000270.KS", "기아", "kr"),
    ("068270.KS", "셀트리온", "kr"), ("035420.KS", "NAVER", "kr"), ("035720.KS", "카카오", "kr"),
    ("105560.KS", "KB금융", "kr"), ("055550.KS", "신한지주", "kr"), ("012450.KS", "한화에어로스페이스", "kr"),
    ("329180.KS", "HD현대중공업", "kr"), ("005490.KS", "POSCO홀딩스", "kr"), ("028260.KS", "삼성물산", "kr"),
]

# (id, 심볼 후보들, 이름, 그룹, 단위, 배수) — 심볼 후보는 앞에서부터 시도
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


# ---------------------------------------------------------------- 지표 통계
def _r(v, d=4):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(v, d)


def _ma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def _ret(vals, n):
    return (vals[-1] / vals[-1 - n] - 1) * 100 if len(vals) > n and vals[-1 - n] else None


def compute_stats(vals, is_rate=False, ret_vals=None):
    """vals: 1년 종가(오래된 것 -> 최근). 금리는 수익률(%) 대신 변화폭(%p)도 같이.
    ret_vals: 수익률(1주·1개월·3개월)만 따로 계산할 배당 조정 종가(개별 종목·ETF). 없으면 vals."""
    cur = vals[-1]
    rv = ret_vals if ret_vals is not None and len(ret_vals) == len(vals) else vals
    hi, lo = max(vals), min(vals)
    st = {
        "ma20": _r(_ma(vals, 20)), "ma50": _r(_ma(vals, 50)),
        "ma60": _r(_ma(vals, 60)), "ma125": _r(_ma(vals, 125)), "ma200": _r(_ma(vals, 200)),
        "hi52": _r(hi), "lo52": _r(lo),
        "ddFromHigh": _r((cur / hi - 1) * 100 if hi else None, 2),
        "pos1y": _r((cur - lo) / (hi - lo) * 100 if hi != lo else 50.0, 1),
        "ret1w": _r(_ret(rv, 5), 2), "ret1m": _r(_ret(rv, 21), 2), "ret3m": _r(_ret(rv, 63), 2),
        "ret20d": _r(_ret(rv, 20), 2),  # 최근 20거래일 변화(시장 분위기 온도)
        "days": len(vals),
    }
    for n in (20, 50, 60, 125, 200):
        ma = st[f"ma{n}"]
        st[f"vsMa{n}"] = _r((cur / ma - 1) * 100, 2) if ma else None
    all_rets = [(vals[i] / vals[i - 1] - 1) * 100 for i in range(1, len(vals)) if vals[i - 1]]
    st["bigMoves"] = sum(1 for r in all_rets if abs(r) > BIG_MOVE_PCT)
    st["bigMovePct"] = BIG_MOVE_PCT
    rets = [vals[i] / vals[i - 1] - 1 for i in range(max(1, len(vals) - 20), len(vals)) if vals[i - 1]]
    st["vol20"] = _r(statistics.pstdev(rets) * math.sqrt(252) * 100, 2) if len(rets) >= 5 else None
    if rv is not vals:
        st["retAdj"] = True  # 수익률은 배당 빠진 날 하락을 되돌린(배당 조정) 종가 기준
    if is_rate:  # 금리는 bp 변화가 의미 있음
        for key, n in (("chg1w", 5), ("chg1m", 21), ("chg3m", 63)):
            st[key] = _r(cur - vals[-1 - n], 4) if len(vals) > n else None
    return st


FILLED_LAST = {}  # 심볼 -> 날짜: 일봉 종가가 비어 같은 Yahoo 응답의 마감 시세로 채운 날


def _fill_last_close(hist, tk, symbol):
    """Yahoo 지수 일봉은 장이 끝난 뒤에도 하루 넘게 마지막 행 Close 가 NaN 인 채로 오는 일이 있다
    (2026-12-30 코스피·닛케이·상하이: 시가·거래량은 있고 종가만 비어 있음 -> 그 행을 버려 12/29 기준으로 보였음).
    같은 응답의 메타(regularMarketPrice, regularMarketTime)가 그 날짜의 정규장 마감 뒤 값이면 그 값으로 채운다.
    출처는 그대로 Yahoo. 장중(마감 전)이면 채우지 않는다."""
    try:
        import pandas as pd
        last = hist.index[-1]
        md = tk.history_metadata or {}
        price, mtime = md.get("regularMarketPrice"), md.get("regularMarketTime")
        if price is None or mtime is None or md.get("instrumentType") not in ("INDEX", "EQUITY", "ETF"):
            return hist
        mtime = mtime.tz_convert(last.tz) if hasattr(mtime, "tz_convert") else mtime
        end = ((md.get("currentTradingPeriod") or {}).get("regular") or {}).get("end")
        if md.get("exchangeTimezoneName") == "Asia/Seoul":
            # Yahoo 는 한국 정규장 끝을 15:00 으로 주지만 실제 마감은 15:30(동시호가 뒤)
            krx_end = pd.Timestamp(f"{mtime.date()} 15:30").tz_localize(last.tz)
            end = krx_end if end is None or end < krx_end else end
        now = datetime.now(timezone.utc)
        closed = (end is not None and mtime >= end) or mtime.date() < now.astimezone(last.tz).date()
        if not closed:
            return hist
        if mtime.date() > last.date():
            # 그 거래일 일봉 행 자체가 아직 없음(2026-12-30 코스닥) -> 마감 시세로 한 행 덧붙임
            row = pd.DataFrame({c: [float("nan")] for c in hist.columns},
                               index=pd.DatetimeIndex([pd.Timestamp(mtime.date()).tz_localize(last.tz)], name=hist.index.name))
            hist = pd.concat([hist, row])
            last = hist.index[-1]
        elif mtime.date() != last.date() or not math.isnan(float(hist["Close"].iloc[-1])):
            return hist
        hist = hist.copy()
        hist.iloc[-1, hist.columns.get_loc("Close")] = float(price)
        if "Adj Close" in hist and math.isnan(float(hist["Adj Close"].iloc[-1])):
            hist.iloc[-1, hist.columns.get_loc("Adj Close")] = float(price)
        FILLED_LAST[symbol] = last.strftime("%Y-%m-%d")
        print(f"  보정 {symbol}: {FILLED_LAST[symbol]} 일봉 종가 없음 -> 같은 Yahoo 응답의 마감 시세 {price}")
    except Exception as e:  # noqa: BLE001
        print(f"  보정 건너뜀 {symbol}: {e}")
    return hist


def fetch_one(symbol: str, mult: float, adj: bool = False):
    """1년 일봉 종가. Yahoo Close 는 액면분할은 반영, 배당은 미반영.
    adj=True 면 (dates, vals, adj_vals): adj_vals 는 배당 조정 종가(Adj Close, 같은 날짜) — 개별 종목·ETF 수익률용."""
    tk = yf.Ticker(symbol)
    hist = tk.history(period="1y", interval="1d", auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist:
        raise RuntimeError("빈 데이터")
    hist = _fill_last_close(hist, tk, symbol)
    # 마감 전·미확정 행(Close 가 비어 있음)은 뺀다
    hist = hist[hist["Close"].notna()]
    if len(hist) < 2:
        raise RuntimeError(f"종가 {len(hist)}개뿐")
    dates = [d.strftime("%Y-%m-%d") for d in hist.index]
    vals = [round(float(v) * mult, 4) for v in hist["Close"].values]
    if not adj:
        return dates, vals
    if "Adj Close" in hist and hist["Adj Close"].notna().all():
        avals = [round(float(v) * mult, 4) for v in hist["Adj Close"].values]
    else:
        avals = vals
    return dates, vals, avals


def year_ago(dates, vals):
    """1년 일봉 중 마지막 날의 365일 전에 가장 가까운 거래일(같으면 더 오래된 날)과 그 종가.
    데이터가 1년이 안 되면 가장 오래된 날이 고른 날이 된다(화면이 RULES 기준으로 숨길지 정한다)."""
    if len(dates) < 2:
        return None
    last = datetime.strptime(dates[-1], "%Y-%m-%d")
    best = min(range(len(dates)), key=lambda i: (abs((last - datetime.strptime(dates[i], "%Y-%m-%d")).days - 365), i))
    if not vals[best]:
        return None
    return {"date": dates[best], "value": _r(vals[best]),
            "days": (last - datetime.strptime(dates[best], "%Y-%m-%d")).days}


SERIES = {}  # 주도주 비교·레버리지 계산용 1년 종가(수익률 기준값): id -> (dates, vals)


def build_record(id_, symbol, name, group, unit, dates, vals, note=None):
    value, prev = vals[-1], vals[-2]
    change = value - prev
    pct = (change / prev * 100) if prev else None
    rec = {
        "id": id_, "symbol": symbol, "name": name, "group": group,
        "groupName": GROUP_NAMES[group], "unit": unit,
        "value": _r(value), "prev": _r(prev), "change": _r(change), "changePct": _r(pct),
        "closes": vals[-SPARK_DAYS:], "dates": dates[-SPARK_DAYS:],
        # 일봉 인덱스는 거래소 현지 자정 -> 거래일(현지) 그대로 표시
        "asOf": f"{dates[-1]} 기준", "error": None,
        "stats": compute_stats(vals, is_rate=(group == "rate")),
    }
    if group == "fx":
        rec["yearAgo"] = year_ago(dates, vals)  # 원화 기준 본전(미국 주식 탭)
    if note:
        rec["note"] = note
    if FILLED_LAST.get(symbol) == dates[-1]:
        rec["lastFromQuote"] = dates[-1]  # 마지막 날 종가는 Yahoo 마감 시세(일봉 종가가 비어 있어서)
    return rec


def error_record(id_, symbols, name, group, unit, err):
    return {
        "id": id_, "symbol": symbols[0], "name": name, "group": group,
        "groupName": GROUP_NAMES[group], "unit": unit, "value": None, "prev": None,
        "change": None, "changePct": None, "closes": [], "dates": [], "asOf": None,
        "error": err, "stats": None,
    }


def fetch_markets():
    records, full = [], {}
    try:
        tsy, tsy_err = fetch_treasury(), None
        print(f"  재무부 금리: " + ", ".join(f"{k} {v[1][-1]} ({v[0][-1]})" for k, v in tsy.items()))
    except Exception as e:  # noqa: BLE001
        tsy, tsy_err = {}, str(e)
        print(f"  재무부 금리 실패 -> Yahoo 로 대신: {e}")
    for id_, cands, name, group, unit, mult in SYMBOLS:
        if id_ in tsy:
            dates, vals = tsy[id_]
            rec = build_record(id_, TREASURY_COLS[id_][1], name, group, unit, dates, vals, "미국 재무부")
            rec["src"] = "treasury"
            records.append(rec)
            full[id_] = (dates, vals)
            continue
        last_err = None
        for i, sym in enumerate(cands):
            try:
                dates, vals = fetch_one(sym, mult)
                note = f"{cands[0]} 대신 {sym} 사용" if i > 0 else None
                if id_ in TREASURY_COLS:
                    note = "재무부 자료를 못 받아 임시로 대신" + (f" ({sym})" if i > 0 else "")
                rec = build_record(id_, sym, name, group, unit, dates, vals, note)
                rec["src"] = "yahoo"
                records.append(rec)
                full[id_] = (dates, vals)
                SERIES[id_] = (dates, vals)
                print(f"  OK   {sym:10s} {name} = {vals[-1]} ({len(vals)}일)")
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{sym}: {e}"
        else:
            rec = error_record(id_, cands, name, group, unit, last_err)
            rec["src"] = "yahoo"
            records.append(rec)
            print(f"  FAIL {cands[0]:10s} {name} -> {last_err}")

    # 장단기 금리차(10년-2년): 공통 날짜 기준 1년 계산
    by_id = {r["id"]: r for r in records}
    try:
        if "US10Y" not in full or "US2Y" not in full:
            raise RuntimeError("10년/2년 데이터 없음")
        m2 = dict(zip(*full["US2Y"]))
        dates, vals = [], []
        for d, v in zip(*full["US10Y"]):
            if d in m2:
                dates.append(d)
                vals.append(round(v - m2[d], 4))
        if len(vals) < 2:
            raise RuntimeError("공통 날짜 부족")
        both_tsy = by_id["US10Y"].get("src") == by_id["US2Y"].get("src") == "treasury"
        sp = build_record("SPREAD", f"{by_id['US10Y']['symbol']} - {by_id['US2Y']['symbol']}",
                          "장단기 금리차(10Y-2Y)", "rate", "%p", dates, vals,
                          ("미국 재무부 · 계산값" if both_tsy else "계산값") +
                          (" (2년물 대신 13주물 ^IRX)" if by_id["US2Y"]["symbol"] == "^IRX" else ""))
        sp["changePct"] = None
        sp["src"] = "treasury" if both_tsy else "yahoo"
    except Exception as e:  # noqa: BLE001
        sp = error_record("SPREAD", ["10Y - 2Y"], "장단기 금리차(10Y-2Y)", "rate", "%p", str(e))
        sp["src"] = "treasury"
    idx = next(i for i, r in enumerate(records) if r["id"] == "US2Y")
    records.insert(idx + 1, sp)
    return records, tsy_err


# ---------------------------------------------------------------- 공통 HTTP
UA = "BWebStockInsight/1.0 (+https://github.com/jetbench/bwebstockinsight)"  # 브라우저 흉내 UA를 막는 공식 사이트가 있어 정직한 이름 사용


def _get(url, timeout=30, data=None, headers=None, tries=3):
    last = None
    for _ in range(tries):
        try:
            h = {"User-Agent": UA}
            h.update(headers or {})
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8-sig")
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(str(last))


def _get_json(url, timeout=30):
    return json.loads(_get(url, timeout=timeout))


# ---------------------------------------------------------------- 미국 국채 금리 (재무부 공식)
TREASURY_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
TREASURY_PAGE = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_par_yield_curve"
# id -> (재무부 CSV 열 이름, 화면 심볼)
TREASURY_COLS = {"US10Y": ("10 Yr", "UST 10Y"), "US2Y": ("2 Yr", "UST 2Y")}


def fetch_treasury():
    """Daily Treasury Par Yield Curve Rates: 올해+작년 CSV -> {id: (dates, vals)} (최근 1년 약 252영업일)."""
    year = datetime.now(KST).year
    rows = {}
    for y in (year - 1, year):
        text = _get(TREASURY_CSV.format(y=y))
        lines = text.strip().splitlines()
        head = [h.strip().strip('"') for h in lines[0].split(",")]
        for line in lines[1:]:
            parts = [p.strip().strip('"') for p in line.split(",")]
            if len(parts) != len(head):
                continue
            d = datetime.strptime(parts[0], "%m/%d/%Y").strftime("%Y-%m-%d")
            rows[d] = dict(zip(head, parts))
    out = {}
    for id_, (col, _sym) in TREASURY_COLS.items():
        dates, vals = [], []
        for d in sorted(rows):
            v = rows[d].get(col, "")
            if v not in ("", "N/A"):
                dates.append(d)
                vals.append(float(v))
        dates, vals = dates[-252:], vals[-252:]
        if len(vals) < 2:
            raise RuntimeError(f"재무부 {col} 값 부족")
        out[id_] = (dates, vals)
    return out


# ---------------------------------------------------------------- 경제 일정 (공식 발표 일정)
# BEA(미국 경제분석국): 공식 발표일 JSON(키 없음). GDP·개인소득지출(PCE 물가 포함)만 사용.
BEA_RELEASES = "https://apps.bea.gov/API/signup/release_dates.json"
BEA_PAGE = "https://www.bea.gov/news/schedule"
BEA_PICK = {
    "Gross Domestic Product": ("bea_gdp", "GDP(국내총생산)", True),
    "Personal Income and Outlays": ("bea_pce", "PCE 물가지수(개인소득·지출)", True),
}
# BLS(미국 노동통계국) 공개 API v1(키 없음): 발표된 수치(실제값)만. 예상치(컨센서스)는 쓰지 않는다.
BLS_API = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_SERIES = {
    "cpi_sa": "CUSR0000SA0",     # 소비자물가(계절조정) -> 지난달 대비
    "cpi_nsa": "CUUR0000SA0",    # 소비자물가(원계열) -> 1년 전 대비
    "payroll": "CES0000000001",  # 비농업 일자리 수(천 명, 계절조정)
    "unemp": "LNS14000000",      # 실업률(%)
    "ppi_sa": "WPSFD4",          # 생산자물가 최종수요(계절조정) -> 지난달 대비
}


BLS_PAGES = {
    "bls_cpi": "https://www.bls.gov/schedule/news_release/cpi.htm",
    "bls_emp": "https://www.bls.gov/schedule/news_release/empsit.htm",
    "bls_ppi": "https://www.bls.gov/schedule/news_release/ppi.htm",
}


def fetch_bea_events():
    data = _get_json(BEA_RELEASES)
    out, seen = [], set()
    for name, (kind, title, key) in BEA_PICK.items():
        for iso in (data.get(name) or {}).get("release_dates", []):
            k = datetime.fromisoformat(iso).astimezone(KST)
            sig = (kind, k.isoformat())
            if sig in seen:
                continue
            seen.add(sig)
            out.append({
                "date": k.strftime("%Y-%m-%d"), "time": k.strftime("%H:%M"), "country": "미국",
                "title": title, "titleEn": name, "impact": "high", "actual": None,
                "key": key, "kind": kind, "sep": False, "localDate": iso[:10], "source": BEA_PAGE,
            })
    return out


def _bls_values():
    year = datetime.now(KST).year
    body = json.dumps({"seriesid": list(BLS_SERIES.values()),
                       "startyear": str(year - 1), "endyear": str(year)}).encode()
    res = json.loads(_get(BLS_API, data=body, headers={"Content-Type": "application/json"}))
    if res.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS API: {res.get('status')} {res.get('message')}")
    by_id = {}
    for s in res["Results"]["series"]:
        vals = {}
        for x in s.get("data", []):
            if x.get("period", "").startswith("M") and x["period"] != "M13" and x.get("value") not in ("-", ""):
                vals[f"{x['year']}-{x['period'][1:]}"] = float(x["value"])
        by_id[s["seriesID"]] = vals
    return {k: by_id.get(v, {}) for k, v in BLS_SERIES.items()}


def _prev_month(ym, n=1):
    y, m = int(ym[:4]), int(ym[5:]) - n
    while m <= 0:
        y, m = y - 1, m + 12
    return f"{y}-{m:02d}"


def _pct(cur, base):
    return None if cur is None or not base else (cur / base - 1) * 100


def _signed(v, d=1):
    return f"{'+' if v > 0 else ''}{v:.{d}f}"


def bls_actual(kind, ref, v):
    """발표된 실제 수치를 쉬운 문장으로. 값이 아직 없으면 None."""
    if kind == "bls_cpi":
        mm = _pct(v["cpi_sa"].get(ref), v["cpi_sa"].get(_prev_month(ref)))
        yy = _pct(v["cpi_nsa"].get(ref), v["cpi_nsa"].get(_prev_month(ref, 12)))
        if mm is None:
            return None
        return f"지난달 대비 {_signed(mm)}%" + (f" · 1년 전 대비 {_signed(yy)}%" if yy is not None else "")
    if kind == "bls_emp":
        cur, prev, ur = v["payroll"].get(ref), v["payroll"].get(_prev_month(ref)), v["unemp"].get(ref)
        if cur is None or prev is None:
            return None
        return f"일자리 {_signed((cur - prev) / 10, 1)}만 개 · 실업률 {ur:.1f}%" if ur is not None else \
            f"일자리 {_signed((cur - prev) / 10, 1)}만 개"
    if kind == "bls_ppi":
        mm = _pct(v["ppi_sa"].get(ref), v["ppi_sa"].get(_prev_month(ref)))
        return None if mm is None else f"지난달 대비 {_signed(mm)}%"
    return None


def load_manual():
    raw = json.loads(MANUAL_EVENTS.read_text(encoding="utf-8"))
    out = []
    for e in raw.get("events", []):
        d, t, tz = e["date"], e.get("time"), e.get("tz", "Asia/Seoul")
        if t:
            if ZoneInfo is None:
                raise RuntimeError("zoneinfo 필요 (pip install tzdata)")
            local = datetime.fromisoformat(f"{d}T{t}").replace(tzinfo=ZoneInfo(tz))
            k = local.astimezone(KST)
            d, t = k.strftime("%Y-%m-%d"), k.strftime("%H:%M")
        src = raw.get("_sources", {}).get(e.get("source"), e.get("source", "manual"))
        out.append({
            "date": d, "time": t, "country": e["country"], "title": e["title"], "titleEn": e.get("titleEn", ""),
            "impact": e.get("impact", "high"), "actual": None,
            "key": bool(e.get("key", False)), "kind": e.get("kind"), "sep": bool(e.get("sep", False)),
            "localDate": e["date"], "refMonth": e.get("refMonth"),
            "source": BLS_PAGES.get(e.get("kind")) or src.split(" ")[0],
        })
        if e.get("impact") == "holiday":  # 휴장일·조기 폐장(NYSE·KRX 공식)
            out[-1].update({"holidayName": e.get("holidayName"), "closeKst": e.get("closeKst")})
        if e.get("impact") == "earnings" or e.get("kind") == "expo":  # 실적 시즌(회사 공식 IR)·행사(주최 측 공식 사이트)에서 확인한 날짜만
            out[-1].update({"easy": e.get("easy"), "when": e.get("when"), "srcName": e.get("srcName"), "tag": e.get("tag")})
    # 한국장 시간이 평소와 다른 날(KRX 공식 공시·넥스트레이드 공식 공지에서 확인한 날만)
    for h in raw.get("krxSpecialHours", []):
        srcs = [x for x in h.get("sources", []) if str(x.get("url", "")).startswith("https://")]
        if not srcs:
            continue  # 공식 출처 링크가 없으면 싣지 않는다
        title = f"국내 증시 {h['open']} 개장(평소와 다름) — {h.get('reason') or '거래시간 임시 변경'}"
        out.append({
            "date": h["date"], "time": h["open"], "country": "한국", "title": title, "titleEn": "",
            "impact": "hours", "actual": None, "key": False, "kind": "krx_hours", "sep": False,
            "localDate": h["date"], "refMonth": None, "source": srcs[0]["url"],
            "open": h["open"], "close": h["close"], "nxtPremarket": h.get("nxtPremarket"),
            "easy": h.get("easy"), "detail": h.get("detail"), "reason": h.get("reason"), "sources": srcs,
        })
    return out


# ---------------------------------------------------------------- 기준금리 (공식·키 없는 출처)
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def _fred_series(series_id):
    try:
        text = _get(FRED_CSV.format(series_id))  # FRED는 브라우저 흉내 UA를 막는 경우가 있어 UA 로 받음
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"{series_id}: {e}") from None
    out = {}
    for line in text.splitlines()[1:]:
        parts = line.strip().split(",")
        if len(parts) == 2 and parts[1] not in ("", "."):
            out[parts[0]] = float(parts[1])
    if not out:
        raise RuntimeError(f"{series_id}: 값 없음")
    return out


def _range_at(series, day, before=True):
    """day(YYYY-MM-DD) 이전(before) 마지막 값 또는 이후 첫 값."""
    keys = sorted(series)
    if before:
        cands = [k for k in keys if k < day]
        return series[cands[-1]] if cands else None
    cands = [k for k in keys if k > day]
    return series[cands[0]] if cands else None


def fetch_policy():
    """미국 기준금리 목표 범위(FRED DFEDTARU/DFEDTARL), 한국 기준금리(수동, 한국은행 공식),
    FOMC·금통위 전체 회의 목록과 지난 회의 결과. 실패하면 이전 값을 쓰지 않고 error 를 남긴다."""
    raw = json.loads(MANUAL_EVENTS.read_text(encoding="utf-8"))
    srcs = raw.get("_sources", {})
    manual = load_manual()
    res = {"fed": None, "fedError": None, "korea": None, "fomc": [], "bok": []}
    up = lo = None
    try:
        up, lo = _fred_series("DFEDTARU"), _fred_series("DFEDTARL")
        days = sorted(set(up) & set(lo))
        changes, prev = [], None
        for dd in days:
            cur = (lo[dd], up[dd])
            if prev is not None and cur != prev:
                changes.append({"date": dd, "lower": cur[0], "upper": cur[1],
                                "changeBp": round((cur[1] - prev[1]) * 100)})
            prev = cur
        last = days[-1]
        res["fed"] = {"lower": lo[last], "upper": up[last], "asOf": last,
                      "changes": changes[-8:], "source": "FRED (St. Louis Fed) DFEDTARU·DFEDTARL"}
    except Exception as e:  # noqa: BLE001
        res["fedError"] = f"미국 기준금리를 받지 못했어요 ({e})"
    for e, rawe in zip(manual, raw.get("events", [])):
        if e.get("kind") not in ("fomc", "bok"):
            continue
        m = {"date": e["date"], "time": e["time"], "localDate": e["localDate"], "title": e["title"],
             "sep": e["sep"], "result": None}
        if e["kind"] == "fomc" and up and lo:
            b_u, b_l = _range_at(up, e["localDate"]), _range_at(lo, e["localDate"])
            a_u, a_l = _range_at(up, e["localDate"], before=False), _range_at(lo, e["localDate"], before=False)
            if b_u is not None and a_u is not None:
                m["result"] = {"lower": a_l, "upper": a_u, "changeBp": round((a_u - b_u) * 100)}
        res["fomc" if e["kind"] == "fomc" else "bok"].append(m)
    kb = raw.get("koreaBaseRate")
    if kb:
        hist = kb.get("history", [])
        res["korea"] = {"rate": kb["rate"], "changedOn": kb["changedOn"], "checkedOn": kb["checkedOn"],
                        "history": hist, "source": srcs.get(kb.get("source"), kb.get("source"))}
        for m in res["bok"]:
            if kb["checkedOn"] >= m["date"]:
                before = next((h["rate"] for h in hist if h["date"] < m["date"]), None)
                after = next((h["rate"] for h in hist if h["date"] <= m["date"]), None)
                if after is not None and before is not None:
                    m["result"] = {"rate": after, "changeBp": round((after - before) * 100)}
    print(f"  기준금리: 미국 {res['fed'] and (res['fed']['lower'], res['fed']['upper'])} " +
          f"(변경 {len(res['fed']['changes']) if res['fed'] else 0}건), 한국 {kb and kb['rate']}, "
          f"FOMC {len(res['fomc'])}회, 금통위 {len(res['bok'])}회" + (f", 오류 {res['fedError']}" if res["fedError"] else ""))
    return res


def fetch_calendar():
    now = datetime.now(KST)
    monday = (now - timedelta(days=now.weekday())).date()
    cal = {"weekStart": monday.isoformat(), "events": [], "error": None, "errors": [],
           "actualsAt": None, "actualsSource": None}
    try:
        bea = fetch_bea_events()
    except Exception as e:  # noqa: BLE001
        bea = []
        cal["errors"].append(f"BEA 발표 일정: {e}")
    try:
        manual = load_manual()
    except Exception as e:  # noqa: BLE001
        manual = []
        cal["errors"].append(f"events_manual.json: {e}")
    # 수동 일정: 이번 주부터 미래 전체(다음 FOMC/금통위 안내용)
    keep = [e for e in manual if date.fromisoformat(e["date"]) >= monday]
    evs = [e for e in bea if date.fromisoformat(e["date"]) >= monday] + keep
    # 이미 나온 BLS 발표에만 실제 수치를 붙인다(공식 API). 실패해도 일정은 그대로.
    if any(e["kind"] in ("bls_cpi", "bls_emp", "bls_ppi") for e in evs):
        try:
            v = _bls_values()
            n = 0
            for e in evs:
                if e.get("refMonth") and e["kind"] in ("bls_cpi", "bls_emp", "bls_ppi"):
                    e["actual"] = bls_actual(e["kind"], e["refMonth"], v)
                    n += bool(e["actual"])
            cal["actualsAt"] = now.strftime("%Y-%m-%d %H:%M KST")
            cal["actualsSource"] = "BLS 공개 API v1"
        except Exception as e:  # noqa: BLE001
            cal["errors"].append(f"BLS 발표 수치: {e}")
    if not bea:
        cal["error"] = "미국 GDP·PCE 발표 일정(BEA)을 받지 못했어요"
    # 공식 일정을 어디까지 확인했는지: 화면이 그 뒤를 '일정 확인 중'으로 표시
    try:
        cov = dict(json.loads(MANUAL_EVENTS.read_text(encoding="utf-8")).get("coverage") or {})
    except Exception:  # noqa: BLE001
        cov = {}
    if bea:
        cov["bea"] = max(e["date"] for e in bea)
    cal["coverage"] = cov
    evs.sort(key=lambda e: (e["date"], e["time"] or "00:00"))
    cal["events"] = evs
    print(f"  일정: BEA {len(bea)}건 중 {len([e for e in evs if e['kind'] and e['kind'].startswith('bea')])}건, "
          f"수동(BLS·FOMC·금통위·휴장일·장 시간 변경·세금·실적) {len(keep)}건" + (f", 오류 {cal['errors']}" if cal["errors"] else ""))
    return cal


def fetch_stocks():
    out, fails = [], []
    for sym, name, market in STOCKS:
        try:
            dates, vals, avals = fetch_one(sym, 1, adj=True)
            value, prev = vals[-1], vals[-2]
            SERIES[sym] = (dates, avals)
            out.append({
                "id": sym, "name": name, "market": market, "currency": "USD" if market == "us" else "KRW",
                "value": _r(value), "change": _r(value - prev), "changePct": _r((value / prev - 1) * 100 if prev else None),
                "asOf": dates[-1], "stats": compute_stats(vals, ret_vals=avals),
            })
        except Exception as e:  # noqa: BLE001
            fails.append(f"{sym}: {e}")
    print(f"  관심 종목 후보: {len(out)}/{len(STOCKS)}" + (f", 실패 {fails}" if fails else ""))
    return out, fails


# 주도주 이동 체크('요즘 어디가 강해요?')에만 쓰는 업종 대표값. 지수 자체를 받을 공식·키 없는 출처가 없어
# 지수를 그대로 따라가는 ETF 가격으로 대신한다(기존 임시 출처 Yahoo). 실패하면 error 를 남기고 화면은 '받지 못함'.
SECTORS = [
    ("KRHC", "143860.KS", "KRX 헬스케어(바이오)", "KRX 헬스케어 지수를 따라가는 ETF 가격으로 계산"),
]


def fetch_sectors():
    out = {}
    for id_, sym, name, note in SECTORS:
        try:
            dates, vals, avals = fetch_one(sym, 1, adj=True)
            SERIES[id_] = (dates, avals)
            out[id_] = {"id": id_, "symbol": sym, "name": name, "note": note, "src": "yahoo",
                        "asOf": dates[-1], "value": _r(vals[-1]), "stats": compute_stats(vals, ret_vals=avals), "error": None}
            print(f"  OK   {sym:10s} {name} 1개월 {out[id_]['stats']['ret1m']}% 3개월 {out[id_]['stats']['ret3m']}%")
        except Exception as e:  # noqa: BLE001
            out[id_] = {"id": id_, "symbol": sym, "name": name, "note": note, "src": "yahoo",
                        "asOf": None, "value": None, "stats": None, "error": f"{sym}: {e}"}
            print(f"  FAIL {sym:10s} {name} -> {e}")
    return out


# 주도주 비교는 같은 날짜끼리: 한쪽만 마지막 날 종가가 늦게 들어오면(예: 지수는 미확정, ETF 는 확정)
# 하루 차이로 비교가 어긋난다. 그룹마다 모든 계열이 가진 마지막 날을 끝으로, 기준 계열(코스피·S&P500)의
# 21·63거래일 전 날짜를 시작으로 잡고, 각 계열은 그 날짜(없으면 그 전 가장 가까운 날)의 종가로 계산한다.
LEADER_GROUPS = {
    "kr": ("KS11", ["KS11", "KQ11", "005930.KS", "000660.KS", "KRHC"]),
    "us": ("GSPC", ["GSPC", "SOX"]),
}


def _close_on(dates, vals, d):
    i = None
    for k, x in enumerate(dates):
        if x <= d:
            i = k
        else:
            break
    return (dates[i], vals[i]) if i is not None else (None, None)


def build_leader():
    out = {}
    for g, (ref, ids) in LEADER_GROUPS.items():
        have = [i for i in ids if i in SERIES]
        if ref not in SERIES or len(have) < 2:
            out[g] = {"error": "기준 계열 없음", "items": {}}
            continue
        end = min(SERIES[i][0][-1] for i in have)
        rd = [d for d in SERIES[ref][0] if d <= end]
        if len(rd) < 64:
            out[g] = {"error": "기간 부족", "items": {}}
            continue
        b1, b3 = rd[-22], rd[-64]
        items = {}
        for i in have:
            ds, vs = SERIES[i]
            d0, v0 = _close_on(ds, vs, end)
            d1, v1 = _close_on(ds, vs, b1)
            d3, v3 = _close_on(ds, vs, b3)
            if not (v0 and v1 and v3):
                continue
            items[i] = {"m1": _r((v0 / v1 - 1) * 100, 2), "m3": _r((v0 / v3 - 1) * 100, 2),
                        "end": d0, "endClose": _r(v0), "from1m": d1, "close1m": _r(v1), "from3m": d3, "close3m": _r(v3)}
        out[g] = {"asOf": end, "from1m": b1, "from3m": b3, "items": items, "error": None}
        print(f"  주도주 비교({g}) {b3}·{b1} -> {end}: " + ", ".join(f"{k} {v['m1']}/{v['m3']}" for k, v in items.items()))
    return out


# 레버리지 ETF 주의 체크: 지수 1배 결과 vs '같은 지수를 매일 2배·3배로 따라갔다면'(가상 계산, 수수료·이자 제외).
# 나스닥100 은 이 계산에만 쓴다(기존 임시 출처 Yahoo). SOX 는 지표 데이터 재사용.
LEVERAGE = [("NDX", "^NDX", "나스닥100"), ("SOX", None, "반도체(SOX)")]
LEV_DAYS = 63  # 최근 3개월(거래일)


def _lev_sim(vals, n, k):
    p = 1.0
    for i in range(len(vals) - n, len(vals)):
        p *= max(0.0, 1 + k * (vals[i] / vals[i - 1] - 1))
    return (p - 1) * 100


def fetch_leverage():
    out = {}
    for id_, sym, name in LEVERAGE:
        try:
            if sym:
                dates, vals = fetch_one(sym, 1)
                SERIES[id_] = (dates, vals)
            elif id_ in SERIES:
                dates, vals = SERIES[id_]
            else:
                raise RuntimeError("지표 데이터 없음")
            if len(vals) <= LEV_DAYS:
                raise RuntimeError(f"종가 {len(vals)}개뿐")
            st = compute_stats(vals)
            out[id_] = {"id": id_, "symbol": sym or "^SOX", "name": name, "src": "yahoo", "error": None,
                        "asOf": dates[-1], "from": dates[-1 - LEV_DAYS], "days": LEV_DAYS, "vol20": st["vol20"],
                        "x1": _r((vals[-1] / vals[-1 - LEV_DAYS] - 1) * 100, 2),
                        "x2": _r(_lev_sim(vals, LEV_DAYS, 2), 2), "x3": _r(_lev_sim(vals, LEV_DAYS, 3), 2),
                        "closes": vals[-1 - LEV_DAYS:], "dates": dates[-1 - LEV_DAYS:]}
            o = out[id_]
            print(f"  레버리지 {name}: {o['from']}->{o['asOf']} 1배 {o['x1']}% 2배 {o['x2']}% 3배 {o['x3']}% vol20 {o['vol20']}")
        except Exception as e:  # noqa: BLE001
            out[id_] = {"id": id_, "symbol": sym or "^SOX", "name": name, "src": "yahoo", "error": f"{e}"}
            print(f"  FAIL 레버리지 {name} -> {e}")
    return out


def _to_int(s):
    return int(str(s).replace(",", "").replace("+", "")) if s not in (None, "") else None


def fetch_kr_flow():
    """코스피·코스닥 투자자별 순매수(억원)와 오른/내린 종목 수."""
    if not KR_FLOW_ENABLED:
        return None
    res = {"source": "네이버 증권(비공식 모바일 API)", "unit": "억원", "markets": {}, "error": None}
    for code, name in (("KOSPI", "코스피"), ("KOSDAQ", "코스닥")):
        try:
            d = _get_json(f"https://m.stock.naver.com/api/index/{code}/integration")
            deal, ud = d.get("dealTrendInfo") or {}, d.get("upDownStockInfo") or {}
            bd = deal.get("bizdate", "")
            res["markets"][code] = {
                "name": name, "date": f"{bd[:4]}-{bd[4:6]}-{bd[6:8]}" if len(bd) == 8 else None,
                "personal": _to_int(deal.get("personalValue")), "foreign": _to_int(deal.get("foreignValue")),
                "institutional": _to_int(deal.get("institutionalValue")),
                "rise": _to_int(ud.get("riseCount")), "fall": _to_int(ud.get("fallCount")),
                "steady": _to_int(ud.get("steadyCount")), "upper": _to_int(ud.get("upperCount")),
                "lower": _to_int(ud.get("lowerCount")),
            }
        except Exception as e:  # noqa: BLE001
            res["error"] = f"{code}: {e}"
    res["fetchedAt"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    print(f"  한국 수급: {list(res['markets'])}" + (f", 오류 {res['error']}" if res["error"] else ""))
    return res


def build_sources(records, policy, calendar, tsy_err):
    """화면 하단 출처 표시용. temp=True 는 임시 출처(공식 출처로 바꾸기 전, 비영리 시험용)."""
    yahoo = [r["name"] for r in records if r.get("src") == "yahoo"]
    tsy = [r["name"] for r in records if r.get("src") == "treasury" and not r.get("error")]
    out = []
    if tsy:
        out.append({"what": "미국 국채 금리(10년·2년)·금리차", "name": "미국 재무부(U.S. Department of the Treasury)",
                    "url": TREASURY_PAGE, "temp": False})
    out.append({"what": "미국 기준금리", "name": "FRED, Federal Reserve Bank of St. Louis (원자료: 연준 이사회)",
                "url": "https://fred.stlouisfed.org/series/DFEDTARU", "temp": False})
    out.append({"what": "한국 기준금리·금통위 일정", "name": "한국은행",
                "url": "https://www.bok.or.kr/portal/singl/baseRate/list.do?dataSeCd=01&menuNo=200643", "temp": False})
    out.append({"what": "FOMC 일정", "name": "미국 연방준비제도 이사회(Federal Reserve Board)",
                "url": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", "temp": False})
    out.append({"what": "CPI·고용·PPI 발표일과 발표 수치", "name": "미국 노동통계국(BLS)",
                "url": "https://www.bls.gov/schedule/", "temp": False,
                "note": "BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov." +
                        (f" (수치 받은 시각 {calendar.get('actualsAt')})" if calendar.get("actualsAt") else "")})
    out.append({"what": "GDP·PCE 발표일", "name": "미국 경제분석국(U.S. Bureau of Economic Analysis, BEA)",
                "url": BEA_PAGE, "temp": False})
    out.append({"what": "세금 일정(해외주식 양도소득세 신고 기간)", "name": "국세청",
                "url": "https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=7708&mi=2307", "temp": False})
    out.append({"what": "세금 일정(연말정산 간소화 서비스 개통 예정일)", "name": "국세청 보도자료(2026-12-16)",
                "url": "https://www.nts.go.kr/nts/na/ntt/selectNttInfo.do?mi=2201&bbsId=1028&nttSn=1356780", "temp": False})
    out.append({"what": "세금 일정(연금계좌 세액공제 납입 기준: 과세기간 1/1~12/31)", "name": "국가법령정보센터 소득세법 제59조의3·제5조",
                "url": "https://www.law.go.kr/법령/소득세법/제59조의3", "temp": False})
    out.append({"what": "미국 실적 시즌 시작일(4분기 첫 대형 은행 실적 발표)", "name": "JPMorgan Chase 투자자 페이지 보도자료(2026-12-18)",
                "url": "https://www.jpmorganchase.com/ir/news/2026/jpmc-to-host-fourth-quarter-and-full-year-2026-earnings-call", "temp": False})
    out.append({"what": "미국 증시 휴장일·조기 폐장", "name": "뉴욕증권거래소(NYSE) Holidays & Trading Hours",
                "url": "https://www.nyse.com/markets/hours-calendars", "temp": False})
    out.append({"what": "국내 증시 휴장일", "name": "한국거래소(KRX) 휴장일",
                "url": "https://open.krx.co.kr/contents/MKD/01/0110/01100305/MKD01100305.jsp", "temp": False})
    out.append({"what": "국내 증시 개장 시간 변경(2027-01-04 개장식)", "name": "한국거래소 KIND 시장안내(2026-12-17)",
                "url": "https://kind.krx.co.kr/external/2026/12/17/000119/20261216003059/99303.htm", "temp": False})
    out.append({"what": "넥스트레이드 프리마켓 미운영(2027-01-04)", "name": "넥스트레이드 공지(2026-12-17)",
                "url": "https://www.nextrade.co.kr/menu/notice/view.do?pageIndex=1&scNttNo=49&scBbsKndCode=notice&scNttCl=general", "temp": False})
    if yahoo:
        out.append({"what": "지수·환율·원자재·VIX·비트코인·관심 종목·업종(헬스케어 ETF)·나스닥100(레버리지 계산)" + (" (미국 국채 금리 포함)" if tsy_err else ""),
                    "name": "Yahoo Finance", "url": "https://finance.yahoo.com/", "temp": True,
                    "note": "임시 출처(비영리 시험용) — 공식·이용허락 출처로 바꾸는 중이에요"})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="시장 지표·경제 일정 수집 -> markets.json")
    ap.add_argument("--out-dir", help="markets.json 을 쓸 폴더 (기본: 저장소 data/)")
    args = ap.parse_args(argv)
    out_path = Path(args.out_dir).resolve() / "markets.json" if args.out_dir else OUT

    records, tsy_err = fetch_markets()
    stocks, stock_fails = fetch_stocks()
    try:
        sectors = fetch_sectors()
    except Exception as e:  # noqa: BLE001
        sectors = {"KRHC": {"id": "KRHC", "error": str(e), "stats": None}}
    try:
        leader = build_leader()
    except Exception as e:  # noqa: BLE001
        leader = {"error": str(e)}
    try:
        leverage = fetch_leverage()
    except Exception as e:  # noqa: BLE001
        leverage = {"error": str(e)}
    try:
        kr_flow = fetch_kr_flow()
    except Exception as e:  # noqa: BLE001
        kr_flow = {"markets": {}, "error": str(e)}
    try:
        policy = fetch_policy()
    except Exception as e:  # noqa: BLE001
        policy = {"fed": None, "fedError": f"기준금리 처리 실패: {e}", "korea": None, "fomc": [], "bok": []}
    try:
        calendar = fetch_calendar()
    except Exception as e:  # noqa: BLE001
        calendar = {"weekStart": None, "events": [], "error": f"일정 처리 실패: {e}", "errors": []}
        print(f"  일정 실패: {e}")

    ok = [r for r in records if not r["error"]]
    out = {
        "generatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "generatedAtIso": datetime.now(KST).isoformat(timespec="seconds"),
        "source": "미국 재무부·FRED·BLS·BEA·연준·한국은행(공식) + Yahoo Finance(임시 출처)",
        "sources": build_sources(records, policy, calendar, tsy_err),
        "groups": GROUP_NAMES,
        "okCount": len(ok),
        "failCount": len(records) - len(ok),
        "markets": records,
        "calendar": calendar,
        "stocks": stocks,
        "stockFails": stock_fails,
        "sectors": sectors,
        "leader": leader,
        "leverage": leverage,
        "krFlow": kr_flow,
        "policy": policy,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".json.tmp")  # 다 쓴 뒤 바꿔치기: 읽는 쪽이 반쯤 쓴 파일을 보지 않게
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out_path)
    print(f"저장: {out_path} (지표 성공 {len(ok)} / 전체 {len(records)}, 일정 {len(calendar['events'])}건)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
