# Gold data model (star schema)

Built by `notebooks/gold/nb_20_gold_build`. All tables are in the `gold` schema of `lh_shopsphere` and are rebuilt in full on each run (about 600,000 rows in total, so a full rebuild is cheap, safe to repeat and easy to check).

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : order_date_key
    dim_customer ||--o{ fact_sales : customer_key
    dim_product ||--o{ fact_sales : product_key
    dim_seller ||--o{ fact_sales : seller_key
    dim_location ||--o{ fact_sales : ship_location_key
    dim_campaign ||--o{ fact_sales : campaign_key
    dim_date ||--o{ fact_orders : order_date_key
    dim_customer ||--o{ fact_orders : customer_key
    dim_campaign ||--o{ fact_orders : campaign_key
    dim_customer ||--o{ fact_payments : customer_key
    dim_customer ||--o{ fact_shipments : customer_key
    dim_product ||--o{ fact_returns : product_key
    dim_product ||--o{ fact_inventory_movement : product_key
    dim_product ||--o{ fact_web_events : product_key
    dim_customer ||--o{ fact_web_events : customer_key
    dim_date ||--o{ fact_web_events : event_date_key

    fact_sales {
        string order_item_id
        string order_id
        int order_date_key
        long customer_key
        long product_key
        decimal net_item_amount
        decimal refund_amount
        decimal net_revenue
        decimal margin_amount
    }
    dim_customer {
        long customer_key
        string customer_id
        string loyalty_tier
        string city
        timestamp effective_start
        timestamp effective_end
        boolean is_current
    }
    dim_product {
        long product_key
        string product_id
        string category_name
        decimal list_price
        timestamp effective_start
        timestamp effective_end
        boolean is_current
    }
```

## Tables and grain

| Table | Grain (one row per...) | Type |
| --- | --- | --- |
| dim_date | calendar day (2024 to 2027) | dimension |
| dim_customer | customer version | SCD Type 2 |
| dim_product | product version (category flattened in) | SCD Type 2 |
| dim_seller | seller | Type 1 |
| dim_location | city | Type 1 |
| dim_campaign | campaign | Type 1 |
| fact_sales | order line | fact |
| fact_orders | order | fact |
| fact_payments | payment attempt | fact |
| fact_shipments | shipment | fact |
| fact_returns | returned order line | fact |
| fact_inventory_movement | stock movement | fact |
| fact_web_events | website event | fact |

## Design decisions
- **Surrogate keys are hashes** (`xxhash64` of the natural key, plus the version start for SCD2 dimensions). The same input always gives the same key, so a rebuild never changes keys that reports already use.
- **Point-in-time lookups.** Each fact row points to the customer and product version that was valid when the order was placed (`order_date` between `effective_start` and `effective_end`). A customer who moved city keeps old orders under the old city.
- **Unknown member.** Every dimension has a row with key `-1`. Orders without a campaign point to it instead of holding nulls.
- **Net revenue** = quantity x unit price - discount - refunds, only for lines on non-cancelled orders that have a successful payment. Tax and shipping stay in `fact_orders`.
- **Full rebuild, not incremental.** The Gold volume is small and facts need point-in-time lookups against dimensions. A full rebuild is simple and repeatable. At millions of rows per day this would change to incremental loads by partition.

## Checks run on every build (35)
Every Silver row appears in the matching fact; no duplicate dimension keys; no fact key without a dimension row; no unknown customer or product on sales lines; net revenue is the same in `fact_sales` and `fact_orders`; no true/false flag column holds a NULL (this check was added after a NULL `is_deleted` and `is_late` were found while building the Warehouse views).
