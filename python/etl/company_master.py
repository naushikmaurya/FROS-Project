"""
STEP 2.1 -- Company Master Data (LEGACY / SYNTHETIC-DEMO SEED ONLY)

CHANGE: this list is no longer imported anywhere in the real-data
extraction pipeline. Company support is now dynamic -- any company
name typed into python/build_real_dataset.py is resolved live via
python/lookup/company_lookup.py (SEC EDGAR's public company directory
for US companies, NSE symbol search for Indian companies), not looked
up against this hardcoded list.

This file now has exactly one remaining consumer:
python/etl/load_to_postgres.py, which uses it to seed the SYNTHETIC
demo dataset (fabricated financials for demoing the dashboard without
hitting any live API). That is a separate, optional feature from the
real SEC/NSE extraction pipeline -- if you don't need the synthetic
demo mode, this file (and load_to_postgres.py) can be deleted entirely
without affecting real-company extraction, loading, or the dashboard.
"""

COMPANIES = [
    # ticker, name, sector, industry, exchange, country
    ("AAPL", "Apple Inc.",           "Technology",    "Consumer Electronics",     "NASDAQ", "USA"),
    ("MSFT", "Microsoft Corporation","Technology",    "Software",                 "NASDAQ", "USA"),
    ("NVDA", "NVIDIA Corporation",   "Technology",    "Semiconductors",           "NASDAQ", "USA"),
    ("META", "Meta Platforms Inc.",  "Technology",    "Internet & Social Media",  "NASDAQ", "USA"),
    ("AMZN", "Amazon.com Inc.",      "Technology",    "E-Commerce",               "NASDAQ", "USA"),
    ("JPM",  "JPMorgan Chase & Co.", "Finance",       "Banking",                  "NYSE",   "USA"),
    ("GS",   "Goldman Sachs Group",  "Finance",       "Investment Banking",       "NYSE",   "USA"),
    ("V",    "Visa Inc.",            "Finance",       "Payments",                 "NYSE",   "USA"),
    ("MA",   "Mastercard Inc.",      "Finance",       "Payments",                 "NYSE",   "USA"),
    ("PFE",  "Pfizer Inc.",          "Healthcare",    "Pharmaceuticals",          "NYSE",   "USA"),
    ("JNJ",  "Johnson & Johnson",    "Healthcare",    "Pharmaceuticals",          "NYSE",   "USA"),
    ("XOM",  "Exxon Mobil Corp.",    "Energy",        "Oil & Gas",                "NYSE",   "USA"),
    ("CVX",  "Chevron Corporation",  "Energy",        "Oil & Gas",                "NYSE",   "USA"),
    ("WMT",  "Walmart Inc.",         "Retail",        "Discount Retail",          "NYSE",   "USA"),
    ("COST", "Costco Wholesale",     "Retail",        "Warehouse Retail",         "NASDAQ", "USA"),
    ("KO",   "Coca-Cola Company",    "Consumer Goods","Beverages",                "NYSE",   "USA"),
]

if __name__ == "__main__":
    for c in COMPANIES:
        print(c)
