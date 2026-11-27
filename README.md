# FX Rates ETL Pipeline

An automated ETL pipeline that pulls daily exchange rates from a public API,
cleans them with pandas, and loads them into PostgreSQL (running in Docker).

## Architecture

```
open.er-api.com  ->  extract (requests)  ->  transform (pandas)  ->  load (psycopg2)  ->  PostgreSQL
```

## Features
- Idempotent loads (upsert): running it twice the same day never duplicates data
- Data validation: drops nulls, non-numeric and non-positive rates
- Logging to console and `pipeline.log`, non-zero exit code on failure
- Unit tests for the transform step
- Fully containerized database

## Setup
```bash
git clone <your-repo-url> && cd fx-etl-pipeline
cp .env.example .env            # then edit the password
docker compose up -d
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m etl.pipeline
pytest
```

## Check the data
```bash
docker exec -it fx_postgres psql -U etl_user -d fx_warehouse \
  -c "SELECT * FROM exchange_rates ORDER BY target_currency;"
```

## Scheduling
Linux/macOS (cron): `0 8 * * * cd /path/to/project && .venv/bin/python -m etl.pipeline`
Windows: Task Scheduler running `.venv\Scripts\python.exe -m etl.pipeline` daily.

## Roadmap
- Migrate scheduling to Apache Airflow
- Add a dbt layer and dashboard (see the warehouse project)
