"""Daily exchange-rate ETL: API -> pandas -> PostgreSQL."""
import logging
import os
import sys
from datetime import datetime, timezone

import pandas as pd
import psycopg2
import requests
from dotenv import load_dotenv
from psycopg2.extras import execute_values

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("pipeline.log")],
)
log = logging.getLogger("fx_pipeline")

API_URL = "https://open.er-api.com/v6/latest/{base}"
BASE_CURRENCY = "USD"
TARGETS = ["EUR", "TND", "GBP", "CAD", "CHF", "SAR", "AED", "JPY"]


def extract(base: str = BASE_CURRENCY) -> dict:
    """Fetch the latest rates from the API."""
    log.info("Extracting rates for base %s", base)
    response = requests.get(API_URL.format(base=base), timeout=15)
    response.raise_for_status()
    data = response.json()
    if data.get("result") != "success":
        raise ValueError(f"API returned an error: {data}")
    return data


def transform(data: dict, targets: list = TARGETS) -> pd.DataFrame:
    """Clean the raw API payload into a tidy table."""
    df = pd.DataFrame(list(data["rates"].items()), columns=["target_currency", "rate"])
    df = df[df["target_currency"].isin(targets)].copy()
    df["rate"] = pd.to_numeric(df["rate"], errors="coerce")
    df = df.dropna(subset=["rate"])
    df = df[df["rate"] > 0]
    df = df.drop_duplicates(subset=["target_currency"])
    df["base_currency"] = data["base_code"]
    df["rate_date"] = datetime.fromtimestamp(
        data["time_last_update_unix"], tz=timezone.utc
    ).date()
    df = df[["rate_date", "base_currency", "target_currency", "rate"]]
    log.info("Transformed %d rows", len(df))
    return df.reset_index(drop=True)


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def load(df: pd.DataFrame) -> int:
    """Upsert rows so re-running the pipeline never creates duplicates."""
    rows = [
        (r.rate_date, r.base_currency, r.target_currency, float(r.rate))
        for r in df.itertuples(index=False)
    ]
    sql = """
        INSERT INTO exchange_rates (rate_date, base_currency, target_currency, rate)
        VALUES %s
        ON CONFLICT (rate_date, base_currency, target_currency)
        DO UPDATE SET rate = EXCLUDED.rate, loaded_at = now()
    """
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:  # commits on success, rolls back on error
            execute_values(cur, sql, rows)
    finally:
        conn.close()
    log.info("Loaded %d rows into exchange_rates", len(rows))
    return len(rows)


def main() -> None:
    try:
        raw = extract()
        clean = transform(raw)
        load(clean)
        log.info("Pipeline finished successfully")
    except Exception:
        log.exception("Pipeline failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
