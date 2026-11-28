# Source-to-target mapping

| Source extract | Source columns | Reporting field | Rule |
| --- | --- | --- | --- |
| Job planning lines | PlanningLineNo | Entry ID in staging and exceptions | Required and unique within budget. Keep the first occurrence. |
| Job ledger entries | EntryNo | Entry ID in staging and exceptions | Required and unique within actuals. Keep the first occurrence. |
| Both | JobNo | fact_cost.project_key | Must match dim_project.project_key. |
| Planning / ledger | BudgetPeriod / PostingPeriod | fact_cost.period_key | Must match a loaded month in dim_period. |
| Both | CostType | fact_cost.category_key | L is Labour. M is Material. Other keys are quarantined. |
| Job planning lines | BudgetCents | fact_cost.budget_cents | Sum accepted whole, nonnegative pence. |
| Job ledger entries | CostCents | fact_cost.actual_cents | Sum accepted whole pence. Negative actuals can represent credits. |
| Both | Source row and scenario | dq_exception | Preserve CSV line number starting at 2 and the first applicable validation rule. |
| Project, period and category master extracts | Columns with matching names | dim_project, dim_period, dim_category | Primary keys enforce uniqueness. |
| Refresh process | UTC run times, status, counts and detail | refresh_run | One row per attempt. The run ID links to quarantined entries. |

The cost fact uses the combined grain of project, posting month and labour/material category. Budget and actual rows are aggregated independently to this grain via conditional sums. Accepted input amounts and counts are reconciled to the fact before commit.

To handle a discrepancy, select the refresh run, identify the source and entry ID, correct the source record, and rerun the SQL pipeline. The next successful snapshot excludes repaired rows from the new exception queue. Previous runs and their exceptions remain available for audit. A fatal error rolls back the warehouse data and logs the failed attempt.
