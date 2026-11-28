# Business Central-Style Integration and Power BI Reporting

A fictional construction ERP reporting prototype using CSV extracts, SQLite SQL, a project-cost star schema and a Power BI Desktop build kit. The offline dashboard previews the same reporting exports and metrics.

## Demo

[Watch the captioned MP4 walkthrough](docs/media/walkthrough.mp4?raw=true)

![Project cost dashboard](docs/media/cost-performance.jpg)

![Refresh history and quarantined records](docs/media/refresh-quality.jpg)

![ERP-to-reporting architecture and cost star schema](docs/media/architecture.jpg)

## Run it

Open `index.html` in a browser. The offline preview uses the included reporting snapshot. To rebuild it, run these commands from the project directory using Python 3.11 or later.

```sh
python3 generate_source.py
python3 pipeline.py
```

The refresh writes `reporting/warehouse.sqlite`, six Power BI-ready CSVs and the browser data file. The bundled example includes 221 source rows, 216 accepted entries, five quarantined exceptions and 72 fact rows. All data, projects and people are fictional. The extracts illustrate ERP Job Planning Line and Job Ledger Entry concepts and can be replaced with mapped extracts for a real implementation.

## Build the Power BI report

Use Power BI Desktop on Windows.

1. Create a text parameter named `ReportingFolder` with the absolute Windows path to the `reporting` directory.
2. Create a blank query called `ImportReportingTable` and paste [the Power Query function](power-bi/import-reporting-table.pq) in Advanced Editor. Create and load the [six table queries](power-bi/table-queries.md).
3. In Model view, create single-direction one-to-many relationships from the three dimensions to `fact_cost` on matching keys. Create another from `refresh_run[run_id]` to `dq_exception[run_id]`. Leave the refresh tables disconnected from the project cost model. Sort `dim_period[period_label]` by `dim_period[month_start]`.
4. Create the [DAX measures](power-bi/measures.dax) one at a time. Format the money measures as GBP and the variance ratio as a percentage. Positive variance means actual spend is above budget.
5. Create a **Cost performance** page with project and cost type slicers, a range slicer on month start, total budget and actual cards, variance cards and a project matrix. Add a clustered column chart with month on its axis and budget and actual as values. Use cost category for the labour/material breakdown.
6. Create a **Refresh & quality** page with a single-select run slicer, the latest-run cards and tables for refresh history and exceptions. Add source row, entry ID and rule to the exceptions table so managers can trace the issue to the extract.
7. Compare totals and run counts against the included browser dashboard. A local Desktop refresh re-reads the reporting CSVs after the SQL pipeline runs.

The deliverable includes Power Query and DAX setup files. The dashboard shown in the screenshots and video is the browser preview. A native PBIX report and a scheduled Power BI Service refresh require configuration in the Microsoft environment.

## Integration notes

The [source-to-target mapping](docs/source-to-target.md) documents validation and grain. SQL is split into [schema](sql/00_schema.sql) and [transformation](sql/01_transform.sql). This is a full-snapshot refresh for small data volumes. Fixing a source error and refreshing replaces the fact snapshot while preserving run history. The orchestrator logs hard failures and retains the last committed warehouse snapshot. Extract and refresh scheduling, approved source connection credentials and access policy would be configured for deployment.

## Walk through a management decision

Filter to **Westfield Health Centre**, **Material**, and **May 2026**. Its material spend is £230,654 against £189,197 budget through May, an adverse variance of £41,457. Switch to **Refresh & quality** and select run 3 to see the validated snapshot and five quarantined records. Select run 2 to inspect the missing-extract failure.

[Power BI Desktop requirements](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop)
