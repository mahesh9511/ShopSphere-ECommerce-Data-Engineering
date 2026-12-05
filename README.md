# ShopSphere - End-to-End E-Commerce Data Engineering Platform

A portfolio project on Microsoft Fabric using a medallion architecture. ShopSphere is a fictional company and all data is synthetic.

## Status
| Phase | State |
| --- | --- |
| 1. Requirements and architecture | Done |
| 2. Data generation | Done |
| 3. Fabric setup | Started: workspace, Lakehouse, schemas, Warehouse, Spark settings |
| 4-10. Bronze, Silver, Gold, pipelines, Warehouse SQL, Power BI, testing | Planned |

## Data
13 related datasets (about 530,000 clean rows) with controlled data quality defects and three daily change batches: incremental rows, a CDC feed, late arrivals, a new column, a repeated file and a corrupt file.

Generate it (Python 3.14 tested, fixed seed 42):

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r data_generation\requirements.txt
python data_generation\generate_data.py
```

Full files are not stored in Git. Small samples are in `datasets/sample`.

## Documents
- [Business requirements](documentation/business_requirements.md)
- [Architecture](architecture/architecture.md)
- [Data dictionary](documentation/data_dictionary.md)

## Planned stack
Microsoft Fabric (Lakehouse, Warehouse, Data Pipelines, Notebooks), PySpark, Delta Lake, T-SQL, Power BI, Python.
