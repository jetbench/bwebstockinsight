"""index.template.html + markets.json -> index.html (데이터 인라인, 외부 fetch 없음).

기본: 저장소 data/markets.json -> dist/index.html
자동 갱신용: --data <markets.json> --out-dir <폴더>  (저장소 작업 트리를 건드리지 않음)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "index.template.html"
DATA = ROOT / "data" / "markets.json"
SCHEDULE = ROOT / "config" / "refresh_schedule.json"
OUT = ROOT / "dist" / "index.html"
PLACEHOLDER = "__MARKETS_JSON__"
SCHEDULE_PLACEHOLDER = "__REFRESH_SCHEDULE_JSON__"


def _script_safe(obj) -> str:
    # <script> 안에 안전하게 넣기: </script>, <!-- 가 끼어들지 않도록 이스케이프
    blob = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return blob.replace("</", "<\\/").replace("<!--", "<\\!--")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="단일 HTML 빌드")
    ap.add_argument("--data", help="markets.json 경로 (기본: 저장소 data/markets.json)")
    ap.add_argument("--out-dir", help="index.html 을 쓸 폴더 (기본: 저장소 dist/)")
    ap.add_argument("--template", help="템플릿 경로 (기본: 저장소 index.template.html)")
    args = ap.parse_args(argv)
    tpl_path = Path(args.template) if args.template else TEMPLATE
    data_path = Path(args.data) if args.data else DATA
    out_path = Path(args.out_dir).resolve() / "index.html" if args.out_dir else OUT

    tpl = tpl_path.read_text(encoding="utf-8")
    for ph in (PLACEHOLDER, SCHEDULE_PLACEHOLDER):
        if tpl.count(ph) != 1:
            print(f"템플릿에 {ph} 가 정확히 1번 있어야 합니다", file=sys.stderr)
            return 1
    data = json.loads(data_path.read_text(encoding="utf-8"))
    schedule = json.loads(SCHEDULE.read_text(encoding="utf-8"))
    for k in [k for k in schedule if k.startswith("_")]:  # 주석용 키는 화면에 넣지 않는다
        schedule.pop(k)
    html = tpl.replace(SCHEDULE_PLACEHOLDER, _script_safe(schedule)).replace(PLACEHOLDER, _script_safe(data))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".html.tmp")
    tmp.write_text(html, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    print(f"생성: {out_path} ({len(html.encode('utf-8')):,} bytes, 지표 {len(data.get('markets', []))}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
