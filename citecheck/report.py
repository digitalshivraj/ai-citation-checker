"""Turn saved answers into the report a business owner reads."""
from __future__ import annotations

from collections import Counter

from .detect import Brand, judge


def build_report(records: list[dict], brand: Brand) -> str:
    """records: [{"question", "engine", "text", "sources", "error"}]. A record with an error is listed, never counted."""
    ok = [r for r in records if not r.get("error")]
    failed = [r for r in records if r.get("error")]
    verdicts = [(r, judge(r["text"], r["sources"], brand)) for r in ok]
    cited = sum(v.cited for _, v in verdicts)
    named = sum(v.named for _, v in verdicts)
    pct = lambda n, d: f"{round(100 * n / d)}%" if d else "n/a"

    out = [f"# AI citation check: {brand.names[0]}", "",
           f"- Answers checked: {len(ok)}",
           f"- Cited your site ({', '.join(brand.domains)}): **{cited} of {len(ok)} ({pct(cited, len(ok))})**",
           f"- Named you in the text: {named} of {len(ok)} ({pct(named, len(ok))})"]
    if failed:
        out.append(f"- Calls that failed and are not counted: {len(failed)}")

    out += ["", "## By engine", "", "| Engine | Answers | Cited | Named |", "|---|---|---|---|"]
    for engine in dict.fromkeys(r["engine"] for r in ok):
        vs = [v for r, v in verdicts if r["engine"] == engine]
        c, n = sum(v.cited for v in vs), sum(v.named for v in vs)
        out.append(f"| {engine} | {len(vs)} | {c} ({pct(c, len(vs))}) | {n} ({pct(n, len(vs))}) |")

    out += ["", "## By question", "", "| Question | Engine | Result | Cited instead |", "|---|---|---|---|"]
    for r, v in verdicts:
        result = f"cited, source #{v.rank}" if v.cited else "named, not cited" if v.named else "absent"
        out.append(f"| {r['question']} | {r['engine']} | {result} | {', '.join(v.competitors[:3]) or '-'} |")

    rivals = Counter(s for _, v in verdicts for s in v.competitors)
    if rivals:
        out += ["", "## Who gets cited instead", "", "| Site | Answers that cite it |", "|---|---|"]
        out += [f"| {site} | {n} |" for site, n in rivals.most_common(10)]

    if failed:
        out += ["", "## Failed calls", ""] + [f"- {r['engine']}: {r['question']} ({r['error']})" for r in failed]
    return "\n".join(out) + "\n"
