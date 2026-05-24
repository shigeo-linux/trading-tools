#!/usr/bin/env python3
"""Convert TradingAgents markdown reports to a single PDF using Chrome headless."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt

REPORT_ORDER = [
    "market_report",
    "fundamentals_report",
    "news_report",
    "sentiment_report",
    "investment_plan",
    "trader_investment_plan",
    "final_trade_decision",
]

REPORT_TITLES = {
    "market_report": "Market Analysis",
    "fundamentals_report": "Fundamentals Report",
    "news_report": "News Report",
    "sentiment_report": "Sentiment Report",
    "investment_plan": "Investment Plan",
    "trader_investment_plan": "Trader Investment Plan",
    "final_trade_decision": "Final Trade Decision",
}

CSS = """
body {
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 11pt;
    line-height: 1.6;
    max-width: 900px;
    margin: 0 auto;
    padding: 20px 40px;
    color: #1a1a1a;
}
h1 { font-size: 22pt; color: #0d3b66; border-bottom: 2px solid #0d3b66; padding-bottom: 6px; margin-top: 40px; }
h2 { font-size: 16pt; color: #1a5276; margin-top: 28px; }
h3 { font-size: 13pt; color: #2e4057; margin-top: 20px; }
h4 { font-size: 11pt; color: #444; margin-top: 16px; }
.report-section { page-break-before: always; }
.report-section:first-child { page-break-before: avoid; }
.cover { text-align: center; padding: 60px 0 40px; }
.cover h1 { border: none; font-size: 28pt; }
.cover .meta { color: #666; font-size: 13pt; margin-top: 12px; }
table { border-collapse: collapse; width: 100%; margin: 16px 0; }
th, td { border: 1px solid #ccc; padding: 7px 12px; text-align: left; }
th { background: #e8f0fe; font-weight: bold; }
tr:nth-child(even) { background: #f8f9fa; }
blockquote { border-left: 4px solid #0d3b66; margin: 12px 0; padding: 8px 16px; background: #f0f4ff; color: #333; }
code { background: #f4f4f4; padding: 2px 5px; border-radius: 3px; font-size: 10pt; }
pre { background: #f4f4f4; padding: 14px; border-radius: 4px; overflow-x: auto; }
strong { color: #0d3b66; }
hr { border: none; border-top: 1px solid #ddd; margin: 24px 0; }
@media print {
    body { padding: 0; }
    .report-section { page-break-before: always; }
}
"""


def find_reports_dir(logs_root: Path, ticker: str, date: str) -> Path:
    if date:
        d = logs_root / ticker.upper() / date / "reports"
        if d.exists():
            return d
        raise FileNotFoundError(f"No reports at {d}")
    # latest date
    ticker_dir = logs_root / ticker.upper()
    if not ticker_dir.exists():
        raise FileNotFoundError(f"No logs for {ticker}")
    dates = sorted(ticker_dir.iterdir(), reverse=True)
    for d in dates:
        rdir = d / "reports"
        if rdir.exists() and any(rdir.glob("*.md")):
            return rdir
    raise FileNotFoundError(f"No report directories found under {ticker_dir}")


def build_html(reports_dir: Path, ticker: str, date: str) -> str:
    md = MarkdownIt()
    sections = []

    # Cover page
    sections.append(
        f'<div class="cover">'
        f"<h1>TradingAgents Report</h1>"
        f'<div class="meta"><strong>Ticker:</strong> {ticker.upper()}</div>'
        f'<div class="meta"><strong>Date:</strong> {date}</div>'
        f"</div>"
    )

    for name in REPORT_ORDER:
        path = reports_dir / f"{name}.md"
        if not path.exists():
            continue
        title = REPORT_TITLES.get(name, name.replace("_", " ").title())
        content = path.read_text(encoding="utf-8")
        rendered = md.render(content)
        sections.append(
            f'<div class="report-section">'
            f"<h1>{title}</h1>"
            f"{rendered}"
            f"</div>"
        )

    # Any extra .md files not in the ordered list
    known = {f"{n}.md" for n in REPORT_ORDER}
    for path in sorted(reports_dir.glob("*.md")):
        if path.name not in known:
            title = path.stem.replace("_", " ").title()
            content = path.read_text(encoding="utf-8")
            rendered = md.render(content)
            sections.append(
                f'<div class="report-section">'
                f"<h1>{title}</h1>"
                f"{rendered}"
                f"</div>"
            )

    body = "\n".join(sections)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>"""


def html_to_pdf(html: str, output_path: Path) -> None:
    with tempfile.NamedTemporaryFile(suffix=".html", mode="w", encoding="utf-8", delete=False) as f:
        f.write(html)
        tmp_html = f.name
    try:
        result = subprocess.run(
            [
                "google-chrome",
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                f"--print-to-pdf={output_path}",
                "--print-to-pdf-no-header",
                f"file://{tmp_html}",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"Chrome stderr: {result.stderr}", file=sys.stderr)
            sys.exit(1)
    finally:
        os.unlink(tmp_html)


def main():
    parser = argparse.ArgumentParser(description="Convert TradingAgents reports to PDF")
    parser.add_argument("ticker", help="Ticker symbol, e.g. VOO")
    parser.add_argument("--date", help="Date folder, e.g. 2026-05-23 (default: latest)")
    parser.add_argument("--logs", default=str(Path.home() / ".tradingagents" / "logs"),
                        help="Path to logs root (default: ~/.tradingagents/logs)")
    parser.add_argument("--output", "-o", help="Output PDF path (default: <ticker>_<date>_report.pdf)")
    args = parser.parse_args()

    logs_root = Path(args.logs)
    reports_dir = find_reports_dir(logs_root, args.ticker, args.date)
    date_str = reports_dir.parent.name

    output = Path(args.output) if args.output else Path(f"{args.ticker.upper()}_{date_str}_report.pdf")
    output = output.resolve()

    print(f"Building report from {reports_dir} ...")
    html = build_html(reports_dir, args.ticker, date_str)

    print(f"Rendering PDF → {output} ...")
    html_to_pdf(html, output)
    print(f"Done: {output}")


if __name__ == "__main__":
    main()
