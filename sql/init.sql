CREATE TABLE IF NOT EXISTS exchange_rates (
    rate_date        DATE           NOT NULL,
    base_currency    CHAR(3)        NOT NULL,
    target_currency  CHAR(3)        NOT NULL,
    rate             NUMERIC(18, 6) NOT NULL CHECK (rate > 0),
    loaded_at        TIMESTAMPTZ    NOT NULL DEFAULT now(),
    PRIMARY KEY (rate_date, base_currency, target_currency)
);
