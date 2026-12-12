"""Investigate changes in monthly sales. Run with --demo for a terminal example."""
import csv
import io
import math
import re
import argparse
import html
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

QUESTIONS = {
    "drivers": ["why did sales fall", "explain the drop", "drivers of growth",
                "what caused the decline", "investigate the rise", "why did sales change"],
    "compare": ["compare totals", "difference between periods", "compare sales",
                "percentage change", "growth rate", "show a comparison"],
    "rank": ["top performers", "rank groups", "highest sales", "leading segments",
             "which sold most", "best ranking"],
    "outliers": ["find unusual months", "spot anomalies", "flag outliers",
                 "detect a spike", "abnormal values", "any outlier or dip"],
}
MIN_SHARE = 0.45
DEMO = """month,region,product,sales
2026-01,North,Audio,900
2026-02,North,Audio,930
2026-03,North,Audio,920
2026-04,North,Audio,980
2026-05,North,Audio,1600
2026-06,North,Audio,960
2026-07,North,Audio,400
2026-07,North,Displays,200
2026-07,South,Audio,200
2026-07,South,Displays,200
2026-08,North,Audio,220
2026-08,North,Displays,180
2026-08,South,Audio,240
2026-08,South,Displays,180
"""


def tokens(text):
    skip = "a the by or in of did what sales month months".split()
    return [w for w in re.findall("[a-z]+", text.lower()) if w not in skip]


# Multinomial Naive Bayes with equal class priors and add-one smoothing.
counts = {k: Counter(tokens(" ".join(v))) for k, v in QUESTIONS.items()}
vocab = set().union(*counts.values())


def classify(question):
    words = [w for w in tokens(question) if w in vocab]
    scores = {}
    for task, freq in counts.items():
        denominator = sum(freq.values()) + len(vocab)
        scores[task] = sum(math.log((freq[w] + 1) / denominator) for w in words)
    first, second, *_ = sorted(scores, key=scores.get, reverse=True)
    if scores[first] - scores[second] < 0.25:
        raise ValueError("Try why sales changed, compare totals, rank groups or find outliers.")
    return first


def read_csv(text):
    records = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    header = [s.strip().lower() for s in next(records, [])]
    if not {"month", "sales"} <= set(header) or len(header) != len(set(header)) or "" in header:
        raise ValueError("Use unique headings including month and sales.")
    rows = []
    for i, fields in enumerate(records, 2):
        if not fields:
            continue
        if len(fields) != len(header) or any(not s.strip() for s in fields):
            raise ValueError(f"Missing or extra fields in record {i}.")
        row = dict(zip(header, map(str.strip, fields)))
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", row["month"]):
            raise ValueError(f"Use YYYY-MM in record {i}.")
        if not re.fullmatch(r"-?[0-9]{1,12}(\.[0-9]{1,2})?", row["sales"]):
            raise ValueError(f"Invalid sales amount in record {i}.")
        row["sales"] = int(Decimal(row["sales"]) * 100)
        rows.append(row)
    if len({r["month"] for r in rows}) < 2:
        raise ValueError("Provide at least two months.")
    return rows


def money(cents):
    return f"{Decimal(cents) / 100:,.2f}"


def totals(rows, key):
    result = Counter()
    for r in rows:
        result[r[key]] += r["sales"]
    return result


def breakdown(rows, key, start, end):
    left = totals([r for r in rows if r["month"] == start], key)
    right = totals([r for r in rows if r["month"] == end], key)
    labels = sorted(set(left) | set(right))
    # Counter subtraction would discard all negative changes.
    changes = {s: right[s] - left[s] for s in labels}
    return changes, left.keys() == right.keys()


def investigate(rows, start, end, dimensions, log):
    for depth in range(2):
        amounts = totals(rows, "month")
        delta = amounts[end] - amounts[start]
        if not delta:
            log.append("No net change. Individual gains and losses may cancel.")
            return
        direction = 1 if delta > 0 else -1
        options = []
        for key in dimensions:
            changes, complete = breakdown(rows, key, start, end)
            if sum(changes.values()) != delta:
                raise ArithmeticError("Group totals did not reconcile.")
            if not 2 <= len(changes) <= 40:
                continue
            impact = {s: max(0, direction * v) for s, v in changes.items()}
            leader = max(impact, key=impact.get)
            share = impact[leader] / sum(impact.values())
            log.append(f"{key:<14} {leader} accounts for {share:.1%} of gross "
                       f"{'gains' if delta > 0 else 'losses'} ({money(changes[leader])}).")
            options.append((share, key, leader, complete, list(impact.values()).count(impact[leader])))
        if not options:
            log.append("No eligible group left to investigate.")
            return
        share, key, leader, complete, ties = max(options, key=lambda x: x[0])
        if not complete:
            log.append("Some labels occur in only one month. Check coverage before drilling down.")
            return
        if ties > 1 or share < MIN_SHARE:
            log.append("No unique leader meets the follow-up threshold.")
            return
        if depth or len(dimensions) == 1:
            return
        log.append(f"\nFollow-up: inspect {key} = {leader} (largest share).")
        rows = [r for r in rows if r[key] == leader]
        dimensions = [k for k in dimensions if k != key]


def unusual(series):
    if len(series) < 5:
        raise ValueError("Outlier checks need at least five months.")
    center = median(series.values())
    mad = median(abs(x - center) for x in series.values())
    if not mad:
        return "Cannot score outliers: median absolute deviation is zero."
    flags = [m for m in sorted(series) if abs(.67449 * (series[m] - center) / mad) > 3.5]
    return "Unusual months across full history: " + (", ".join(flags) or "none")


def analyze(rows, question, start=None, end=None):
    if set(tokens(question)) & {"forecast","profit","predict","future","average","lowest","cost","quarter"}:
        raise ValueError("Only monthly sales comparisons, drivers, top groups and outliers are supported.")
    task = classify(question)
    series = totals(rows, "month")
    months = sorted(series)
    start, end = start or months[-2], end or months[-1]
    if start not in series or end not in series or start >= end:
        raise ValueError("Choose two observed months in increasing order.")
    dims = [k for k in rows[0] if k not in ("month", "sales")]
    words = re.findall(r"[a-z]+", question.lower())
    for name in ("region", "product", "channel"):
        if task == "rank" and (name in words or name+"s" in words) and name not in dims:
            raise ValueError(f"Missing grouping column: {name}")
    named = [k for k in dims if k in words or k + "s" in words]
    if len(named) > 1:
        raise ValueError("Request one grouping at a time.")
    change = series[end] - series[start]
    rate = f" ({change / series[start]:+.1%})" if series[start] > 0 else ""
    log = [f"Task: {task}   |   {len(rows)} rows", "",
           f"{start}    {money(series[start])}     {end}    {money(series[end])}",
           f"Net change: {money(change)}{rate}", ""]
    if task == "drivers":
        pair = [r for r in rows if r["month"] in (start, end)]
        investigate(pair, start, end, dims, log)
        log.append("\nGroup contributions overlap. They do not prove causation.")
    elif task == "rank":
        if not dims:
            raise ValueError("Add a grouping column to rank sales.")
        key = (named or dims)[0]
        log.append(f"Sales by {key} in {end}")
        groups = totals([r for r in rows if r["month"] == end], key)
        log.extend(f"{s:<18} {money(v)}" for s, v in groups.most_common())
    elif task == "outliers":
        log.append(unusual(series))
    log.append("\nMonthly sales  |  bar length shows magnitude")
    scale = max(map(abs, series.values())) or 1
    for m in months:
        bar = "#" * round(28 * abs(series[m]) / scale)
        log.append(f"{m}  {money(series[m]):>15}  {bar}")
    return "\n".join(log)


def export(rows, question, report, path):
    """Make a local, script-free HTML report. Never overwrite another file."""
    values = totals(rows, "month")
    scale = max(map(abs, values.values())) or 1
    chart = []
    for month, amount in sorted(values.items()):
        width = abs(amount) / scale * 100
        chart.append(f'<div><span>{month}</span><section><i style="width:{width:.3f}%"></i>'
                     f'</section><b>{money(amount)}</b></div>')
    details = report.split("\nMonthly sales  |")[0]
    with Path(path).open("x", encoding="utf8") as output:
        output.write("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DataPilot | Sales review</title>
<style>
body{max-width:850px;margin:5vh auto;padding:0 5%;font:16px/1.6 system-ui;color:#153337}
strong{color:#08785d;letter-spacing:2px}h1{line-height:1.2;overflow-wrap:anywhere}
pre{background:#102e31;color:#e5fff8;padding:22px;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere}
div{display:grid;grid-template-columns:75px 1fr auto;gap:14px;align-items:center;margin:12px 0}
section{background:#eef3f1}i{display:block;background:#08826c;height:14px}
b{min-width:95px;text-align:right;font-variant-numeric:tabular-nums}
</style><strong>DATAPILOT / SALES REVIEW</strong>""")
        output.write(f"<h1>{html.escape(question)}</h1><pre>{html.escape(details)}</pre>")
        output.write("<h2>Monthly sales</h2>Bar length represents absolute value.")
        output.write("".join(chart) + "</html>")


def main():
    parser = argparse.ArgumentParser(description="DataPilot | investigate monthly sales")
    parser.add_argument("--csv", type=Path, help="UTF-8 CSV with month, sales and optional group labels")
    parser.add_argument("--ask", help="Run one question and exit")
    parser.add_argument("--start", help="Baseline YYYY-MM")
    parser.add_argument("--end", help="Comparison YYYY-MM")
    parser.add_argument("--report", type=Path, help="Write a new HTML file for one question")
    parser.add_argument("--demo", action="store_true", help="Ask why sales dropped")
    args = parser.parse_args()
    question = args.ask or ("Why did sales drop?" if args.demo else None)
    if args.report and (not question or args.report.suffix.lower() != ".html"):
        parser.error("Use --report with --ask or --demo and a new .html filename.")
    try:
        rows = read_csv(args.csv.read_text(encoding="utf-8-sig") if args.csv else DEMO)
        print("DataPilot |", args.csv.name if args.csv else "Synthetic retail data")
        if question:
            report = analyze(rows, question, args.start, args.end)
            print(report)
            if args.report:
                export(rows, question, report, args.report)
                print("Saved", args.report)
            return
        print("Try: Why did sales drop? | Compare totals | Rank groups | Find outliers")
        print("Enter a blank line to exit.")
        while True:
            query = input("\nQuestion > ").strip()
            if not query:
                break
            try:
                print(analyze(rows, query, args.start, args.end))
            except ValueError as exc:
                print(exc)
    except (OSError, csv.Error, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    except (KeyboardInterrupt, EOFError):
        print()


if __name__ == "__main__":
    main()
