# Architecture (design)

```mermaid
flowchart TD
    A[Python data generator] --> B[Lakehouse Files: landing]
    B --> C[Bronze: raw, append only]
    C --> D[Silver: cleaned, MERGE, CDC, SCD2]
    C -.rejected rows.-> Q[Quarantine]
    D --> E[Gold: facts and dimensions]
    E --> F[Fabric Warehouse]
    F --> G[Power BI]
```

A parameterised Fabric pipeline will orchestrate the steps. The `audit` schema will hold run logs, watermarks and data quality results.

| Item | Name |
| --- | --- |
| Workspace | ShopSphere |
| Lakehouse | lh_shopsphere (bronze, silver, gold, quarantine, audit) |
| Warehouse | wh_shopsphere |
| Spark pool | pool_small (Small, 1 node), high concurrency on |
