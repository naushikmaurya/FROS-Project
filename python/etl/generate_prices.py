"""
STEP 2.3 -- Historical Stock Prices (simulated Yahoo Finance pull)

Generates daily OHLCV data for 3 years (2022-01-01 .. 2024-12-31)
using geometric Brownian motion per ticker, seeded so results are
reproducible. Adjusted close = close for simplicity (no splits/divs
modeled at the daily level; annual dividend already captured in the
cash flow statement).
"""
import csv
import random
import math
from datetime import date, timedelta
from pathlib import Path
from company_master import COMPANIES

random.seed(7)

START = date(2022, 1, 1)
END = date(2024, 12, 31)

SECTOR_VOL = {
    "Technology": 0.32, "Finance": 0.24, "Healthcare": 0.20,
    "Energy": 0.28, "Retail": 0.22, "Consumer Goods": 0.16,
}
SECTOR_DRIFT = {
    "Technology": 0.14, "Finance": 0.08, "Healthcare": 0.06,
    "Energy": 0.05, "Retail": 0.07, "Consumer Goods": 0.05,
}
START_PRICE = {
    "AAPL": 175, "MSFT": 335, "NVDA": 145, "META": 315, "AMZN": 165,
    "JPM": 135, "GS": 340, "V": 220, "MA": 350,
    "PFE": 51, "JNJ": 178,
    "XOM": 61, "CVX": 175,
    "WMT": 137, "COST": 480,
    "KO": 60,
}


def business_days(start, end):
    d = start
    while d <= end:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def gen_prices(ticker, sector):
    vol = SECTOR_VOL[sector] / math.sqrt(252)
    drift = SECTOR_DRIFT[sector] / 252
    price = START_PRICE.get(ticker, 100)
    rows = []
    for d in business_days(START, END):
        shock = random.gauss(0, 1) * vol
        ret = drift + shock
        open_p = price
        close_p = max(0.5, open_p * (1 + ret))
        high_p = max(open_p, close_p) * (1 + random.uniform(0, 0.01))
        low_p = min(open_p, close_p) * (1 - random.uniform(0, 0.01))
        volume = int(random.uniform(3e6, 4e7))
        rows.append(dict(
            ticker=ticker, price_date=d.isoformat(),
            open_price=round(open_p, 2), high_price=round(high_p, 2),
            low_price=round(low_p, 2), close_price=round(close_p, 2),
            adj_close_price=round(close_p, 2), volume=volume,
        ))
        price = close_p
    return rows


def main():
    out_dir = Path(__file__).resolve().parents[2] / "data" / "yahoo"
    out_dir.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for ticker, name, sector, industry, exch, country in COMPANIES:
        all_rows += gen_prices(ticker, sector)

    path = out_dir / "stock_prices.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=all_rows[0].keys())
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Wrote {len(all_rows)} rows -> {path}")


if __name__ == "__main__":
    main()
