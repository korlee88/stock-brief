#!/usr/bin/env python3
"""저장된 온디맨드 브리핑 전체를 훑어 data/on-demand/index.json(종목별 최신 목록)을 만든다.

latest.json은 마지막에 만든 1종목만 담으므로, 다른 앱이 특정 종목의 브리핑을 찾을 때는 이 목록을 읽는다.
폴더가 유일한 기준이다 — 매번 처음부터 다시 만들므로 기록이 누락되거나 어긋나지 않는다.

    python3 scripts/build_briefing_index.py

항목은 종목·모드(short/long)별 최신 1건. 값을 찾지 못한 필드는 null로 둔다(추정해서 채우지 않는다).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREES = {"short": "data/on-demand", "long": "data/on-demand-long"}
OUT_FILE = ROOT / TREES["short"] / "index.json"


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def latest_report(ticker_dir):
    """대본까지 완성된 날짜 폴더 중 가장 최근 것. 없으면 None."""
    days = [d for d in ticker_dir.iterdir()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name) and (d / "script.json").is_file()]
    return max(days, key=lambda d: d.name, default=None)


def build():
    briefings = []
    for mode, base in TREES.items():
        tree = ROOT / base
        for ticker_dir in sorted(p for p in tree.glob("*") if p.is_dir()):
            report = latest_report(ticker_dir)
            if report is None:
                continue
            ticker = ticker_dir.name
            script = read_json(report / "script.json")
            news = (script.get("summary") or {}).get("biggest_impact") or {}
            briefings.append({
                "ticker": ticker,
                "company_ko": read_json(ROOT / "configs" / ticker / "ticker.json").get("company_ko"),
                "mode": mode,
                "date": report.name,
                "path": report.relative_to(ROOT).as_posix(),
                "title": (script.get("title") or "").replace("*", "") or None,   # *강조* 표시 제거
                "top_news": news.get("title"),
            })
    return sorted(briefings, key=lambda b: (b["ticker"], b["mode"]))


if __name__ == "__main__":
    items = build()
    OUT_FILE.write_text(json.dumps({"briefings": items}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"📚 index.json 갱신 — {len(items)}건")
