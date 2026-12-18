# Resume and LinkedIn text

Use only what you can explain in an interview. Delete any line you cannot defend.

## Resume entry
**ShopSphere - End-to-End E-Commerce Data Engineering Platform** | Microsoft Fabric, PySpark, Delta Lake, T-SQL, Power BI | GitHub link
- Built a medallion (Bronze, Silver, Gold) lakehouse on Microsoft Fabric for 13 synthetic e-commerce datasets (about 530,000 rows) generated with Python, with deliberate data defects and daily change batches.
- Implemented watermark-based incremental loading, Delta MERGE, CDC processing and SCD Type 2 history for customers and products in PySpark.
- Created a data quality layer: a quarantine table for rejected rows and 35 automated Gold checks (keys, duplicates, orphans, NULL flags, totals).
- Orchestrated the load with a parameterised Fabric Data Pipeline using a ForEach loop, retries, failure logging and a conditional Gold build, tested with four scenarios including a forced failure.
- Designed a 13-table star schema with hash surrogate keys and an unknown member; loaded it into a Fabric Warehouse and wrote 27 T-SQL analytics queries and views.
- Built a five-page Power BI report (Import mode, 25 relationships, 38 DAX measures including time intelligence); reconciled report totals with SQL results.

## One-line version
Fabric lakehouse and warehouse project with incremental loads, CDC, SCD2, data quality checks, a parameterised pipeline and a Power BI report on synthetic e-commerce data.

## LinkedIn project description
I built ShopSphere, an end-to-end data engineering project on Microsoft Fabric using synthetic e-commerce data. Daily files move through Bronze, Silver and Gold layers with incremental loading, Delta MERGE, CDC and SCD Type 2. A parameterised pipeline handles retries and logging. The Gold star schema is also loaded into a Fabric Warehouse with 27 T-SQL queries, and a five-page Power BI report with 38 DAX measures sits on top. All numbers were reconciled between layers. Code and documentation are on GitHub (link). Everything is synthetic data.

Skills: Microsoft Fabric, PySpark, Delta Lake, SQL, Power BI, DAX, Data Modeling, Data Quality, Git

## Short post (optional)
Finished my ShopSphere data engineering project on Microsoft Fabric. The part that taught me the most was not the happy path: a NULL flag that only showed up when I wrote a view, a TRUNCATE blocked by a foreign key, and a pipeline that failed on purpose so I could prove the retry and failure logging worked. Repo and report screenshots are on GitHub (link). All data is synthetic.
