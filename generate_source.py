"""Create deterministic, fictional ERP extracts with known validation exceptions."""
import csv
from pathlib import Path
from random import Random

SOURCE = Path(__file__).resolve().parent / "source"
PROJECTS = [
    ("P101", "Northgate Offices", "Asha Patel", "Commercial"),
    ("P102", "Riverside Apartments", "Daniel Reed", "Residential"),
    ("P103", "Westfield Health Centre", "Maya Shah", "Healthcare"),
    ("P104", "Harbour Point Fit-Out", "Lucas Green", "Commercial"),
    ("P105", "Station Quarter", "Asha Patel", "Commercial"),
    ("P106", "Oak Mill Residences", "Daniel Reed", "Residential"),
]
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun")


def write(name, header, rows):
    with (SOURCE / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


if __name__ == "__main__":
    SOURCE.mkdir(exist_ok=True)
    rng = Random(91)
    periods = [f"2026-{i:02d}" for i in range(1, 7)]
    write("dim_project.csv", ("project_key", "project_name", "manager", "sector"), PROJECTS)
    write("dim_period.csv", ("period_key", "month_start", "period_label"),
          [(period, period + "-01", f"{month} 2026") for period, month in zip(periods, MONTHS)])
    write("dim_category.csv", ("category_key", "category_name"), [("L", "Labour"), ("M", "Material")])
    budgets, actuals = [], []
    for index, (project, *_details) in enumerate(PROJECTS):
        for month, period in enumerate(periods):
            for category in ("L", "M"):
                amount = (26000 + index * 2400 + month * 3100 + rng.randrange(-4800, 5400)) * 100
                budgets.append((f"B{len(budgets)+1:03d}", project, period, category, amount))
                factor = [1.12, .97, 1.19, 1.04, .92, 1.08][index] + rng.uniform(-.12, .09)
                actual = round(amount * factor)
                first = round(actual * .58)
                actuals.extend([
                    (f"A{len(actuals)+1:03d}", project, period, category, first),
                    (f"A{len(actuals)+2:03d}", project, period, category, actual - first),
                ])
    actuals.extend([actuals[0], ("A900", "P999", periods[0], "L", 50000),
                    ("A901", "P101", "2026-13", "M", 27000), ("A902", "P102", periods[2], "M", "bad")])
    budgets.append(("B900", "P103", periods[3], "Z", 120000))
    write("job_planning_lines.csv", ("PlanningLineNo", "JobNo", "BudgetPeriod", "CostType", "BudgetCents"), budgets)
    write("job_ledger_entries.csv", ("EntryNo", "JobNo", "PostingPeriod", "CostType", "CostCents"), actuals)
