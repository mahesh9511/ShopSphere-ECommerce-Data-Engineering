# ShopSphere - End-to-End E-Commerce Data Engineering Platform

A portfolio project on Microsoft Fabric using a medallion architecture. ShopSphere is a fictional company and **all data is synthetic**.

![Architecture](architecture/architecture.png)

## What it shows
- **Incremental loading** with a watermark kept in an audit table, so a rerun never reprocesses a batch
- **Delta MERGE, CDC and SCD Type 2** for customers and products
- **Data quality**: bad rows go to a quarantine table with a reason; 35 automated checks on the Gold layer
- **Parameterised pipeline** with a ForEach loop, retries, failure logging and a conditional Gold build
- **Star schema** in the Lakehouse (Gold) and in a Fabric Warehouse, with 27 analytics queries and views
- **Power BI** report in Import mode: 25 relationships, 38 DAX measures, 5 pages

## Results at a glance
| Metric | Value |
| --- | --- |
| Source datasets | 13 (about 530,000 clean rows plus daily change batches) |
| Gold tables | 13 (6 dimensions, 7 facts) |
| Gold checks | 35, all passing |
| Net revenue (synthetic) | 10,121,702.65 |
| Analytics queries | 27 |
| Power BI | 5 pages, 38 measures |

## Report pages
| Executive Overview | Products and Sales |
| --- | --- |
| ![](documentation/images/Executive%20Overview.png) | ![](documentation/images/Products%20and%20Sales.png) |

| Customers | Operations | Marketing and Web |
| --- | --- | --- |
| ![](documentation/images/Customers.png) | ![](documentation/images/Operations.png) | ![](documentation/images/Marketing%20and%20Web.png) |

## Repository layout
| Folder | Contents |
| --- | --- |
| `data_generation/` | Python generator (fixed seed 42), defects, daily batches, validation |
| `datasets/` | Small samples only. Full files are not stored in Git |
| `notebooks/` | `setup` (nb_00), `bronze` (nb_01), `silver` (nb_10, nb_11), `gold` (nb_20), `pipeline` (nb_30, nb_31) |
| `warehouse/sql/` | Scripts 01 to 06: tables, load, validation, 27 queries, views, type check |
| `powerbi/` | Theme, DAX measures, and the report if it fits in Git |
| `architecture/` | Architecture diagram |
| `documentation/` | Requirements, data dictionary, Gold model, pipeline, Warehouse, Power BI, testing, interview notes |

## How to run it
1. Generate the data: `python -m venv .venv`, activate it, `pip install -r data_generation\requirements.txt`, `python data_generation\generate_data.py`.
2. Create a Fabric workspace, the lakehouse `lh_shopsphere` and the warehouse `wh_shopsphere`.
3. Upload the generated folders to the lakehouse Files area and import the notebooks.
4. Run `nb_00`, then the pipeline `pl_shopsphere_daily` (parameter `max_batches`).
5. Run the Warehouse scripts in order, then open the Power BI report against the Warehouse.

Fabric items are created by hand in the portal. The notebooks and SQL in this repository are copies of what was run there, and they do not deploy automatically.

## Documents
[Requirements](documentation/business_requirements.md) · [Architecture](architecture/architecture.md) · [Data dictionary](documentation/data_dictionary.md) · [Gold model](documentation/gold_data_model.md) · [Pipeline](documentation/pipeline_design.md) · [Warehouse](documentation/warehouse_design.md) · [Power BI](documentation/powerbi_design.md) · [Testing](documentation/testing_and_evidence.md) · [Interview guide](documentation/interview_guide.md) · [Concepts](documentation/concepts_learned.md)

## Limits
- Synthetic data, small scale. A full Gold rebuild is fine here and would need an incremental design at larger scale.
- The Fabric trial ends in January 2027, so the screenshots in `documentation/images/` are the evidence of the runs.
- No credentials or connection strings are stored in this repository.

## Stack
Microsoft Fabric (Lakehouse, Warehouse, Data Pipelines, Notebooks), PySpark, Delta Lake, T-SQL, Power BI and DAX, Python, Git.
