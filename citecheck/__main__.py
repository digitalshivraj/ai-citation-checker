"""python -m citecheck --name "Acme Dental" --domain acmedental.co.uk --questions questions.txt"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .detect import Brand
from .engines import ENGINES, EngineError, available
from .report import build_report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="citecheck", description="Check whether AI answers cite your business.")
    p.add_argument("--name", action="append", required=True, help="business name as people write it; repeat for other spellings")
    p.add_argument("--domain", action="append", required=True, help="your website; repeat for more than one")
    p.add_argument("--questions", help="text file, one customer question per line")
    p.add_argument("--answers", help="saved answers JSON: score it again without calling any engine")
    p.add_argument("--engines", help="comma list from: " + ", ".join(ENGINES) + ". Default: every engine whose API key is set")
    p.add_argument("--runs", type=int, default=1, help="ask each question this many times; answers vary from run to run")
    p.add_argument("--save", help="write the raw answers to this JSON file")
    p.add_argument("--report", help="write the report to this file instead of the screen")
    a = p.parse_args(argv)
    if bool(a.questions) == bool(a.answers):
        p.error("give exactly one of --questions or --answers")
    brand = Brand(a.name, a.domain)

    if a.answers:
        records = json.loads(Path(a.answers).read_text(encoding="utf-8"))
    else:
        engines = a.engines.split(",") if a.engines else available()
        unknown = [e for e in engines if e not in ENGINES]
        if unknown or not engines:
            p.error(f"unknown engine: {', '.join(unknown)}" if unknown else
                    "no API key found. Set PERPLEXITY_API_KEY, OPENAI_API_KEY or ANTHROPIC_API_KEY")
        lines = Path(a.questions).read_text(encoding="utf-8").splitlines()
        questions = [q.strip() for q in lines if q.strip() and not q.lstrip().startswith("#")]
        records = []
        for q in questions:
            for e in engines:
                for _ in range(a.runs):
                    print(f"asking {e}: {q}", file=sys.stderr)
                    try:
                        ans = ENGINES[e][1](q)
                        records.append({"question": q, "engine": e, "text": ans.text, "sources": ans.sources, "error": None})
                    except EngineError as err:
                        records.append({"question": q, "engine": e, "text": "", "sources": [], "error": str(err)})
        if a.save:
            Path(a.save).write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    report = build_report(records, brand)
    if a.report:
        Path(a.report).write_text(report, encoding="utf-8")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
