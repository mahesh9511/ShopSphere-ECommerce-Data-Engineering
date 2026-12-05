# Business requirements

## Problem
ShopSphere's nine source systems (customer, product, order, payment, inventory, shipping, returns, clickstream, marketing) do not share one view of the business. The platform will provide one audited, historical, analytics-ready copy of the data.

## Questions to answer
| Team | Questions |
| --- | --- |
| Leadership | Revenue, orders, average order value, monthly and yearly growth |
| Customer | New vs returning, lifetime value, segments, repeat rate |
| Product | Best sellers, category performance, margin, return rate |
| Operations | Stock levels, low stock, delivery delays, fulfilment, refunds |
| Finance | Payment failures, refund amounts |
| Marketing | Campaign revenue, conversion, acquisition cost, ROI |

## Functional requirements
1. Ingest batch CSV files into Bronze with source file, batch ID and ingestion time.
2. Load only new or changed records using watermarks.
3. Validate, deduplicate and standardise in Silver; quarantine rejects with a reason.
4. Keep customer and product history with SCD Type 2.
5. Apply inserts, updates and deletes from a simulated change feed.
6. Accept new source columns and flag incompatible changes.
7. Publish a star schema to a Warehouse and five Power BI report pages.
8. Record status, row counts, timings and rejects for every run.

## Non-functional targets (to be measured in testing)
| Area | Target |
| --- | --- |
| Idempotency | Rerunning a batch creates no duplicates |
| Reconciliation | Every Bronze row is accounted for |
| Reproducibility | Seed 42 gives the same data |
| Runtime | Daily incremental run under 15 minutes on FTL4 |
| Security and cost | No secrets in GitHub; zero spend |

## Definitions
- Net revenue: quantity x unit price, minus discounts and refunds, for non-cancelled orders with a successful payment. Tax and shipping are reported separately.
- All amounts are in USD. Timestamps are in UTC. Cash on delivery is not offered.
