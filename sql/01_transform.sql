-- Validate staged ERP records and create the dimensional reporting tables.
CREATE TEMP VIEW checked AS
WITH ranked AS (
    SELECT *, row_number() OVER (PARTITION BY scenario, entry_id ORDER BY source_row) AS occurrence
    FROM stage
)
SELECT *,
    CASE
        WHEN trim(entry_id) = '' THEN 'MISSING_ENTRY_ID'
        WHEN occurrence > 1 THEN 'DUPLICATE_ENTRY'
        WHEN project_key NOT IN (SELECT project_key FROM dim_project) THEN 'UNKNOWN_PROJECT'
        WHEN period_key NOT IN (SELECT period_key FROM dim_period) THEN 'INVALID_PERIOD'
        WHEN category_key NOT IN (SELECT category_key FROM dim_category) THEN 'UNKNOWN_CATEGORY'
        WHEN trim(amount_cents) = '' OR CAST(CAST(amount_cents AS INTEGER) AS TEXT) <> amount_cents
            THEN 'INVALID_AMOUNT'
        WHEN scenario = 'Budget' AND CAST(amount_cents AS INTEGER) < 0 THEN 'NEGATIVE_BUDGET'
    END AS rule
FROM ranked;

INSERT INTO dq_exception
SELECT :run_id, scenario, source_row, entry_id, project_key, period_key, category_key, amount_cents, rule
FROM checked WHERE rule IS NOT NULL;

DELETE FROM fact_cost;
INSERT INTO fact_cost
SELECT
    project_key, period_key, category_key,
    SUM(CASE WHEN scenario = 'Budget' THEN CAST(amount_cents AS INTEGER) ELSE 0 END),
    SUM(CASE WHEN scenario = 'Actual' THEN CAST(amount_cents AS INTEGER) ELSE 0 END),
    SUM(scenario = 'Budget'),
    SUM(scenario = 'Actual')
FROM checked WHERE rule IS NULL
GROUP BY project_key, period_key, category_key;
