# 데이터 출처와 이용 조건

공개·비영리 시험 운영 중이고, 나중에 수익화할 수 있다는 전제로 정리했다.
**"가능"은 약관·정책 문구를 직접 읽고 확인한 것만** 적었다. 확인하지 못했거나 조건이 붙는 것은 그대로 적었다.
확인일은 모두 2026-12-22이다. 화면 하단에는 `markets.json` 의 `sources` 목록으로 지표별 출처를 표시한다(fetch_data.py `build_sources`).

## 요약표

| 지표 | 출처 | 키 | 비영리 이용 | 상업적 이용 | 출처 표시 문구 | 상태 |
|---|---|---|---|---|---|---|
| 미국 국채 금리 10년·2년, 장단기 금리차 | 미국 재무부 Daily Treasury Par Yield Curve CSV | 없음 | 가능 | 가능(법률 근거, 아래 참고) | 미국 재무부(U.S. Department of the Treasury) | **1단계 적용** |
| 미국 기준금리 목표 범위 | FRED (St. Louis Fed) DFEDTARU·DFEDTARL | 없음 | 가능 | **불가**(FRED 사전 서면 허락 필요) → 수익화 전 연준 이사회 원자료로 교체 | FRED, Federal Reserve Bank of St. Louis + 원자료 연준 이사회 | **1단계 적용**(비영리 한정) |
| CPI·고용·PPI 발표일 | BLS 공식 발표 일정(수동 입력) | 없음 | 가능 | 가능 | 미국 노동통계국(BLS) | **1단계 적용** |
| CPI·고용·PPI 발표 수치 | BLS 공개 API v1 | 없음 | 가능 | 가능(API 이용 조건 지킴) | BLS + 받은 시각 + 아래 면책 문구 | **1단계 적용** |
| GDP·PCE 발표일 | BEA 발표일 JSON(자동) | 없음 | 가능 | 가능 | Source: U.S. Bureau of Economic Analysis | **1단계 적용** |
| GDP·PCE 발표 수치 | BEA API | **필요** | — | — | — | 미적용(키 필요, 지금은 일정만) |
| 미국 증시 휴장일·조기 폐장 | NYSE 공식 Holidays & Trading Hours(수동 입력) | 없음 | 가능(사실 정보, 출처 표시) | 확인 필요(아래 참고) | 뉴욕증권거래소(NYSE) | **적용**(2027) |
| 국내 증시 휴장일 | 한국거래소 KRX 정보데이터시스템 휴장일(수동 입력) | 없음 | 가능(사실 정보, 출처 표시) | 확인 필요(아래 참고) | 한국거래소(KRX) | **적용**(2027) |
| 한국장 시간이 평소와 다른 날 | 한국거래소 KIND 시장안내 공시 + 넥스트레이드 공지(수동 입력) | 없음 | 가능(사실 정보, 출처 표시) | 확인 필요 | 한국거래소(KRX)·넥스트레이드 | **적용**(2027-01-04) |
| FOMC 일정 | 연준 이사회 FOMC 일정표(수동 입력) | 없음 | 가능 | 가능 | 연준 이사회(Federal Reserve Board) | 적용 |
| 한국 기준금리·금통위 일정 | 한국은행 기준금리 추이·보도자료(수동 입력) | 없음 | 가능(출처 표시) | 조건부(아래 참고) | 한국은행 | 적용(수동) |
| 원/달러 등 환율 | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처** → 2단계 ECOS |
| 코스피·코스닥 | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처** → 2단계 금융위원회 지수시세정보 |
| 한국 관심 종목 | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처** → 2단계 금융위원회 주식시세정보 |
| 업종: KRX 헬스케어(바이오, ETF 143860.KS 가격으로 대신) | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처** → 2단계 금융위원회 지수시세정보 |
| WTI | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처** → 2단계 EIA |
| 미국 지수·VIX·금·은·구리·달러인덱스·비트코인·아시아 지수·반도체 지수·미국 관심 종목·나스닥100(^NDX, 레버리지 주의 체크 계산에만) | Yahoo Finance | 없음 | 조건부 | **불가** | Yahoo Finance | **임시 출처(비영리 시험용)** → 3단계 유료 공급사 검토 |
| (참고) 원/달러 FRED DEXKOUS | FRED | 없음 | 가능 | 불가(FRED 약관) | — | 미적용: 주 1회 갱신이라 며칠씩 늦음(2026-12-22 확인 시 최신 2026-12-18). 보조로도 부적합 |
| (삭제) 경제 일정 | ForexFactory 주간 JSON | 없음 | — | — | — | **1단계에서 삭제**(비공식, 예상치 포함) |
| (꺼 둠) 한국 투자자별 수급 | 네이버 증권 모바일 API(비공식) | 없음 | — | — | — | 공개 사이트에서 꺼 둠(`KR_FLOW_ENABLED = False`) |

"임시 출처"로 표시하는 지표는 화면 카드와 하단 출처 목록에 `임시 출처` 꼬리표가 붙는다(`markets[].src == "yahoo"`).

## 2027 경제 일정 점검 (2026-12-30)

연말 점검으로 2027년 1월 이후 일정이 다 들어 있는지 확인했다. 공식 출처만 썼고, 못 구한 기간은 화면에 "일정 확인 중"으로 나온다(`events_manual.json` 의 `coverage`, BEA 는 공식 JSON 의 마지막 날짜).

| 일정 | 출처 URL | 확인일 | 결과 |
| --- | --- | --- | --- |
| BLS CPI·고용보고서·PPI | https://www.bls.gov/schedule/news_release/cpi.htm · https://www.bls.gov/schedule/news_release/empsit.htm · https://www.bls.gov/schedule/news_release/ppi.htm | 2026-12-22 (2026-12-30 재확인 시도: bls.gov 403, web.archive.org 429로 못 읽음) | 2027년 1~12월 각 12건 모두 있음. 2028년 1월 이후 발표(2027년 12월분)는 아직 못 넣음 → 2028-01-01부터 "일정 확인 중" |
| BEA GDP·PCE | https://apps.bea.gov/API/signup/release_dates.json | 2026-12-30 | 2027-01-28 ~ 2027-12-22 GDP·PCE 각 12건 자동 수신. 그 뒤는 "일정 확인 중" |
| FOMC | https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (Last Update: December 09, 2026) | 2026-12-30 | 2027년 8회 모두 있음. **보충: 2028-01-25~26 회의(1/26 14:00 ET 발표, 한국시간 1/27 04:00)** — 페이지의 "A two-day meeting is scheduled for January 25-26, 2028." 그 뒤는 "일정 확인 중" |
| 한국은행 금통위 | https://www.bok.or.kr/portal/bbs/B0000502/view.do?menuNo=201265&nttId=11066075 (공보 2026-10-25호) | 2026-12-22 | 2027년 통화정책방향 결정회의 8회 모두 있음. 2028년 일정은 아직 미발표 → 2028-01-01부터 "일정 확인 중" |

## 증시 휴장일 (2026-12-30)

12/30 회의 결정으로 NYSE·KRX 공식 휴장일(2027년 전체, 조기 폐장 시각 포함)을 넣었다. 경제 일정 탭에는 회색 줄(`impact: "holiday"`)로, 1분 요약에는 맨 위 "휴장 안내" 한 줄로 나온다(예: "오늘 밤 미국장은 쉬어요", "내일 국내장 휴장", "간밤 미국장은 쉬었어요"). 2028-01-01부터는 "휴장일 확인 중"으로 나온다(`coverage.nyse`·`coverage.krx`).

| 거래소 | 출처 URL | 확인일 | 넣은 날짜 |
| --- | --- | --- | --- |
| NYSE | https://www.nyse.com/markets/hours-calendars ("Holidays & Trading Hours") | 2026-12-30 | 휴장 10일(현지 날짜): 1/1 새해 첫날, 1/18 마틴 루서 킹 데이, 2/15 대통령의 날, 3/26 성금요일, 5/31 메모리얼 데이, 6/18 준틴스(대체), 7/5 독립기념일(대체), 9/6 노동절, 11/25 추수감사절, 12/24 크리스마스(대체). **조기 폐장** 11/26(금) 오후 1:00 ET(옵션 1:15) = 한국시간 11/27 03:00. 페이지 각주: 2028-01-01(토) 새해 첫날은 휴장 대체 없음 |
| KRX | https://open.krx.co.kr/contents/MKD/01/0110/01100305/MKD01100305.jsp (KRX 정보데이터시스템 "휴장일", 한국거래소 탭, 2027년 조회) | 2026-12-30 | 2026-12-31 연말휴장일 + 2027년 16일: 1/1 신정, 2/8 설날, 2/9 설날(대체), 3/1 삼일절, 5/3 노동절(대체), 5/5 어린이날, 5/13 석가탄신일, 7/19 제헌절(대체), 8/16 광복절(대체), 9/14~16 추석, 10/4 개천절(대체), 10/11 한글날(대체), 12/27 성탄절(대체), 12/31 연말휴장일 |

- 미국 휴장일 D(현지)는 한국시간 D 밤~D+1 새벽에 미국장이 없다는 뜻이라 경제 일정에도 D 날짜에 둔다.
- KRX 의 개장·마감 시각 변경(새해 첫 거래일 10시 개장, 수능일 등)은 위 휴장일 조회에 없다 → 아래 "한국장 시간이 평소와 다른 날"에 따로 넣는다.
- 이용 조건: 휴장일은 날짜라는 사실 정보이고 출처를 표시한다. NYSE(ICE) 사이트 약관과 KRX 정보데이터시스템 이용 조건의 상업적 이용 문구는 이번에 확인하지 않았다 → 수익화 전 확인. KRX 페이지의 "무단 가공·배포 금지" 문구는 KRX-Eurex 연계시장 일정에 대한 것이고 휴장일 표에는 해당하지 않는다.
- 매년 말 다음 해 휴장일을 다시 옮기고 `coverage` 를 고친다.

## 세금 일정 (2026-12-31)

12/31 0시 회의 결정(12/31 04시 회의에서 직장인 절세 일정 2개 추가). 경제 일정에 `세금` 꼬리표(`impact: "tax"`)로 넣는다. 문구는 일정 안내만 하고 절세 권유·세무 조언은 쓰지 않는다.

| 일정 | 출처 URL | 확인일 | 결과 |
| --- | --- | --- | --- |
| 해외주식 양도소득세 확정신고 기간(2026년 거래분) | https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=7708&mi=2307 (국세청 "양도소득세 법정 신고기한") · 기본공제 250만원: https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=7707 | 2026-12-31 | **넣음** 2027-05-01 시작, 2027-05-31(월) 마지막 날. 페이지 문구: 주식 확정신고 "양도일이 속하는 연도의 다음연도 5.1 ~ 5.31일까지 (국외주식, 파생상품 포함)", 기한이 토·일·공휴일·근로자의 날이면 다음 날 → 2027-05-31은 월요일이라 그대로 |
| 연말정산 간소화 서비스 개통 예정일(2026년 귀속, 국세청 홈택스) | https://www.nts.go.kr/nts/na/ntt/selectNttInfo.do?mi=2201&bbsId=1028&nttSn=1356780 (국세청 보도자료 2026-12-16 "연말정산 꼼꼼하게 챙겨서 혜택으로 돌려받으세요.") | 2026-12-31 | **넣음** 2027-01-15(금). 본문 "연말정산 간소화 서비스는 ’27.1.15.(금) 개통할 예정이다." · 참고3 주요 일정 "1.15. 연말정산 간소화 서비스 개통". '예정'이라 화면 문구도 "열릴 예정이에요". 1월 별도 보도참고자료가 나오면 다시 확인 |
| 연금계좌(연금저축·IRP) 세액공제 납입 마감(그해 12/31) | https://www.law.go.kr/법령/소득세법/제59조의3 (소득세법 제59조의3 연금계좌세액공제) · https://www.law.go.kr/법령/소득세법/제5조 (제5조 과세기간) | 2026-12-31 | **넣음** 2027-12-31 한 줄. 제59조의3: 납입액의 일정 비율을 "해당 과세기간의 종합소득산출세액에서 공제한다", 전환금액은 "납입한 날이 속하는 과세기간의 연금계좌 납입액에 포함한다". 제5조: "소득세의 과세기간은 1월 1일부터 12월 31일까지 1년으로 한다." 문구는 날짜 사실만(금액 한도·공제율·상품 언급 없음). |
| 연말 "올해 손익에 들어가는 마지막 매도일"(미국 T+1·한국 T+2 결제일 기준) | 국세청·국세법령정보시스템·한국거래소에서 찾음 | 2026-12-31 | **넣지 않음.** 일반 원칙(소득세법 시행령 제162조: 양도시기는 대금 청산일)만 확인했고, 해외주식 양도시기를 결제일로 본다는 국세청 해석·안내나 거래소 기준 문서는 찾지 못했다. 국세청 「해외주식과 세금」 책자에는 원화 환산에 "매수, 매도 결제일의 기준환율"을 쓴다는 서식 문구만 있다. 증권사 일반 안내는 쓰지 않기로 해서 보류 |

## 미국 실적 시즌 시작 (2026-12-31)

12/31 18시 회의 결정. 경제 일정에 `실적` 꼬리표(`impact: "earnings"`, 일반 일정: FOMC·CPI 같은 `높음`보다 아래, "중간 포함" 없이도 보임)로 1건 넣는다. 화면 문구에는 회사 이름을 쓰지 않고("대형 은행부터"), 회사 이름은 출처 링크 이름에만 쓴다. 매수·매도 권유 문구 없음. 제3자 실적 캘린더 사이트는 출처로 쓰지 않는다.

| 일정 | 출처 URL | 확인일 | 결과 |
| --- | --- | --- | --- |
| 미국 4분기 실적 시즌 시작(첫 대형 은행 실적 발표) | https://www.jpmorganchase.com/ir/news/2026/jpmc-to-host-fourth-quarter-and-full-year-2026-earnings-call (JPMorgan Chase 투자자 페이지 보도자료 2026-12-18 "JPMorganChase to Host Fourth-Quarter and Full-Year 2026 Earnings Call") · https://www.jpmorganchase.com/ir (Events & Presentations "JPMorganChase Fourth-Quarter 2026 Earnings Conference Call — Jan 14, 2027 at 8:30 AM ET") | 2026-12-31 | **넣음** 2027-01-14(목) 07:00 ET = 한국 21:00(겨울 EST, UTC-5). 본문 "on Thursday, January 14, 2027 at 8:30 a.m. (ET)", "The results are scheduled to be released at approximately 7:00 a.m. (ET)." → 화면 "한국 시간 1/14(목) 밤 9시경 첫 발표" |

## CES 2027 (2027-01-01)

1/1 22시 회의 결정. 경제 일정에 `중간` 중요도 + `행사` 꼬리표(`impact: "medium"`, `kind: "expo"`)로 1건 넣는다. "중간 포함"을 켰을 때만 보이고, 주말 '이번 주 한 장'의 다음 주 큰 일정(중요도 높음만)에는 들어가지 않는다. 화면 문구에 회사·종목 이름 없음, 매수·매도 권유 문구 없음. 주최 측(CTA) 공식 사이트만 출처로 쓴다.

| 일정 | 출처 URL | 확인일 | 결과 |
| --- | --- | --- | --- |
| CES 2027(세계 가전·IT 전시회, 라스베이거스) | https://www.ces.tech/plan-your-visit/dates-and-hours/ (CTA 공식 'Dates and Hours') · https://www.ces.tech/about-ces/about-ces/ (About CES "CES 2027: Jan. 6-9, 2027") · https://www.ces.tech/ ("January 6-9", "Las Vegas, NV") | 2027-01-01 | **넣음** 전시 2027-01-06(수) 10:00 ~ 01-09(토) 16:00 라스베이거스 현지(PST, UTC-8) = 한국 1/7(목) 03:00 ~ 1/10(일) 09:00. 미디어 데이 1/4~1/5("Media Only")는 따로 싣지 않음. 화면 "한국 시간 1/7(목) 새벽 ~ 1/10(일)", 1/7 03:00 줄에 표시. 회의에서 받은 날짜와 같음 |

## 출처별 근거

### 미국 재무부 — Daily Treasury Par Yield Curve Rates
- 데이터: `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{연도}/all?type=daily_treasury_yield_curve&field_tdr_date_value={연도}&page&_format=csv` (올해+작년, "2 Yr"·"10 Yr" 열)
- 화면용 링크: https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_par_yield_curve
- 확인한 문서:
  - https://www.usa.gov/government-copyright: 미국 정부 저작물(17 U.S.C. §105)은 미국 안에서 저작권 보호를 받지 않는다.
  - https://home.treasury.gov/subfooter/site-policies-and-notices, https://home.treasury.gov/subfooter/privacy-policy: 둘 다 읽었지만 **재무부 사이트에는 데이터 재사용 조건 문구가 따로 없다.**
- 판단: 상업적 이용은 정부 저작물 원칙(법률)에 따라 "가능"으로 본다. 재무부가 직접 밝힌 문구는 아니다. 재무부 이름·문장(紋章)을 보증처럼 쓰지 않는다.
- 실패하면: Yahoo(^TNX, 2YY=F→^IRX)로 대신하고 그 카드에 "재무부 자료를 못 받아 임시로 대신"과 `임시 출처`를 표시한다.

### FRED — DFEDTARU·DFEDTARL (미국 기준금리 목표 범위)
- 약관: https://fred.stlouisfed.org/legal/
- 확인한 문구:
  - "FRED provides data and data services to the public for non-commercial, educational, and personal uses"
  - "Except as expressly authorized in the FRED® Terms of Service, use the FRED® Services for any commercial use without the prior written consent of the Bank" (금지 사항)
  - "please cite the source of the data and note that it was accessed via FRED"
- 판단: 비영리 시험 운영에서는 "가능"이다. 상업적 이용은 "불가"이고 St. Louis Fed의 사전 서면 허락이 있어야 한다. 원자료는 연준 이사회 자료(공공 영역)다. 그래서 수익화 전에 연준 이사회 발표 자료(federalreserve.gov, 아래 정책 참고)로 직접 받도록 바꿔야 한다.
- 표시: "FRED, Federal Reserve Bank of St. Louis (원자료: 연준 이사회)"

### 연준 이사회 — FOMC 일정
- 일정: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
- 정책: https://www.federalreserve.gov/disclaimer.htm
- 확인한 문구:
  - "Unless otherwise indicated, information on Board's website is in the public domain and may be copied and distributed without permission. Please cite to the Board as the source of the information."
  - 이사회 문장·로고는 쓰지 않는다. "Federal Reserve" 이름을 연준 소속처럼 보이게 쓰지 않는다(18 U.S.C. §709).
- 판단: 상업적 이용 가능, 출처 표시.

### BLS — 발표 일정(CPI·고용보고서·PPI)과 발표 수치
- 일정 페이지:
  - https://www.bls.gov/schedule/news_release/cpi.htm
  - https://www.bls.gov/schedule/news_release/empsit.htm
  - https://www.bls.gov/schedule/news_release/ppi.htm
- bls.gov 는 스크립트 접근을 막는다(403). 그래서 web.archive.org 의 2026-12-18~20 저장본으로 공식 표를 읽고 2026-12~2027-12 날짜를 `events_manual.json` 에 넣었다. 매년 말 다음 해 일정을 다시 옮겨야 한다.
- 저작권: https://www.bls.gov/opub/copyright-information.htm (보관본으로 확인)
  - "everything that we publish ... is in the public domain ... we do ask that you cite the Bureau of Labor Statistics as the source."
- API 이용 조건: https://www.bls.gov/developers/termsOfService.htm (보관본으로 확인)
  - API로 받은 자료는 받은 날짜(시각)를 밝힌다.
  - "BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov." 문구를 분명히 표시한다. 화면 하단에 그대로 넣었다.
  - BLS 로고는 쓰지 않는다. 내용을 바꾸거나 잘못 전하면서 BLS를 출처로 내세우지 않는다.
- 발표 수치: API v1(키 없음, 하루 25회)을 실행마다 1번 부른다(시리즈 5개 묶음). 지금 일정으로 하루 최대 7번이다.
  - CPI: 계절조정 CUSR0000SA0으로 지난달 대비, 원계열 CUUR0000SA0으로 1년 전 대비.
  - 고용: CES0000000001 일자리 증감(현재 수정치 기준), 실업률 LNS14000000.
  - PPI: 최종수요 WPSFD4 지난달 대비.
- 판단: 상업적 이용 가능, 출처·면책 문구 표시. **예상치(컨센서스)는 싣지 않는다.**

### BEA — GDP·PCE 발표일
- 데이터: https://apps.bea.gov/API/signup/release_dates.json (키 없음). "Gross Domestic Product", "Personal Income and Outlays" 를 쓴다.
- 정책: https://www.bea.gov/help/faq/145
  - "Unless stated otherwise, the information posted on the BEA web site is in the public domain and may be used or reproduced without specific permission. A citation such as "Source: U.S. Bureau of Economic Analysis" would be appreciated."
  - BEA 로고는 링크 식별용 말고는 쓰지 않는다.
- 판단: 상업적 이용 가능. 발표 수치는 BEA API 키가 필요해서 지금은 일정만 쓴다.

### 한국은행 — 기준금리·금통위 일정
- 기준금리 추이: https://www.bok.or.kr/portal/singl/baseRate/list.do?dataSeCd=01&menuNo=200643
- 2027 금통위 일정: 보도자료 공보 2026-10-25호, `events_manual.json` `_sources.bok` 참고.
- 저작권보호방침: https://www.bok.or.kr/portal/main/contents.do?menuNo=200228
  - 「공공데이터법」 제19조에 따라 공표한 제공대상 공공데이터는 별도 절차 없이 자유롭게 이용할 수 있다.
  - 목록에 없는 정보는 직접 링크만 된다. 그 밖의 방식은 사전 협의·승인이 필요하다.
  - 이용할 때는 출처가 한국은행임을 반드시 밝힌다. 수정·가공하면 그 사실도 밝힌다.
- 판단: 출처를 표시하면 비영리 이용은 가능하다. 기준금리 하나와 회의 날짜는 사실 정보라 위험이 낮다. 다만 홈페이지 게시 정보가 "제공대상 공공데이터 목록"에 들어 있는지는 확인하지 못했다. 그래서 상업적 이용은 **조건부**로 둔다. 2단계 ECOS(공공데이터 제공 API)로 바꾸면 해결된다.

### Yahoo Finance (yfinance) — 임시 출처
- 약관: https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html
- 확인한 문구:
  - "Unless otherwise expressly stated, you may not access or reuse the Services, or any portion thereof, for any commercial purpose."
  - "Unless you have explicit written permission, you must not reproduce, modify, rent, lease, sell, trade, distribute, transmit, broadcast ... or exploit for any commercial purpose"
  - 정해진 인터페이스 말고 다른 방법으로 접근하지 않는다. yfinance 는 비공식 라이브러리다.
- 판단: 상업적 이용 **불가**. 비영리 공개 표시도 약관상 분명히 허용된 것이 아니어서 "조건부"로 둔다. 화면에 "임시 출처(비영리 시험용)"를 표시하고, 수익화 전에 모두 바꾼다.

## 2단계(키 발급 후) — 아직 하지 않음

주인이 키 등록을 미뤄서 코드는 손대지 않았다. 키는 GitHub Actions Secrets 에서만 읽는다(`DATA_GO_KR_KEY`, `ECOS_KEY`, `EIA_KEY`). 키 값은 코드·로그·커밋에 남기지 않는다.

| 키 | 용도 | 발급 링크 | 이용 조건(확인한 것) |
|---|---|---|---|
| `DATA_GO_KR_KEY` | 코스피·코스닥(전 거래일 종가 기준), 한국 관심 종목 | 지수시세정보 https://www.data.go.kr/data/15094807/openapi.do · 주식시세정보 https://www.data.go.kr/data/15094808/openapi.do (로그인 후 "활용신청") | 두 API 페이지 모두 "이용허락범위: 공공저작물 : 출처표시 (제 1유형)". 제1유형은 출처 표시 시 상업적 이용 가능. 검색 요약에는 "제4유형"이라는 말이 있었으나 페이지를 직접 열어 보니 제1유형이었다 |
| `ECOS_KEY` | 원/달러·원/엔·원/유로, 한국 기준금리 | https://ecos.bok.or.kr/api/#/AuthKeyApply | 2단계 때 약관 확인 |
| `EIA_KEY` | WTI 원유 가격 | https://www.eia.gov/opendata/register.php | 2단계 때 약관 확인 |

## 3단계 — 유료 데이터 공급사 비교(미국 지수·VIX·원자재·비트코인·아시아 지수·미국 종목 대체용)

공식 가격표를 직접 열지 못한 값은 "확인 필요"로 남겼다. 계약 전 영업 문의로 확정해야 한다.

| 공급사 | 공개 웹사이트 표시(Display) | 재배포 | 가격 | 지연 | 근거·메모 |
|---|---|---|---|---|---|
| Twelve Data | Business 요금제(Venture·Enterprise·Enterprise+)는 "showing the data to ... users of your app or website or the public" 허용(거래소 라이선스 조건 따름). 개인 요금제는 불가 | 중개·재판매·고객 접근은 별도 추가 계약(Add-on) | Venture 월 $149(연간 결제 시 월 $124)~월 $499, Enterprise 월 $1,099부터(공식 가격표). 거래소 추가 계약 가격은 확인 필요 | 미국 주식·외환·암호화폐 실시간, 유럽 일부 15분 지연 등 거래소별 | https://twelvedata.com/pricing-business (직접 확인). 미국 밖 거래소 상업 이용 조건, 공개 표시 때 출처 표시 의무는 검색 요약으로만 봤으니 계약 전 확인 |
| Financial Modeling Prep (FMP) | 공식 가격표에 "Displaying or redistributing data sourced from FMP requires a specific Data Display and Licensing Agreement"(직접 확인). Enterprise 요금제가 "data display and redistribution" 용도 | 같은 계약 안에서 | 표시 계약 가격은 공식 페이지에 없음 → 영업 문의. 제3자 비교 사이트의 "월 $333부터"는 미확인 | 요금제별 | https://site.financialmodelingprep.com/pricing-plans?planType=commercial, https://site.financialmodelingprep.com/insights/platform/can-you-use-fmp-data-in-a-public-app-website-or-client-dashboard. 개인 요금제(월 $22~149, 제3자 정리)는 표시 불가 |
| 코스콤(KRX 시장정보) | KRX 외부제공 권한 중 "웹사이트" 옵션(웹·앱으로 일반 대중에게 체결가 제공) | 정보이용계약 필요 | 이용료 확인 필요(코스콤 시장데이터 문의) | 실시간/지연 선택 | https://data.krx.co.kr/inc/datasale/Market%20Data%20Product%20Brochure.pdf. 한국 시세를 실시간이나 장중으로 보여주려면 필요하다. 전 거래일 종가는 2단계 공공데이터(제1유형)로 충분하다 |

권장 순서는 이렇다.
1. 수익화 전 2단계 공공데이터·ECOS·EIA로 한국 지수·종목·환율·유가를 바꾼다.
2. FRED를 연준 이사회 원자료로 바꾼다.
3. 남은 미국 지수·VIX·원자재·비트코인은 Twelve Data Business와 FMP 표시 계약 중 견적을 비교해 하나로 정한다. VIX(Cboe)·지수(S&P 등)는 지수 회사 라이선스가 따로 붙을 수 있으니 견적 때 꼭 물어본다.

## 한국장 시간이 평소와 다른 날 (2026-12-31)

12/31 회의 결정. `data/events_manual.json` 의 `krxSpecialHours`(날짜·개장·마감·넥스트레이드 프리마켓 여부·쉬운 설명·공식 출처 URL). 경제 일정에는 `시간 변경` 회색 줄(`impact: "hours"`, 출처 링크), 1분 요약에는 직전 평일 저녁 18시(주말·휴일은 종일)부터 그날 장 마감까지 맨 위 "장 시간 안내" 한 줄. 공식 기관 페이지에서 확인한 날만 넣는다(언론 기사만으로는 넣지 않음).

| 날짜 | 공식 출처 | 확인일 | 내용 |
|---|---|---|---|
| 2027-01-04(월) | 한국거래소 KIND 기타시장안내(2026-12-17) https://kind.krx.co.kr/external/2026/12/17/000119/20261216003059/99303.htm | 2026-12-31 | 증시 개장식에 따른 매매거래시간 임시변경: 정규장 10:00~15:30(개장시각만 1시간 연기), 장개시전 시간외시장 1시간 순연(종가 09:30~09:40, 대량·바스켓 09:00~10:00), 장종료후 시간외시장은 현행과 동일 |
| 2027-01-04(월) | 넥스트레이드 공지(2026-12-17) https://www.nextrade.co.kr/menu/notice/view.do?pageIndex=1&scNttNo=49&scBbsKndCode=notice&scNttCl=general | 2026-12-31 | 프리마켓 운영하지 않음, 메인마켓·대량·바스켓매매시장 10:00:30 시작, 종료시각은 현행과 같음 |

- 2027년 수능일(2028학년도) 개장 지연: 2026-12-31 현재 한국거래소 발표 없음 → 발표 후 같은 형식으로 추가.

## 국내 상장 미국 ETF 가격 주의 한 줄 (2027-01-02)

2027-01-02 22시 회의 결정. 새 데이터 없이 이미 있는 NYSE 공식 휴장일(`nyse_holiday`)만 쓴다. 한국 거래일인데 한국 시간 전날 밤(미국 현지 전날)이 NYSE 휴장이면 1분 요약·미국 주식·한국 주식 탭 맨 위에 `RULES.etfGap.showFrom`(06:00)부터 그날 한국 정규장 마감(평소 15:30, `krxSpecialHours` 면 그 마감)까지 "ETF 가격 주의" 한 줄. 용어 설명 `GLOSSARY.etfGap`(괴리율). 특정 ETF·종목 이름, 사라/팔아라 문구 없음.

| 내용 | 출처 |
|---|---|
| 한국 낮엔 미국 시장이 닫혀 있어 국내 상장 해외 ETF 괴리율이 커지기 쉽고, 미국 휴장 다음 날·장 시작 직후(LP 호가 전)에 왜곡이 잦다 | 뉴시스 https://www.newsis.com/view/NISX20260609_0003661923 · 미래에셋 TIGER ETF 인사이트 https://investments.miraeasset.com/tigeretf/ko/insight/hot-etf/view.do?detailsKey=273 |
| 괴리율 = ETF 시장가격과 순자산가치(NAV)의 차이, 해외 ETF 는 2% 넘으면 공시(`RULES.etfGap.disclosurePct`) | 한국거래소 KIND 괴리율 공시 https://kind.krx.co.kr |
| 미국 휴장일 | NYSE Holidays & Trading Hours https://www.nyse.com/markets/hours-calendars (기존 `nyse_holiday`) |
