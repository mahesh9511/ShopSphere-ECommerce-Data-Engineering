# Warehouse design (wh_shopsphere) and SQL analytics

The Fabric Warehouse `wh_shopsphere` is the **serving layer**: the Gold star schema, copied from the Lakehouse into
Warehouse tables with explicit data types and keys, then queried with T-SQL and connected to Power BI.

## Why a Warehouse when Gold already exists in the Lakehouse?

| Question | Lakehouse Gold (Delta) | Warehouse |
| --- | --- | --- |
| Built and transformed with | PySpark notebooks | T-SQL |
| Best for | big transformations, data engineering | analysts, SQL tools, BI, row-level and object permissions |
| Schema | inferred from Spark | declared by us (types, keys) |
| Used here for | building the model (SCD2, surrogate keys, checks) | serving it: queries, views, Power BI |

The same data is stored once in OneLake as Delta. The Warehouse copy exists so that the serving layer has a declared,
documented schema and a SQL surface that analysts and Power BI use. A real project can also read Gold in place through
the Lakehouse SQL endpoint; the copy is a design choice to show both skills, and it is rebuilt from Gold in about a minute.

## Flow

```
lh_shopsphere.gold (Delta, built by nb_20)  --INSERT ... SELECT (cross-database, three-part names)-->  wh_shopsphere.dbo (tables)
                                                                                                         |-- 04 analytics queries (T-SQL)
                                                                                                         |-- 05 reporting views
                                                                                                         '-- Power BI semantic model (Phase 9)
```

## Scripts (`warehouse/sql/`, run in this order)

| Script | What it does |
| --- | --- |
| `01_create_tables.sql` | drops and creates the 13 tables with explicit types; adds primary and foreign keys as `NOT ENFORCED` |
| `02_load_from_lakehouse.sql` | `DELETE` then `INSERT ... SELECT` from `lh_shopsphere.gold.*`, dimensions first, then facts |
| `03_validate_load.sql` | row counts and money totals compared with the Lakehouse; 25 orphan-key checks; every row must say OK |
| `04_analytics_queries.sql` | 27 business queries (catalogue below) |
| `05_views.sql` | `vw_customer_current`, `vw_product_current`, `vw_monthly_kpis` |

`01` and `02` are generated from the real Gold schemas by `generate_sql.py`, so no column name or type is typed by hand.

## Design decisions
- **Keys are `NOT ENFORCED`.** Fabric Warehouse accepts primary and foreign keys only in that form. They document the
  model and help the optimiser and Power BI, but they do not reject bad rows, so `03_validate_load.sql` checks orphans.
- **`DELETE`, not `TRUNCATE`, to empty a table.** Fabric refuses `TRUNCATE` on a table that a foreign key points to, even a `NOT ENFORCED` one (error 4712). Found by running the load in Fabric.
- **Full reload, not incremental.** About 600,000 rows in total; a reload is quick and cannot drift from Gold. At
  larger volumes this becomes a partitioned or `MERGE`-based incremental load.
- **Strings are `VARCHAR(n)`** sized at three times the longest value seen; the load fails loudly instead of cutting data.
- **Flags are `BIT` and never NULL.** (A NULL flag made `is_deleted = 0` filters drop every current customer; the Gold
  build now fills the flag and a check enforces it.)

## Query catalogue

| # | Business question | Techniques |
| --- | --- | --- |
| Q01 | Headline KPIs: revenue, orders, units, AOV, margin | conditional aggregation, `NULLIF` |
| Q02 | Monthly revenue and month-over-month growth | CTE, `LAG` |
| Q03 | Category and subcategory revenue with share of total | window over an aggregate |
| Q04 | Top 10 products | `TOP`, grouping across SCD2 versions |
| Q05 | Top 15 states | joins, `TOP` |
| Q06 | Weekday versus weekend revenue | date dimension |
| Q07 | Year-to-date cumulative revenue | running `SUM OVER (PARTITION BY ... ROWS ...)` |
| Q08 | Return on ad spend by marketing channel | CTE, ratio, unknown-member filter |
| Q09 | Does heavier discounting cost margin? | `CASE` banding |
| Q10 | Revenue by loyalty tier at order time | SCD2 point-in-time join |
| Q11 | Top 10 customers by lifetime revenue | aggregate across versions |
| Q12 | RFM customer segmentation | `NTILE`, `DATEDIFF`, multi-step CTEs |
| Q13 | Cohort retention matrix | cohort logic, self-join of a CTE |
| Q14 | New versus returning customers per month | first-seen logic |
| Q15 | Customers with several versions and the orders under each | SCD2 history, `ROW_NUMBER` |
| Q16 | Revenue on older customer versions | proves point-in-time facts |
| Q17 | Biggest list-price changes | `LAG` over product versions |
| Q18 | Return rate by category | two CTEs, left join |
| Q19 | ABC / Pareto analysis of products | cumulative share, window `SUM` |
| Q20 | Products below reorder level now | latest row per group (`ROW_NUMBER`) |
| Q21 | Payment success rate by method | conditional aggregation |
| Q22 | Why payments fail | share of total |
| Q23 | Carrier on-time performance | `AVG` with `CAST` to avoid integer averages |
| Q24 | Orders and cancellation rate per month | grouping on the date dimension |
| Q25 | Web funnel by device | pivot with `CASE` |
| Q26 | Seller leaderboard | `DENSE_RANK` |
| Q27 | Order revenue equals line revenue | reconciliation query |

## How this was tested
The scripts were parsed as T-SQL and run on a local DuckDB copy of the Gold data (0 errors; the load, count, money and
orphan checks all returned OK). Fabric-specific behaviour (cross-database reads, `NOT ENFORCED` keys, the editor) is
confirmed only by running the scripts in Fabric; see the run screenshots.

## Limits
- Synthetic data, one trial capacity; no concurrency or cost tuning was done.
- No row-level security yet.
- The Warehouse copy is not refreshed by the pipeline; rerun `02` and `03` after the pipeline finishes (a pipeline
  Script or Stored procedure activity is the natural next step).
