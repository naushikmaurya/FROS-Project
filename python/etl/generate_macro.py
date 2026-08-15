"""
STEP 2.4 -- Macroeconomic Indicators (simulated FRED pull)

Generates monthly series for Fed Funds Rate, CPI, GDP, Unemployment
Rate, and 10-Year Treasury Yield, calibrated to roughly track real
2022-2024 macro conditions (rate hike cycle, elevated-then-cooling
inflation) so ratio interpretation in later steps is realistic.
"""
import csv
import random
from datetime import date
from pathlib import Path

random.seed(11)

SERIES = {
    "FEDFUNDS": "Effective Federal Funds Rate",
    "CPIAUCSL": "Consumer Price Index (All Urban Consumers)",
    "GDP": "Gross Domestic Product (Nominal, $B, quarterly)",
    "UNRATE": "Unemployment Rate",
    "DGS10": "10-Year Treasury Constant Maturity Rate",
}

MONTHS = [(y, m) for y in (2022, 2023, 2024) for m in range(1, 13)]


def gen_fedfunds():
    # rate hike cycle 0.25 -> 5.33, then gradual cuts through 2024
    path = [0.25, 0.33, 0.83, 1.58, 1.83, 2.33, 2.58, 3.08, 3.83, 4.33, 4.58, 4.83,  # 2022
            4.83] + [5.08]*3 + [5.33]*8  # 2023 (12 months)
    path += [5.33]*3 + [5.13, 4.83, 4.58] + [4.58]*6  # 2024 gradual cut
    return path[:36]


def gen_cpi():
    base = 278.0
    vals = []
    infl = [0.012]*4 + [0.010]*4 + [0.004]*4 + [0.006]*6 + [0.003]*6 + [0.002]*12
    for r in infl[:36]:
        base *= (1 + r)
        vals.append(round(base, 2))
    return vals


def gen_unrate():
    path = [3.6]*6 + [3.5]*6 + [3.5]*3 + [3.7]*3 + [3.9]*6 + [4.1]*3 + [4.0]*3 + [4.1]*6
    return path[:36]


def gen_dgs10():
    path = [1.7, 1.9, 2.1, 2.7, 2.9, 3.1, 2.9, 2.8, 3.5, 4.0, 3.9, 3.7,
            3.5, 3.7, 3.5, 3.4, 3.6, 3.8, 3.9, 4.2, 4.6, 4.9, 4.4, 3.9,
            4.1, 4.2, 4.3, 4.5, 4.4, 4.3, 4.2, 4.0, 3.9, 4.2, 4.3, 4.4]
    return path[:36]


def gen_gdp():
    base = 25700.0
    vals = []
    for i in range(36):
        if i % 3 == 0:
            base *= (1 + random.uniform(0.015, 0.025))
        vals.append(round(base, 1))
    return vals


def main():
    out_dir = Path(__file__).resolve().parents[2] / "data" / "fred"
    out_dir.mkdir(parents=True, exist_ok=True)

    generators = {
        "FEDFUNDS": gen_fedfunds(), "CPIAUCSL": gen_cpi(),
        "GDP": gen_gdp(), "UNRATE": gen_unrate(), "DGS10": gen_dgs10(),
    }

    rows = []
    for code, values in generators.items():
        for (y, m), v in zip(MONTHS, values):
            rows.append(dict(
                indicator_code=code, indicator_name=SERIES[code],
                obs_date=date(y, m, 1).isoformat(), value=v,
            ))

    path = out_dir / "macro_indicators.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows -> {path}")


if __name__ == "__main__":
    main()
