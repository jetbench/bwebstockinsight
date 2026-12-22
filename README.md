# BWebStockInsight

아침 1분, 내가 정한 순서로 보는 주식 시장 대시보드 (지수·환율·금·금리·VIX).

## 화면 구성 (목적별 "판단 + 근거")

대상은 직장 다니며 주식하는 사람. 숫자를 나열하지 않고, 고른 목적에 맞춰 쉬운 말로 결론 → 근거 → 세부 순으로 보여준다.

1. **목적 칩**(저장됨): 1분 요약(기본) · 미국 주식 살까? · 한국 주식 오늘은? · 안전자산(금·달러)
2. **결론 카드**: 쉬운 한 문장 결론과 "그래서?" 한 줄. 1분 요약은 시장 날씨(맑음/구름 조금/비/폭풍, SVG 아이콘), 3줄 요약, 이번 주 꼭 볼 일정을 함께 보여주고, 미국 주식 탭은 100만원 달러 환산을 덧붙인다
3. **신호 카드 4개**: 좋아요/보통이에요/조심해요(색+글자+모양), 쉬운 결론, 큰 숫자, 1년 범위 막대(예: 달러 쌈 ← → 달러 비쌈), "왜?" 근거. 용어 옆 "?"를 누르면 설명이 펼쳐진다(GLOSSARY)
4. **경제 일정**(한국시간): 이번 주·다음 주, 기본은 중요도 높음만 보이고 "중간 포함"으로 넓힌다. 오늘은 강조, 지난 일정은 흐리게, 이벤트마다 "왜 중요?" 한 줄. 다음 FOMC·금통위 날짜도 표시. 받기 실패 시 "일정을 받지 못했어요"
5. **세부 지표**(접힘): 23개 카드(현재값, 전일대비, 1개월 스파크라인, 한 줄 설명). 편집 모드에서 드래그/↑↓ 정렬, 숨기기, 초기화. 신호 카드 순서도 ↑↓로 바꿀 수 있다

판단 규칙과 임계값은 `index.template.html` 의 `RULES` 객체 한 곳에 모여 있다. 용어 설명은 `GLOSSARY`, 일정 설명은 `CAL_WHY`, 카드 설명은 `DESC`.
규칙 기반 자동 판단이며 투자 권유가 아니다.

## 실행

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python scripts/fetch_data.py   # 1년 일봉 + 통계, 경제 일정 -> data/markets.json
python scripts/build.py        # index.template.html + data/markets.json -> dist/index.html
```

Windows 콘솔에서 한글이 깨지면 `set PYTHONIOENCODING=utf-8` 후 실행.

`dist/index.html` 은 데이터가 `<script type="application/json">` 으로 인라인된 단일 파일이다. 외부 요청이 없어 그대로 열거나 claude.ai Artifact로 게시할 수 있다.

## 파일

| 경로 | 역할 |
| --- | --- |
| `scripts/fetch_data.py` | 심볼 목록, 1년 일봉 수집, 이동평균(20/50/60/200일)·52주 고저·고점 대비 낙폭·1년 위치·1주/1개월/3개월 수익률·20일 변동성 계산, 금리차 계산, 경제 일정 수집·번역. 실패 심볼은 `error` 를 채워 남긴다 |
| `data/events_manual.json` | ForexFactory에 없는 일정(FOMC·한국은행 금통위). 공식 일정표에서 확인한 날짜만, `_sources` 에 출처 URL |
| `scripts/build.py` | 템플릿의 `__MARKETS_JSON__` 자리에 JSON을 넣어 `dist/index.html` 생성 |
| `index.template.html` | 화면(HTML/CSS/JS, 외부 라이브러리 없음) |
| `data/markets.json` | 마지막 수집 결과 |

## 참고

- 2년물은 `2YY=F`(CBOT 2년물 수익률 선물)를 쓰고, 실패하면 `^IRX`(13주물)로 대체하고 카드에 표시한다.
- 원/엔은 `JPYKRW=X` 에 100을 곱한 값이다.
- 기준일은 각 거래소 현지 거래일이며, 장중에 수집하면 당일 값이 진행 중 시세일 수 있다.
- 경제 일정은 ForexFactory 주간 JSON(`ff_calendar_thisweek.json`, 다음 주 파일은 있을 때만)을 미국 동부시간에서 KST로 바꿔 쓴다. 미국·유로·일본·중국·영국만, 중요도 높음·중간과 휴일만 남긴다.
- 수동 일정 출처: FOMC는 연준 공식 일정(https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm), 금통위는 한국은행 보도자료 공보 2026-10-25호(2027년 금융통화위원회 정기회의 개최 예정일정).
- 지연된 시세이며 투자 권유가 아니다.
