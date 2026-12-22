# BWebStockInsight

아침 1분, 내가 정한 순서로 보는 주식 시장 대시보드 (지수·환율·금·금리·VIX).

## MVP 1단계: 아침 1분 시장 대시보드

- 지표 23개: 미국 4대 지수, 코스피·코스닥, 환율(원/달러·원/엔 100엔·원/유로·달러인덱스), 원자재(금·은·WTI·구리), 미국채 10년/2년과 장단기 금리차(계산값), VIX, 니케이·상해·항셍, 비트코인, 필라델피아 반도체
- 카드: 현재값, 전일대비 등락·등락률(금리는 bp), 최근 1개월 스파크라인, 기준일
- 상단: 날짜와 데이터로 규칙 기반 생성하는 "오늘의 한 줄 요약"
- 편집: 카드 드래그(마우스·터치) 또는 ↑↓로 순서 변경, 👁 숨기기/보이기, 초기화. 설정은 localStorage에 저장하며, 저장이 막힌 환경에서도 동작
- 그룹 탭(전체·미국·한국·환율·원자재·금리·기타), 테마(자동·라이트·다크)
- 한국식 색(상승 빨강, 하락 파랑), 360px 모바일 우선

## 실행

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python scripts/fetch_data.py   # Yahoo Finance에서 1개월 일봉 -> data/markets.json
python scripts/build.py        # index.template.html + data/markets.json -> dist/index.html
```

Windows 콘솔에서 한글이 깨지면 `set PYTHONIOENCODING=utf-8` 후 실행.

`dist/index.html` 은 데이터가 `<script type="application/json">` 으로 인라인된 단일 파일이다. 외부 요청이 없어 그대로 열거나 claude.ai Artifact로 게시할 수 있다.

## 파일

| 경로 | 역할 |
| --- | --- |
| `scripts/fetch_data.py` | 심볼 목록, 수집, 금리차 계산. 실패 심볼은 `error` 를 채워 남기고 화면에는 "데이터를 받지 못했어요" 카드로 표시 |
| `scripts/build.py` | 템플릿의 `__MARKETS_JSON__` 자리에 JSON을 넣어 `dist/index.html` 생성 |
| `index.template.html` | 화면(HTML/CSS/JS, 외부 라이브러리 없음) |
| `data/markets.json` | 마지막 수집 결과 |

## 참고

- 2년물은 `2YY=F`(CBOT 2년물 수익률 선물)를 쓰고, 실패하면 `^IRX`(13주물)로 대체하고 카드에 표시한다.
- 원/엔은 `JPYKRW=X` 에 100을 곱한 값이다.
- 기준일은 각 거래소 현지 거래일이며, 장중에 수집하면 당일 값이 진행 중 시세일 수 있다.
- 지연된 시세이며 투자 권유가 아니다.
