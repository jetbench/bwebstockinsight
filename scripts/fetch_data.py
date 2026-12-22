"""시장 지표(1년 일봉)와 경제 일정을 받아 data/markets.json 을 만든다.

- 지표: yfinance 1년 일봉 -> 현재값/전일대비 + 이동평균·52주 범위·수익률·변동성 통계,
  스파크라인용 최근 1개월 종가. 실패한 심볼은 error 필드를 채워 남긴다.
- 일정: ForexFactory 주간 일정(JSON, 미국 동부 시각 -> KST) + data/events_manual.json.
  받기 실패 시 calendar.error 를 채우고 나머지는 정상 진행.
"""
from __future__ import annotations

import argparse
import json
import os
import math
import re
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


def compute_stats(vals, is_rate=False):
    """vals: 1년 종가(오래된 것 -> 최근). 금리는 수익률(%) 대신 변화폭(%p)도 같이."""
    cur = vals[-1]
    hi, lo = max(vals), min(vals)
    st = {
        "ma20": _r(_ma(vals, 20)), "ma50": _r(_ma(vals, 50)),
        "ma60": _r(_ma(vals, 60)), "ma200": _r(_ma(vals, 200)),
        "hi52": _r(hi), "lo52": _r(lo),
        "ddFromHigh": _r((cur / hi - 1) * 100 if hi else None, 2),
        "pos1y": _r((cur - lo) / (hi - lo) * 100 if hi != lo else 50.0, 1),
        "ret1w": _r(_ret(vals, 5), 2), "ret1m": _r(_ret(vals, 21), 2), "ret3m": _r(_ret(vals, 63), 2),
        "days": len(vals),
    }
    for n in (20, 50, 60, 200):
        ma = st[f"ma{n}"]
        st[f"vsMa{n}"] = _r((cur / ma - 1) * 100, 2) if ma else None
    all_rets = [(vals[i] / vals[i - 1] - 1) * 100 for i in range(1, len(vals)) if vals[i - 1]]
    st["bigMoves"] = sum(1 for r in all_rets if abs(r) > BIG_MOVE_PCT)
    st["bigMovePct"] = BIG_MOVE_PCT
    rets = [vals[i] / vals[i - 1] - 1 for i in range(max(1, len(vals) - 20), len(vals)) if vals[i - 1]]
    st["vol20"] = _r(statistics.pstdev(rets) * math.sqrt(252) * 100, 2) if len(rets) >= 5 else None
    if is_rate:  # 금리는 bp 변화가 의미 있음
        for key, n in (("chg1w", 5), ("chg1m", 21), ("chg3m", 63)):
            st[key] = _r(cur - vals[-1 - n], 4) if len(vals) > n else None
    return st


def fetch_one(symbol: str, mult: float):
    hist = yf.Ticker(symbol).history(period="1y", interval="1d", auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist:
        raise RuntimeError("빈 데이터")
    closes = hist["Close"].dropna()
    if len(closes) < 2:
        raise RuntimeError(f"종가 {len(closes)}개뿐")
    dates = [d.strftime("%Y-%m-%d") for d in closes.index]
    vals = [round(float(v) * mult, 4) for v in closes.values]
    return dates, vals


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
    if note:
        rec["note"] = note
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
    for id_, cands, name, group, unit, mult in SYMBOLS:
        last_err = None
        for i, sym in enumerate(cands):
            try:
                dates, vals = fetch_one(sym, mult)
                note = f"{cands[0]} 대신 {sym} 사용" if i > 0 else None
                records.append(build_record(id_, sym, name, group, unit, dates, vals, note))
                full[id_] = (dates, vals)
                print(f"  OK   {sym:10s} {name} = {vals[-1]} ({len(vals)}일)")
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{sym}: {e}"
        else:
            records.append(error_record(id_, cands, name, group, unit, last_err))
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
        sp = build_record("SPREAD", f"{by_id['US10Y']['symbol']} - {by_id['US2Y']['symbol']}",
                          "장단기 금리차(10Y-2Y)", "rate", "%p", dates, vals,
                          "계산값" + (" (2년물 대신 13주물 ^IRX)" if by_id["US2Y"]["symbol"] == "^IRX" else ""))
        sp["changePct"] = None
    except Exception as e:  # noqa: BLE001
        sp = error_record("SPREAD", ["^TNX - 2Y"], "장단기 금리차(10Y-2Y)", "rate", "%p", str(e))
    idx = next(i for i, r in enumerate(records) if r["id"] == "US2Y")
    records.insert(idx + 1, sp)
    return records


# ---------------------------------------------------------------- 경제 일정
FF_URLS = [
    "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
    "https://nfs.faireconomy.media/ff_calendar_nextweek.json",  # 없으면(404) 조용히 건너뜀
]
# ForexFactory 통화 코드 -> 표시 국가. 여기에 없는 통화(CAD/AUD/NZD/CHF 등)는 제외.
FF_COUNTRY = {"USD": "미국", "EUR": "유로", "JPY": "일본", "CNY": "중국", "GBP": "영국", "KRW": "한국"}
FF_IMPACT = {"High": "high", "Medium": "medium", "Low": "low", "Holiday": "holiday"}

# 이벤트 이름 한국어 번역(정확히 일치 우선, 이후 접두어 규칙)
TITLE_KO = {
    "CPI": "소비자물가지수(CPI)", "Core CPI": "근원 소비자물가지수(CPI)",
    "PPI": "생산자물가지수(PPI)", "Core PPI": "근원 생산자물가지수(PPI)",
    "Core PCE Price Index": "근원 PCE 물가지수", "PCE Price Index": "PCE 물가지수",
    "Non-Farm Employment Change": "비농업고용", "ADP Non-Farm Employment Change": "ADP 민간고용",
    "Unemployment Rate": "실업률", "Unemployment Claims": "신규 실업수당청구",
    "Average Hourly Earnings": "평균 시간당 임금", "JOLTS Job Openings": "JOLTS 구인건수",
    "Retail Sales": "소매판매", "Core Retail Sales": "근원 소매판매",
    "GDP": "GDP", "Advance GDP": "GDP 속보치", "Prelim GDP": "GDP 잠정치", "Final GDP": "GDP 확정치",
    "GDP Price Index": "GDP 물가지수", "Final GDP Price Index": "GDP 물가지수 확정치",
    "Federal Funds Rate": "FOMC 금리결정", "FOMC Statement": "FOMC 성명",
    "FOMC Press Conference": "FOMC 기자회견", "FOMC Meeting Minutes": "FOMC 의사록",
    "FOMC Economic Projections": "FOMC 경제전망",
    "BOJ Policy Rate": "일본은행 금리결정", "BOJ Press Conference": "일본은행 기자회견",
    "BOJ Gov Ueda Speaks": "우에다 일본은행 총재 발언", "Monetary Policy Statement": "통화정책 성명",
    "Main Refinancing Rate": "ECB 금리결정", "ECB Press Conference": "ECB 기자회견",
    "ECB President Lagarde Speaks": "라가르드 ECB 총재 발언",
    "Official Bank Rate": "영란은행 금리결정",
    "ISM Manufacturing PMI": "ISM 제조업 PMI", "ISM Services PMI": "ISM 서비스업 PMI",
    "Manufacturing PMI": "제조업 PMI", "Services PMI": "서비스업 PMI",
    "Caixin Manufacturing PMI": "차이신 제조업 PMI", "Caixin Services PMI": "차이신 서비스업 PMI",
    "CB Consumer Confidence": "컨퍼런스보드 소비자신뢰지수",
    "UoM Consumer Sentiment": "미시간대 소비자심리", "UoM Inflation Expectations": "미시간대 기대인플레이션",
    "Durable Goods Orders": "내구재 주문", "Core Durable Goods Orders": "근원 내구재 주문",
    "Industrial Production": "산업생산", "Trade Balance": "무역수지",
    "Building Permits": "건축허가", "Housing Starts": "주택착공",
    "Existing Home Sales": "기존주택 판매", "New Home Sales": "신규주택 판매",
    "Pending Home Sales": "주택 매매 계약", "Crude Oil Inventories": "원유 재고",
    "Tokyo Core CPI": "도쿄 근원 소비자물가", "National Core CPI": "일본 근원 소비자물가",
    "Empire State Manufacturing Index": "뉴욕주 제조업지수",
    "Philly Fed Manufacturing Index": "필라델피아 연은 제조업지수",
    "1-y Loan Prime Rate": "1년 대출우대금리(LPR)", "5-y Loan Prime Rate": "5년 대출우대금리(LPR)",
    "Bank Holiday": "휴일", "Christmas Day": "크리스마스 휴일", "Boxing Day": "박싱데이 휴일",
    "New Year's Day": "신정 휴일",
}
TITLE_PREFIX = [
    ("Fed Chair ", "연준 의장 "), ("German ", "독일 "), ("French ", "프랑스 "), ("Italian ", "이탈리아 "),
    ("Spanish ", "스페인 "), ("Flash ", "예비 "), ("Prelim ", "잠정 "), ("Final ", "확정 "),
    ("Revised ", "수정 "), ("Core ", "근원 "),
]
SUFFIX_KO = {"m/m": "지난달 대비", "y/y": "1년 전 대비", "q/q": "지난 분기 대비", "q/y": "1년 전 같은 분기 대비"}


def translate_title(title: str) -> str:
    t = title.strip()
    suffix = ""
    m = re.search(r"\s+([mqy]/[mqy])$", t)
    if m:
        suffix = f" ({SUFFIX_KO.get(m.group(1), m.group(1))})"
        t = t[: m.start()]

    def tr(s):
        if s in TITLE_KO:
            return TITLE_KO[s]
        m2 = re.match(r"(?:Fed Chair|FOMC Member|Fed Governor) (\w+) Speaks$", s)
        if m2:
            return f"연준 {m2.group(1)} 발언"
        for en, ko in TITLE_PREFIX:
            if s.startswith(en) and len(s) > len(en):
                rest = tr(s[len(en):])
                if rest is not None:
                    return ko + rest
        return None

    ko = tr(t)
    return (ko + suffix) if ko else title


KEY_INDICATOR = re.compile(r"\b(CPI|PCE Price Index|Non-Farm Employment Change|GDP)\b")


def is_key_indicator(title: str) -> bool:
    """꼭 볼 지표: 미국 소비자물가(CPI), PCE 물가, 비농업고용, GDP(물가지수 제외). ADP는 제외."""
    if title.startswith("ADP") or "GDP Price Index" in title:
        return False
    return bool(KEY_INDICATOR.search(title))


def _get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (BWebStockInsight)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_ff():
    events, errors, ok = [], [], 0
    for url in FF_URLS:
        try:
            data = _get_json(url)
            ok += 1
        except Exception as e:  # noqa: BLE001
            errors.append(f"{url.rsplit('/', 1)[-1]}: {e}")
            continue
        for x in data:
            country = FF_COUNTRY.get(x.get("country"))
            impact = FF_IMPACT.get(x.get("impact"), "low")
            if not country or impact == "low":
                continue
            dt = datetime.fromisoformat(x["date"]).astimezone(KST)
            # 휴일은 시각이 의미 없는 자리표시값 -> 원래(현지) 날짜의 종일 일정으로
            is_holiday = impact == "holiday"
            events.append({
                "date": x["date"][:10] if is_holiday else dt.strftime("%Y-%m-%d"),
                "time": None if is_holiday else dt.strftime("%H:%M"),
                "country": country, "title": translate_title(x.get("title", "")),
                "titleEn": x.get("title", ""), "impact": impact,
                "forecast": x.get("forecast") or None, "previous": x.get("previous") or None,
                "actual": x.get("actual") or None, "source": "ForexFactory",
                "key": country == "미국" and is_key_indicator(x.get("title", "")),
            })
    return events, errors, ok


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
        out.append({
            "date": d, "time": t, "country": e["country"], "title": e["title"], "titleEn": "",
            "impact": e.get("impact", "high"), "forecast": None, "previous": None, "actual": None,
            "key": bool(e.get("key", False)), "kind": e.get("kind"), "sep": bool(e.get("sep", False)),
            "localDate": e["date"],
            "source": raw.get("_sources", {}).get(e.get("source"), e.get("source", "manual")),
        })
    return out


# ---------------------------------------------------------------- 기준금리 (공식·키 없는 출처)
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


FRED_UA = "BWebStockInsight/1.0 (+https://github.com/jetbench/bwebstockinsight)"  # FRED는 브라우저 흉내 UA를 막는 경우가 있음


def _fred_series(series_id):
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(FRED_CSV.format(series_id), headers={"User-Agent": FRED_UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                text = r.read().decode("utf-8")
            break
        except Exception as e:  # noqa: BLE001
            last = e
    else:
        raise RuntimeError(f"{series_id}: {last}")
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
    cal = {"weekStart": monday.isoformat(), "events": [], "error": None, "ffErrors": []}
    ff, errs, ok = fetch_ff()
    cal["ffErrors"] = errs
    if not ok:
        cal["error"] = "ForexFactory 일정을 받지 못했어요"
    try:
        manual = load_manual()
    except Exception as e:  # noqa: BLE001
        manual = []
        cal["ffErrors"].append(f"events_manual.json: {e}")
    # 수동 일정: 이번 주~다음 주 범위 + 미래 전체(다음 FOMC/금통위 안내용)
    keep = [e for e in manual if date.fromisoformat(e["date"]) >= monday]
    evs = ff + keep
    evs.sort(key=lambda e: (e["date"], e["time"] or "00:00"))
    cal["events"] = evs
    print(f"  일정: FF {len(ff)}건(주간 피드 {ok}개 성공), 수동 {len(keep)}건" +
          (f", 오류 {errs}" if errs else ""))
    return cal


def fetch_stocks():
    out, fails = [], []
    for sym, name, market in STOCKS:
        try:
            dates, vals = fetch_one(sym, 1)
            value, prev = vals[-1], vals[-2]
            out.append({
                "id": sym, "name": name, "market": market, "currency": "USD" if market == "us" else "KRW",
                "value": _r(value), "change": _r(value - prev), "changePct": _r((value / prev - 1) * 100 if prev else None),
                "asOf": dates[-1], "stats": compute_stats(vals),
            })
        except Exception as e:  # noqa: BLE001
            fails.append(f"{sym}: {e}")
    print(f"  관심 종목 후보: {len(out)}/{len(STOCKS)}" + (f", 실패 {fails}" if fails else ""))
    return out, fails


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="시장 지표·경제 일정 수집 -> markets.json")
    ap.add_argument("--out-dir", help="markets.json 을 쓸 폴더 (기본: 저장소 data/)")
    args = ap.parse_args(argv)
    out_path = Path(args.out_dir).resolve() / "markets.json" if args.out_dir else OUT

    records = fetch_markets()
    stocks, stock_fails = fetch_stocks()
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
        calendar = {"weekStart": None, "events": [], "error": f"일정 처리 실패: {e}", "ffErrors": []}
        print(f"  일정 실패: {e}")

    ok = [r for r in records if not r["error"]]
    out = {
        "generatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "generatedAtIso": datetime.now(KST).isoformat(timespec="seconds"),
        "source": "Yahoo Finance (yfinance), ForexFactory",
        "groups": GROUP_NAMES,
        "okCount": len(ok),
        "failCount": len(records) - len(ok),
        "markets": records,
        "calendar": calendar,
        "stocks": stocks,
        "stockFails": stock_fails,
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
