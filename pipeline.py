"""Build the SQLite reporting model and export CSVs and the browser demo."""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
DIMENSIONS = ("dim_project", "dim_period", "dim_category")
TABLES = (*DIMENSIONS, "fact_cost", "refresh_run", "dq_exception")
SOURCES = {
    "Budget": ("job_planning_lines.csv", ("PlanningLineNo", "JobNo", "BudgetPeriod", "CostType", "BudgetCents")),
    "Actual": ("job_ledger_entries.csv", ("EntryNo", "JobNo", "PostingPeriod", "CostType", "CostCents")),
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_csv(path, expected=None):
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.reader(file)
        header = tuple(next(reader, ()))
        if expected and header != expected:
            raise ValueError(f"{path.name} has unexpected headers")
        rows = list(reader)
        if not header or any(len(row) != len(header) for row in rows):
            raise ValueError(f"{path.name} contains a malformed CSV row")
    return rows


def refresh(db, source):
    db.executescript((ROOT / "sql/00_schema.sql").read_text())
    run = db.execute("INSERT INTO refresh_run (started_utc, status) VALUES (?, 'Running')", (now(),)).lastrowid
    db.commit()
    try:
        staged = []
        for scenario, (filename, header) in SOURCES.items():
            for line, values in enumerate(read_csv(source / filename, header), start=2):
                staged.append((scenario, line, *[value.strip() for value in values]))
        db.execute("DROP VIEW IF EXISTS temp.checked")
        db.execute("DROP TABLE IF EXISTS temp.stage")
        with db:
            db.execute("DELETE FROM fact_cost")
            for table in DIMENSIONS:
                fields = tuple(col[1] for col in db.execute(f"PRAGMA table_info({table})"))
                db.execute(f"DELETE FROM {table}")
                placeholders = ", ".join("?" for _ in fields)
                db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", read_csv(source / f"{table}.csv", fields))
            db.execute("""CREATE TEMP TABLE stage (
                scenario TEXT, source_row INTEGER, entry_id TEXT, project_key TEXT,
                period_key TEXT, category_key TEXT, amount_cents TEXT
            )""")
            db.executemany("INSERT INTO stage VALUES (?, ?, ?, ?, ?, ?, ?)", staged)
            # Execute separately so SQLite keeps the warehouse changes in this transaction.
            sql = (ROOT / "sql/01_transform.sql").read_text()
            for statement in sql.split(";"):
                if statement.strip():
                    db.execute(statement, {"run_id": run})
            rejected = db.execute("SELECT count(*) FROM dq_exception WHERE run_id=?", (run,)).fetchone()[0]
            expected = db.execute("""SELECT count(*),
                coalesce(sum(CASE WHEN scenario='Budget' THEN CAST(amount_cents AS INTEGER) ELSE 0 END),0),
                coalesce(sum(CASE WHEN scenario='Actual' THEN CAST(amount_cents AS INTEGER) ELSE 0 END),0)
                FROM checked WHERE rule IS NULL""").fetchone()
            rolled_up = db.execute("""SELECT coalesce(sum(budget_entries+actual_entries),0),
                coalesce(sum(budget_cents),0), coalesce(sum(actual_cents),0) FROM fact_cost""").fetchone()
            if expected != rolled_up or len(staged) != expected[0] + rejected or not expected[0]:
                raise ValueError("Source and fact reconciliation failed, or there are no accepted entries")
            facts = db.execute("SELECT count(*) FROM fact_cost").fetchone()[0]
            db.execute("""UPDATE refresh_run SET finished_utc=?, status=?, source_rows=?,
                accepted_rows=?, rejected_rows=?, fact_rows=?, detail=? WHERE run_id=?""",
                (now(), "Succeeded with exceptions" if rejected else "Succeeded", len(staged),
                 expected[0], rejected, facts, "Accepted counts and amounts reconcile to the warehouse.", run))
    except (OSError, ValueError, sqlite3.Error) as error:
        db.execute("UPDATE refresh_run SET finished_utc=?, status='Failed', detail=? WHERE run_id=?", (now(), str(error), run))
        db.commit()
        print(f"Refresh {run} failed: {error}")
        return False
    print(f"Refresh {run}: {expected[0]} accepted, {rejected} quarantined, {facts} reporting rows")
    return True


def export(db, output):
    output.mkdir(parents=True, exist_ok=True)
    data = {}
    for table in TABLES:
        cursor = db.execute(f"SELECT * FROM {table} ORDER BY " + ("run_id DESC" if table in {"refresh_run", "dq_exception"} else "1, 2"))
        fields = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        with (output / f"{table}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(fields)
            writer.writerows(rows)
        data[table] = [dict(zip(fields, row)) for row in rows]
    if not data["fact_cost"]:
        raise ValueError("Run a successful refresh before exporting the reporting model")
    (output / "demo-data.js").write_text("window.REPORT_DATA = " + json.dumps(data, ensure_ascii=True) + ";\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "source")
    parser.add_argument("--db", type=Path, default=ROOT / "reporting/warehouse.sqlite")
    parser.add_argument("--output", type=Path, default=ROOT / "reporting")
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(args.db) as database:
        success = refresh(database, args.source)
        if database.execute("SELECT count(*) FROM fact_cost").fetchone()[0]:
            export(database, args.output)
    raise SystemExit(0 if success else 1)
