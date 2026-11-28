PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_project (
    project_key TEXT PRIMARY KEY,
    project_name TEXT NOT NULL,
    manager TEXT NOT NULL,
    sector TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_period (
    period_key TEXT PRIMARY KEY,
    month_start TEXT NOT NULL,
    period_label TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_category (
    category_key TEXT PRIMARY KEY,
    category_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fact_cost (
    project_key TEXT NOT NULL REFERENCES dim_project,
    period_key TEXT NOT NULL REFERENCES dim_period,
    category_key TEXT NOT NULL REFERENCES dim_category,
    budget_cents INTEGER NOT NULL,
    actual_cents INTEGER NOT NULL,
    budget_entries INTEGER NOT NULL,
    actual_entries INTEGER NOT NULL,
    PRIMARY KEY (project_key, period_key, category_key)
);
CREATE TABLE IF NOT EXISTS refresh_run (
    run_id INTEGER PRIMARY KEY,
    started_utc TEXT NOT NULL,
    finished_utc TEXT,
    status TEXT NOT NULL CHECK (status IN ('Succeeded', 'Succeeded with exceptions', 'Failed', 'Running')),
    source_rows INTEGER,
    accepted_rows INTEGER,
    rejected_rows INTEGER,
    fact_rows INTEGER,
    detail TEXT
);
CREATE TABLE IF NOT EXISTS dq_exception (
    run_id INTEGER NOT NULL REFERENCES refresh_run,
    scenario TEXT NOT NULL,
    source_row INTEGER NOT NULL,
    entry_id TEXT NOT NULL,
    project_key TEXT NOT NULL,
    period_key TEXT NOT NULL,
    category_key TEXT NOT NULL,
    amount_cents TEXT NOT NULL,
    rule TEXT NOT NULL,
    PRIMARY KEY (run_id, scenario, source_row)
);
