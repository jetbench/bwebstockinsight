# BWebStockInsight

아침 1분, 내가 정한 순서로 보는 주식 시장 대시보드 (지수·환율·금·금리·VIX).

**사이트: https://jetbench.github.io/bwebstockinsight/**

> **시험 운영 중(베타)인 사이트예요.** 숫자와 판단이 틀릴 수 있어요. 규칙 기반 자동 판단이며 투자 권유가 아니고, 투자 판단은 본인 책임이에요. 실시간 시세가 아니니 장중 가격은 증권사 앱에서 확인하세요.

- 갱신(한국시간): 평일 06:40 · 07:50 · 09:20 · 12:40 · 15:40 · 23:40, 토요일 06:40, 일요일 없음 (GitHub Actions 예약 실행이 실측 26~64분 늦게 돌아서 cron 을 약 35분 앞당겨 두었다. 그래도 최대 1시간쯤 어긋날 수 있음)
- 배포: `.github/workflows/refresh.yml` 이 예약 시각·수동 실행(workflow_dispatch)·main push 때 데이터를 새로 받아 빌드하고 GitHub Pages 로 배포한다. 데이터는 커밋하지 않는다.

## 화면 구성 (목적별 "판단 + 근거")

대상은 직장 다니며 주식하는 사람. 숫자를 나열하지 않고, 고른 목적에 맞춰 쉬운 말로 결론 → 근거 → 세부 순으로 보여준다.

1. **목적 칩**(저장됨): 1분 요약(기본) · 미국 주식 살까? · 한국 주식 오늘은? · 안전자산(금·달러)
2. **결론 카드**: 쉬운 한 문장 결론과 "그래서?" 한 줄. 1분 요약은 시장 날씨(맑음/구름 조금/비/폭풍, SVG 아이콘), **"오늘 왜?" 한 줄**, 3줄 요약, 이번 주 꼭 볼 일정을 함께 보여주고, 미국 주식 탭은 100만원 달러 환산을 덧붙인다
3. **신호 카드 4개**: 좋아요/보통이에요/조심해요(색+글자+모양), 쉬운 결론, 큰 숫자, 1년 범위 막대(예: 달러 쌈 ← → 달러 비쌈), "왜?" 근거. 용어 옆 "?"를 누르면 설명이 펼쳐진다(GLOSSARY)
4. **경제 일정**(한국시간): 공식 발표 일정만(BLS CPI·고용보고서·PPI, BEA GDP·PCE, 연준 FOMC, 한국은행 금통위). 예상치는 싣지 않고, 발표된 수치는 BLS 공개 API에서 받은 것만 보여준다. 이번 주·다음 주, 기본은 중요도 높음만 보이고 "중간 포함"(PPI)으로 넓힌다. 오늘은 강조, 지난 일정은 흐리게, 이벤트마다 "왜 중요?" 한 줄. 다음 FOMC·금통위 날짜도 표시. 받기 실패 시 "일정을 받지 못했어요"
5. **세부 지표**(접힘): 23개 카드(현재값, 전일대비, 1개월 스파크라인, 한 줄 설명). 편집 모드에서 드래그/↑↓ 정렬, 숨기기, 초기화. 신호 카드 순서도 ↑↓로 바꿀 수 있다

6. **미국 주식 살까? 탭 추가 패널**: **환전 체크** 한 줄(원/달러가 1년 범위 최저~최고 중 아래부터 몇 % 위치인지 + 높은 편/보통/낮은 편에 맞춘 일반 안내, 기준 `RULES.fxCheck`, 예측·단정 없음), 환율 이익·손해 계산기(달러 산 환율·금액 입력 → 지금 환율 기준 이익/손해, 입력값은 브라우저 저장), 나눠 바꾸기 안내, "원/달러가 하루 1% 넘게 움직인 날은 최근 1년 중 N번"
7. **한국 주식 오늘은? 탭 추가 패널**: 코스피·코스닥 투자자별(개인·외국인·기관) 순매수와 오른/내린 종목 수
8. **경제 일정 "꼭 볼 지표"**: 미국 소비자물가(CPI)·PCE 물가·비농업고용·GDP를 배지와 색 테두리로 강조하고, 1분 요약의 "이번 주 꼭 볼 일정"에서도 먼저 보여준다
9. **관심 종목**(최대 5개, 브라우저 저장): 미국·한국 대형주 30개(`STOCKS`) 중에서 골라 등록. 갱신 시점의 등락, 1년 중 위치, 최근 평균 대비, 최고점 대비를 쉬운 말로 보여준다. 매수·매도 추천, 목표가 같은 문구는 넣지 않는다

- **다크모드 스위치**(상단 전구): 누르면 바로 라이트(불 켜짐)와 다크(불 꺼짐)가 바뀌고 브라우저에 저장된다. 기본은 라이트이며 시스템 설정을 따라가는 자동 모드는 없다. 스위치를 한 번도 누르지 않았으면 뷰어가 루트에 `data-theme="dark"` 를 줄 때 다크로 보인다.

10. **금리 결정(FOMC)**: 1분 요약·미국 주식 탭에 "다음 미국 금리 결정 D-○" 카드(현재 기준금리 범위, 2년 금리로 본 시장 분위기). 발표 7일 전부터 다음 날까지 맨 위에 강조 띠(D-1·당일은 더 강하게, 발표 뒤에는 FRED 금리 변화로 본 결과와 쉬운 의미). 금통위도 같은 방식으로 작게. "금리 결정(FOMC)" 탭에서 미국 기준금리 변경 이력(최근 6번), FOMC 일정(점도표 회의 표시), 한국 기준금리·금통위 일정·한미 금리차, 금리가 주식에 미치는 영향을 보여준다. 출처: 미국 기준금리 FRED `DFEDTARU`/`DFEDTARL`(키 없음, 실패 시 "받지 못함"), 한국 기준금리는 한국은행 '기준금리 추이' 페이지에서 확인한 값을 `data/events_manual.json` 의 `koreaBaseRate` 에 직접 적는다(금통위 후 갱신 필요).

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

## 자동 갱신 (저장소를 건드리지 않음)

갱신 일정(KST)은 `config/refresh_schedule.json` 한 곳에 있고, build 때 화면에 주입된다.

| 시각 | 요일 | 의미 |
| --- | --- | --- |
| 06:40 | 월~토 | 간밤 미국장 마감 반영 (아침 브리핑 핵심). 토요일은 금요일 미국장 마감 반영 |
| 07:50 | 월~금 | 8시 프리마켓(넥스트레이드) 시작 전 최종 점검 |
| 09:20 | 월~금 | 장 시작 후 첫 흐름 반영 |
| 12:40 | 월~금 | 한국장 점심 중간 점검 (수급은 잠정치) |
| 15:40 | 월~금 | 한국장 마감 확정 (애프터마켓 15:40~20:00 거래는 지수에 반영 안 됨) |
| 23:40 | 월~금 | 미국장 개장 직후 + 저녁 경제지표 발표 반영 |

일요일은 갱신하지 않는다. 화면 맨 위 띠에 "○월 ○일(요일) HH:MM 기준 · ○분 전 갱신 · 다음 갱신 HH:MM쯤(최대 1시간 늦을 수 있어요)"을 보여준다. 예약 실행은 슬롯보다 약 35분 일찍 걸어 두었고(`.github/workflows/refresh.yml` 주석에 실측 지연 근거), 슬롯 40분 전(`earlyRunMinutes`)부터 만든 데이터는 그 슬롯 갱신으로 본다. 예외: 06:40 슬롯은 미국장 종가가 다 반영되도록 06:15에, 09:20 슬롯은 장 시작 뒤 첫 흐름이 목적이라 09:10에 걸고, 09:20 슬롯은 09:00 이후 데이터만 그 슬롯 갱신으로 친다(`earlyRunBySlot`). 예정 시각보다 90분(`staleGraceMinutes`) 넘게 새 데이터가 없으면 띠가 주황색으로 바뀌고 "갱신이 늦어지고 있어요"가 뜬다. "?"를 누르면 갱신 주기 안내가 펼쳐진다.

예약 실행용 명령(Windows PowerShell):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\refresh.ps1                 # 기본 %LOCALAPPDATA%\bwebstockinsight\out
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\refresh.ps1 -OutDir D:\bwsi  # 출력 폴더 지정
```

- 저장소의 `.venv` 파이썬으로 `fetch_data.py --out-dir` → `build.py --data --out-dir` 를 실행한다. 출력 폴더에 `markets.json`, `index.html` 을 쓰고 저장소 작업 트리는 바꾸지 않는다. 파일은 임시 파일에 다 쓴 뒤 바꿔치기한다.
- 템플릿과 일정표는 스크립트가 든 저장소의 `index.template.html`, `config/refresh_schedule.json` 을 그대로 쓴다(코드는 그대로, 데이터만 바뀜).
- 성공하면 마지막 줄에 요약 JSON을 출력하고 종료 코드 0으로 끝난다. 예: `{"ok":true,"index":"...\\index.html","generatedAt":"2026-12-22 15:18 KST","markets":{"ok":23,"fail":0,"failed":[]},"events":28,"calendarError":null,"stocks":30,"krFlow":true}`
- 실패하면 0이 아닌 종료 코드로 끝난다: 2는 python 없음, 3은 fetch 실패(지표를 하나도 못 받음), 4는 build 실패, 5는 요약 실패, 1은 그 밖의 오류.

## 파일

| 경로 | 역할 |
| --- | --- |
| `scripts/fetch_data.py` | 심볼 목록, 미국 국채 금리(재무부)·1년 일봉 수집, 이동평균(20/50/60/200일)·52주 고저·고점 대비 낙폭·1년 위치·1주/1개월/3개월 수익률·20일 변동성 계산, 금리차 계산, 공식 경제 일정·BLS 발표 수치, 지표별 출처 목록(`sources`). 실패 심볼은 `error` 를 채워 남긴다 |
| `data/events_manual.json` | 공식 일정표에서 옮긴 일정(BLS CPI·고용·PPI, FOMC, 한국은행 금통위)과 한국 기준금리. `_sources` 에 출처 URL. BLS 일정은 매년 말 다음 해 것을 옮겨야 한다 |
| `data/SOURCES.md` | 출처별 이용 조건(상업적 이용 가능 여부, 출처 표시 문구, 약관 URL, 확인일), 2단계 키 발급 링크, 유료 공급사 비교 |
| `scripts/refresh.ps1` | 자동 갱신용. 저장소 밖 폴더에 fetch → build, 마지막 줄 요약 JSON |
| `config/refresh_schedule.json` | 갱신 시각·의미·지연 경고 기준(단일 출처) |
| `scripts/build.py` | 템플릿의 `__MARKETS_JSON__` 자리에 JSON을 넣어 `dist/index.html` 생성 |
| `index.template.html` | 화면(HTML/CSS/JS, 외부 라이브러리 없음) |
| `data/markets.json` | 마지막 수집 결과 |

## 참고

- 미국 국채 10년·2년 금리와 금리차는 미국 재무부 Daily Treasury Par Yield Curve CSV(공식, 키 없음)를 쓴다. 재무부 자료를 못 받으면 Yahoo(`^TNX`, `2YY=F`→`^IRX`)로 대신하고 카드에 "임시 출처"로 표시한다.
- Yahoo Finance 로 받는 지표(지수·환율·원자재·VIX·비트코인·관심 종목)는 공식 출처로 바꾸기 전 **임시 출처(비영리 시험용)** 이고, 화면 카드와 하단 출처 목록에 그렇게 표시한다. 자세한 이용 조건과 교체 계획은 `data/SOURCES.md`.
- 원/엔은 `JPYKRW=X` 에 100을 곱한 값이다.
- 기준일은 각 거래소 현지 거래일이며, 장중에 수집하면 당일 값이 진행 중 시세일 수 있다.
- 경제 일정은 공식 출처만 쓴다(ForexFactory 는 1단계에서 뺐다). BEA 발표일 JSON(`apps.bea.gov/API/signup/release_dates.json`, 자동)과 `events_manual.json`(BLS·FOMC·금통위)을 KST로 바꿔 쓴다. 그래서 유럽·일본·중국 지표와 휴일은 지금 나오지 않는다. BLS 발표 수치는 공개 API v1(키 없음)로 실행마다 1번 받는다.
- "오늘 왜?" 한 줄: 코스피·나스닥·S&P500 중 1% 넘게 움직인 지수 하나를 고르고, 같은 시점에 같은 방향으로 크게 움직인 지표(미국 반도체·원화·일본·중국 증시, 미국 금리·VIX·유가)를 원인 후보로 꼽아 "~영향일 수 있어요"로만 말한다. 뉴스는 쓰지 않는다. 기준은 `RULES.why`.
- 수동 일정 출처: FOMC는 연준 공식 일정(https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm), 금통위는 한국은행 보도자료 공보 2026-10-25호(2027년 금융통화위원회 정기회의 개최 예정일정).
- 투자자별 순매수·오른/내린 종목 수는 네이버 증권 모바일 API(`m.stock.naver.com/api/index/{KOSPI|KOSDAQ}/integration`)를 쓴다. 키는 필요 없지만 공개 문서가 없는 비공식 엔드포인트라 예고 없이 바뀌거나 막힐 수 있고, 이용약관상 자동 수집이 제한될 수 있다. 공개 사이트에서는 끈다: `scripts/fetch_data.py` 의 `KR_FLOW_ENABLED = False`(기본값)이면 화면에 "준비 중"으로 나온다. 개인용으로만 켤 것. 단위는 억원, 장중 수집값은 잠정치.
- 지연된 시세이며 투자 권유가 아니다.
