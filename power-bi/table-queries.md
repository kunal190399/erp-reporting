# Power Query table definitions

Create a blank query named for each heading. Paste the corresponding expression in Advanced Editor with an initial `=` if editing the formula bar.

### dim_project

```powerquery
ImportReportingTable("dim_project.csv", {
    {"project_key", type text}, {"project_name", type text},
    {"manager", type text}, {"sector", type text}
})
```

### dim_period

```powerquery
ImportReportingTable("dim_period.csv", {
    {"period_key", type text}, {"month_start", type date}, {"period_label", type text}
})
```

### dim_category

```powerquery
ImportReportingTable("dim_category.csv", {
    {"category_key", type text}, {"category_name", type text}
})
```

### fact_cost

```powerquery
ImportReportingTable("fact_cost.csv", {
    {"project_key", type text}, {"period_key", type text}, {"category_key", type text},
    {"budget_cents", Int64.Type}, {"actual_cents", Int64.Type},
    {"budget_entries", Int64.Type}, {"actual_entries", Int64.Type}
})
```

### refresh_run

```powerquery
ImportReportingTable("refresh_run.csv", {
    {"run_id", Int64.Type}, {"started_utc", type text}, {"finished_utc", type text},
    {"status", type text}, {"source_rows", Int64.Type}, {"accepted_rows", Int64.Type},
    {"rejected_rows", Int64.Type}, {"fact_rows", Int64.Type}, {"detail", type text}
})
```

### dq_exception

```powerquery
ImportReportingTable("dq_exception.csv", {
    {"run_id", Int64.Type}, {"scenario", type text}, {"source_row", Int64.Type},
    {"entry_id", type text}, {"project_key", type text}, {"period_key", type text},
    {"category_key", type text}, {"amount_cents", type text}, {"rule", type text}
})
```
