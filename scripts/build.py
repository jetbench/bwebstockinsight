"""index.template.html + data/markets.json -> dist/index.html (데이터 인라인, 외부 fetch 없음)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "index.template.html"
DATA = ROOT / "data" / "markets.json"
OUT = ROOT / "dist" / "index.html"
PLACEHOLDER = "__MARKETS_JSON__"


def main() -> int:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    if tpl.count(PLACEHOLDER) != 1:
        print(f"템플릿에 {PLACEHOLDER} 가 정확히 1번 있어야 합니다", file=sys.stderr)
        return 1
    data = json.loads(DATA.read_text(encoding="utf-8"))
    # <script> 안에 안전하게 넣기: </script>, <!-- 가 끼어들지 않도록 이스케이프
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/").replace("<!--", "<\\!--")
    html = tpl.replace(PLACEHOLDER, blob)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"생성: {OUT} ({len(html.encode('utf-8')):,} bytes, 지표 {len(data.get('markets', []))}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
