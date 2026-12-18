# Architecture

![ShopSphere architecture](architecture.png)

```mermaid
flowchart LR
    G[Python data generator] --> L[Lakehouse Files: landing]
    L --> B[Bronze: raw, append only]
    B --> S[Silver: clean, MERGE, CDC, SCD2]
    B -.rejected rows.-> Q[quarantine]
    S --> GD[Gold: star schema, 13 tables]
    GD --> W[Fabric Warehouse wh_shopsphere]
    W --> P[Power BI]
    O[Pipeline pl_shopsphere_daily] -.orchestrates and logs.-> B
```

## Layers
| Layer | Where | What it does |
| --- | --- | --- |
| Landing | Lakehouse Files | Daily folders `batch_date=YYYY-MM-DD` with CSV files |
| Bronze | `lh_shopsphere.bronze` | Raw copy plus load metadata, append only, schema evolution allowed |
| Silver | `lh_shopsphere.silver` | Cleaned, typed, de-duplicated, Delta MERGE, CDC applied, SCD Type 2 history for customers and products |
| Quarantine | `lh_shopsphere.quarantine` | Rows that failed quality rules, kept with the reason |
| Gold | `lh_shopsphere.gold` | Star schema: 5 dimensions plus date, 7 facts, surrogate keys, unknown member (-1) |
| Audit | `lh_shopsphere.audit` | `pipeline_log` (also used as the watermark), data quality results |
| Warehouse | `wh_shopsphere` | Same star schema in T-SQL, views, 27 analytics queries |
| Reporting | Power BI (Import mode) | 25 relationships, 38 DAX measures, 5 pages |

## Orchestration
`pl_shopsphere_daily` has one parameter, `max_batches`. `nb_30_find_batches` reads the audit log to find batches that were not loaded yet. A sequential ForEach runs Bronze, Silver CDC and SCD2, Silver clean and a log step for each batch. If the loop failed, a failure step is logged and the run ends as Failed. If it succeeded and there was at least one new batch, the Gold build runs. Every activity has 2 retries, 60 seconds apart.

## Key design decisions
- **Gold is rebuilt in full** each time (about 600,000 rows). It is cheap, repeatable and easy to check, so no incremental Gold logic is needed.
- **Deterministic hash surrogate keys** so a rebuild gives the same keys.
- **Warehouse loads with DELETE then INSERT**, because TRUNCATE is blocked on tables that a foreign key references (even `NOT ENFORCED`).
- **Power BI Import mode**, so the report file still opens after the Fabric trial ends.
- **Only synthetic data**, with defects added on purpose so the quality framework has something to find.
