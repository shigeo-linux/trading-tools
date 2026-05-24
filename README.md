# trading-tools

Utility scripts for working with [TradingAgents](https://github.com/TauricResearch/TradingAgents).

## Scripts

### `reports_to_pdf.py`

Combines all TradingAgents markdown reports for a given ticker and date into a single styled PDF.

**Requirements**

- Python 3.x with `markdown-it-py` (`pip install markdown-it-py`)
- Google Chrome (for headless PDF rendering)

**Usage**

```bash
# Latest report for a ticker (auto-detects most recent date)
python3 reports_to_pdf.py VOO

# Specific date
python3 reports_to_pdf.py VOO --date 2026-05-23

# Custom output path
python3 reports_to_pdf.py VOO -o ~/Desktop/VOO_report.pdf

# Custom logs directory
python3 reports_to_pdf.py VOO --logs /path/to/logs
```

**Output**

A single PDF containing all reports in logical order:

1. Market Analysis
2. Fundamentals Report
3. News Report
4. Sentiment Report
5. Investment Plan
6. Trader Investment Plan
7. Final Trade Decision

Reports are sourced from `~/.tradingagents/logs/<TICKER>/<DATE>/reports/` by default.
