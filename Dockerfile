# One image serves two purposes in docker-compose.yml:
#   - the "etl" service runs run_pipeline.sh once and exits
#   - the "dashboard" service runs `streamlit run dashboard/app.py` continuously
# Same codebase, same dependencies -- just a different command per service,
# which keeps this simple for a single-EC2 deployment (no need to maintain
# two separate images/Dockerfiles for one small project).

FROM python:3.11-slim

# psycopg2-binary needs libpq at runtime; build-essential covers anything
# statsmodels/numpy might need to compile on an architecture without wheels.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq-dev \
        gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x run_pipeline.sh

# Default command -- overridden by the "dashboard" service in docker-compose.yml
CMD ["./run_pipeline.sh"]
