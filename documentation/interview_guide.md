# Interview guide

## 60-second explanation
"ShopSphere is an end-to-end data engineering project I built on Microsoft Fabric. I generated synthetic e-commerce data with Python, including bad data and daily change files. A Fabric pipeline loads each new day into Bronze, cleans it in Silver using Delta MERGE, applies CDC and keeps customer and product history with SCD Type 2. Gold is a star schema with 13 tables and 35 automated checks. I loaded the same model into a Fabric Warehouse, wrote 27 T-SQL analytics queries, and built a five-page Power BI report with 38 DAX measures. I checked the numbers at every layer, so the revenue figure is the same in Gold, the Warehouse and Power BI."

## Walk-through by layer
1. **Landing and Bronze:** daily folders, append only, load metadata, a corrupt file that fails on purpose and is logged.
2. **Silver:** type fixes, de-duplication, quarantine for bad rows, MERGE so reruns are safe.
3. **CDC and SCD2:** the change feed marks inserts, updates and deletes; history rows get `effective_start`, `effective_end` and `is_current`. Example: a customer who moved from Melbourne to Philadelphia has two rows.
4. **Gold:** surrogate keys from a hash so rebuilds are stable, an unknown member (-1) so facts never lose rows, 35 checks.
5. **Pipeline:** `nb_30` finds unloaded batches from the audit log; a ForEach runs them one at a time; retries; failures are logged; Gold runs only if there was new data.
6. **Warehouse and Power BI:** T-SQL star schema, Import-mode report, relationships, DAX.

## Questions you should be ready for
| Question | Short answer |
| --- | --- |
| Why medallion? | Raw data stays untouched in Bronze, so you can rebuild Silver and Gold when rules change |
| How do you avoid loading a batch twice? | The audit log is the watermark; `nb_30` only returns batches with no SUCCESS row, and MERGE is idempotent |
| What is SCD2 and why use it? | Keeps history of changes so old sales are linked to the customer's details at that time |
| Why a full Gold rebuild? | About 600,000 rows, so it is cheap and easy to verify. At larger scale I would make it incremental |
| What failed and how did you fix it? | NULL boolean flags in Gold (found by writing views): fixed with coalesce and a new check. TRUNCATE blocked by foreign keys: switched to DELETE |
| Why Import mode in Power BI? | The report still opens after the trial ends; DirectQuery would need a live capacity |
| Why is the CROSSFILTER BOTH in a measure? | To count customers through the sales fact without turning on both-way filtering for the whole model |
| How do you know the numbers are right? | Same totals compared across Gold, Warehouse queries and Power BI cards |
| What would you do next? | Incremental Gold, Git integration for Fabric items, alerting on pipeline failure |

## Honest limits to mention
Small synthetic data; Fabric trial; no production monitoring; items were created in the portal and saved to Git by hand.
