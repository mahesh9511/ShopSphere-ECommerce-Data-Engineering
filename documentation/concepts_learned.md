# Concepts learned

| Area | Concepts |
| --- | --- |
| Architecture | Medallion layers, landing zone, quarantine, audit schema |
| Ingestion | Incremental loading, watermark, idempotent reruns, schema evolution, corrupt and repeated files |
| Delta Lake | MERGE, append vs overwrite, tables vs files, transaction log |
| History | CDC (insert, update, delete), SCD Type 1 vs Type 2, effective dates, current flag |
| Modelling | Facts and dimensions, grain, surrogate keys, unknown member, star schema, foreign keys that are not enforced |
| Data quality | Rules, quarantine, automated checks, reconciliation across layers |
| Orchestration | Pipeline parameters, ForEach, dependencies (on success, on fail), retries, logging |
| Warehouse SQL | T-SQL differences (TOP, NOT ENFORCED keys, DELETE vs TRUNCATE), cross-database reads, views, window functions |
| Power BI | Import vs DirectQuery, relationships and cardinality, date table, DAX measures, CROSSFILTER, time intelligence, theme and layout |
| Engineering habits | Testing each layer, comparing numbers, small data first, Git for notebooks and SQL, no secrets in the repo |
