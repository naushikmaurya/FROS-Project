#!/usr/bin/env bash
# Runs the full FROS pipeline end-to-end, in the order documented in
# README.md. This is the "etl" service's command in docker-compose.yml --
# it runs once per `docker compose up` and exits; the "dashboard" service
# (same image, different command) is what stays running afterward.
set -euo pipefail

echo "=== Waiting for Postgres to accept connections ==="
# docker-compose's depends_on healthcheck already gates container START,
# but Postgres can take a few extra seconds after that to accept queries
# during first-time schema init -- this loop is a safety net for that gap.
until python3 -c "
import os, sys, time
from sqlalchemy import create_engine
url = os.environ.get('DATABASE_URL', 'postgresql+psycopg2://postgres:postgres@localhost:5432/fros')
try:
    create_engine(url).connect().close()
except Exception as e:
    sys.exit(1)
"; do
    echo "Postgres not ready yet, retrying in 2s..."
    sleep 2
done
echo "Postgres is ready."

echo ""
echo "=== Step 1-2: Generate + load synthetic base dataset ==="
cd /app/python/etl
python3 generate_financials.py
python3 generate_prices.py
python3 generate_macro.py
python3 load_to_postgres.py

echo ""
echo "=== Step 6-7: Pull + load real SEC data (skips gracefully if no network) ==="
cd /app/python/data_sources/sec
python3 build_real_dataset.py || echo "SEC pull failed or no network access -- continuing with synthetic data only."
python3 load_real_financials.py || echo "Skipping real-data load (build_real_dataset.py likely produced no output above)."

echo ""
echo "=== Step 8 (part 1): Validate the warehouse ==="
cd /app/python/validation
python3 data_validator.py

echo ""
echo "=== Step 3: Compute financial ratios + health scores ==="
cd /app/python/analytics
python3 ratio_engine.py

echo ""
echo "=== Step 9: Forecast backtesting + forward forecast ==="
cd /app/python/forecasting
python3 backtest.py
python3 forecast_future.py

echo ""
echo "=== Step 8 (part 2): Ground-truth validation against real SEC data ==="
cd /app/python/validation
python3 ground_truth_validator.py

echo ""
echo "=== Step 4: Generate research reports ==="
cd /app/python/reports
python3 report_generator.py

echo ""
echo "=== Pipeline complete. Dashboard container (if running) will now show this data. ==="
