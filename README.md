# IBD 197 Industry Group Rank Tracker

A production-grade Streamlit dashboard for CAN SLIM / IBD traders to track industry group rotation across timeframes.

## Features

- **Upload weekly IBD .txt** → auto-parses all 197 groups
- **Interactive Bump Chart** — Plotly rank trajectory (6M → 3M → 1W → Now)
- **Timeframe filters** — Compare Δ1W, Δ3M, or Δ6M
- **Direction filters** — All / Improving / Declining
- **Smart presets** — Top 10, Top Risers, Oil&Gas, Software, Telecom, etc.
- **Constituent stocks** — Click any group name to see stocks (mock data, editable)
- **Export** — Download selected or full CSV, export chart as PNG

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run
streamlit run app.py

# 3. Open http://localhost:8501 in your browser
# 4. Upload your IBD 197 .txt file (exported from MarketSurge)
```

## Deploy to Streamlit Cloud

1. Push `app.py` and `requirements.txt` to a GitHub repo
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo → Deploy
4. Users upload their own .txt file each week

## How to Update Constituent Stocks

Open `app.py` and find the `CONSTITUENT_STOCKS` dictionary (around line 110). Add or edit entries like:

```python
CONSTITUENT_STOCKS = {
    "Telecom-Fiber Optics": [
        ("LITE", "Lumentum Holdings"),
        ("COHR", "Coherent Corp"),
        # ... add more tickers
    ],
    # Add new groups:
    "Your-Group-Name": [
        ("TICK", "Company Name"),
    ],
}
```

The group name must match exactly as it appears in the IBD .txt file.

## Data Source

Export from: **MarketSurge → IBD Data Tables → 197 Industry Groups**

The file should be a `.txt` with columns:
`Order | Symbol | Name | Number of Stocks | Ind Group Rank | Ind Grp Rnk Last Week | Ind Grp Rnk 3 Mo Ago | Ind Grp Rnk 6 Mo Ago | % Chg YTD | Ind Mkt Val (bil)`
