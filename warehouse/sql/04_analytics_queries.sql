/* =====================================================================================
   04_analytics_queries.sql  |  ShopSphere  |  Fabric Warehouse wh_shopsphere
   27 business queries on the Gold star schema. Run one at a time: select a query, click Run.

   Conventions
   - "Revenue" always means net_revenue from fact_sales: quantity x price - discount - refunds,
     only for lines on non-cancelled orders that have a successful payment (is_revenue_line = 1).
   - fact_sales.customer_key / product_key point to the version that was valid when the order was placed
     (SCD Type 2). To count a real customer or product once, group by customer_id / product_id.
   - The data is synthetic and runs from 2024-12-01 to 2026-12-06, so 2026-12 is a partial month.
   - "As of" dates come from the data (the latest order date), not GETDATE(), so results stay repeatable.
   ===================================================================================== */


-- ==== SECTION A: REVENUE AND SALES ====================================================

-- Q01  Headline KPIs
SELECT
    SUM(net_revenue)                                                                    AS net_revenue,
    COUNT(DISTINCT CASE WHEN is_revenue_line = 1 THEN order_id END)                     AS revenue_orders,
    SUM(CASE WHEN is_revenue_line = 1 THEN quantity ELSE 0 END)                         AS units_sold,
    CAST(SUM(net_revenue) / NULLIF(COUNT(DISTINCT CASE WHEN is_revenue_line = 1 THEN order_id END), 0)
         AS DECIMAL(12,2))                                                              AS avg_order_value,
    SUM(CASE WHEN is_revenue_line = 1 THEN margin_amount ELSE 0 END)                    AS gross_margin,
    CAST(100.0 * SUM(CASE WHEN is_revenue_line = 1 THEN margin_amount ELSE 0 END)
         / NULLIF(SUM(CASE WHEN is_revenue_line = 1 THEN net_item_amount ELSE 0 END), 0)
         AS DECIMAL(5,2))                                                               AS margin_pct
FROM dbo.fact_sales;


-- Q02  Monthly revenue with month-over-month growth (LAG)
WITH monthly AS (
    SELECT d.year_month,
           COUNT(DISTINCT CASE WHEN f.is_revenue_line = 1 THEN f.order_id END) AS orders,
           SUM(f.net_revenue)                                                  AS net_revenue
    FROM dbo.fact_sales AS f
    JOIN dbo.dim_date   AS d ON d.date_key = f.order_date_key
    GROUP BY d.year_month
)
SELECT year_month,
       orders,
       net_revenue,
       LAG(net_revenue) OVER (ORDER BY year_month)                                      AS previous_month,
       CAST(100.0 * (net_revenue - LAG(net_revenue) OVER (ORDER BY year_month))
            / NULLIF(LAG(net_revenue) OVER (ORDER BY year_month), 0) AS DECIMAL(8,2))   AS mom_growth_pct
FROM monthly
ORDER BY year_month;


-- Q03  Revenue by category and subcategory, with share of total (window over an aggregate)
SELECT p.category_name,
       p.subcategory_name,
       SUM(f.net_revenue)                                                   AS net_revenue,
       SUM(CASE WHEN f.is_revenue_line = 1 THEN f.quantity ELSE 0 END)     AS units_sold,
       CAST(100.0 * SUM(f.net_revenue) / SUM(SUM(f.net_revenue)) OVER () AS DECIMAL(5,2)) AS share_of_total_pct
FROM dbo.fact_sales  AS f
JOIN dbo.dim_product AS p ON p.product_key = f.product_key
GROUP BY p.category_name, p.subcategory_name
ORDER BY net_revenue DESC;


-- Q04  Top 10 products by revenue (all versions of a product counted as one)
SELECT TOP 10
       p.product_id,
       MAX(p.product_name)                                                  AS product_name,
       MAX(p.category_name)                                                 AS category_name,
       SUM(f.net_revenue)                                                   AS net_revenue,
       SUM(CASE WHEN f.is_revenue_line = 1 THEN f.quantity ELSE 0 END)      AS units_sold,
       CAST(100.0 * SUM(CASE WHEN f.is_revenue_line = 1 THEN f.margin_amount ELSE 0 END)
            / NULLIF(SUM(CASE WHEN f.is_revenue_line = 1 THEN f.net_item_amount ELSE 0 END), 0)
            AS DECIMAL(5,2))                                                AS margin_pct
FROM dbo.fact_sales  AS f
JOIN dbo.dim_product AS p ON p.product_key = f.product_key
WHERE p.product_id <> 'UNKNOWN'
GROUP BY p.product_id
ORDER BY net_revenue DESC;


-- Q05  Top 15 states by revenue (ship-to location)
SELECT TOP 15
       l.region, l.country, l.state,
       SUM(f.net_revenue)                                                   AS net_revenue,
       COUNT(DISTINCT CASE WHEN f.is_revenue_line = 1 THEN f.order_id END)  AS orders
FROM dbo.fact_sales   AS f
JOIN dbo.dim_location AS l ON l.location_key = f.ship_location_key
GROUP BY l.region, l.country, l.state
ORDER BY net_revenue DESC;


-- Q06  Revenue by day of week, weekday versus weekend
SELECT d.day_of_week,
       d.day_name,
       CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END        AS day_type,
       SUM(f.net_revenue)                                                   AS net_revenue,
       COUNT(DISTINCT CASE WHEN f.is_revenue_line = 1 THEN f.order_id END)  AS orders
FROM dbo.fact_sales AS f
JOIN dbo.dim_date   AS d ON d.date_key = f.order_date_key
GROUP BY d.day_of_week, d.day_name, d.is_weekend
ORDER BY d.day_of_week;


-- Q07  Year-to-date cumulative revenue (running total that restarts each year)
WITH monthly AS (
    SELECT d.[year], d.[month], d.year_month, SUM(f.net_revenue) AS net_revenue
    FROM dbo.fact_sales AS f
    JOIN dbo.dim_date   AS d ON d.date_key = f.order_date_key
    GROUP BY d.[year], d.[month], d.year_month
)
SELECT [year], year_month, net_revenue,
       SUM(net_revenue) OVER (PARTITION BY [year] ORDER BY [month]
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ytd_revenue
FROM monthly
ORDER BY year_month;


-- Q08  Marketing channel return on ad spend (revenue / actual spend of campaigns that drove sales)
WITH campaign_revenue AS (
    SELECT campaign_key, SUM(net_revenue) AS revenue
    FROM dbo.fact_sales
    WHERE campaign_key <> -1
    GROUP BY campaign_key
)
SELECT c.channel,
       COUNT(*)                                                             AS campaigns_with_sales,
       SUM(cr.revenue)                                                      AS revenue,
       SUM(c.actual_spend)                                                  AS ad_spend,
       CAST(SUM(cr.revenue) / NULLIF(SUM(c.actual_spend), 0) AS DECIMAL(10,2)) AS return_on_ad_spend
FROM campaign_revenue AS cr
JOIN dbo.dim_campaign AS c ON c.campaign_key = cr.campaign_key
GROUP BY c.channel
ORDER BY return_on_ad_spend DESC;


-- Q09  Discount depth: does heavier discounting cost margin?
WITH lines AS (
    SELECT CASE WHEN gross_amount = 0                                        THEN 'n/a'
                WHEN discount_amount = 0                                     THEN '0% (no discount)'
                WHEN discount_amount * 1.0 / gross_amount <= 0.10            THEN '1-10%'
                WHEN discount_amount * 1.0 / gross_amount <= 0.20            THEN '11-20%'
                ELSE 'over 20%' END                                          AS discount_band,
           net_revenue, margin_amount, net_item_amount
    FROM dbo.fact_sales
    WHERE is_revenue_line = 1
)
SELECT discount_band,
       COUNT(*)                                                             AS lines,
       SUM(net_revenue)                                                     AS net_revenue,
       CAST(100.0 * SUM(margin_amount) / NULLIF(SUM(net_item_amount), 0) AS DECIMAL(5,2)) AS margin_pct
FROM lines
GROUP BY discount_band
ORDER BY lines DESC;


-- ==== SECTION B: CUSTOMERS =============================================================

-- Q10  Revenue by loyalty tier as it was when the order was placed (SCD2 point-in-time)
SELECT c.loyalty_tier,
       COUNT(DISTINCT c.customer_id)                                        AS buying_customers,
       SUM(f.net_revenue)                                                   AS net_revenue,
       CAST(SUM(f.net_revenue) / NULLIF(COUNT(DISTINCT c.customer_id), 0) AS DECIMAL(12,2)) AS revenue_per_customer
FROM dbo.fact_sales    AS f
JOIN dbo.dim_customer  AS c ON c.customer_key = f.customer_key
GROUP BY c.loyalty_tier
ORDER BY net_revenue DESC;


-- Q11  Top 10 customers by lifetime revenue
SELECT TOP 10
       c.customer_id,
       MAX(c.customer_name)                                                 AS customer_name,
       COUNT(DISTINCT CASE WHEN f.is_revenue_line = 1 THEN f.order_id END)  AS orders,
       SUM(f.net_revenue)                                                   AS lifetime_revenue,
       MIN(d.[date])                                                        AS first_order_date,
       MAX(d.[date])                                                        AS last_order_date
FROM dbo.fact_sales   AS f
JOIN dbo.dim_customer AS c ON c.customer_key = f.customer_key
JOIN dbo.dim_date     AS d ON d.date_key     = f.order_date_key
WHERE c.customer_id <> 'UNKNOWN'
GROUP BY c.customer_id
ORDER BY lifetime_revenue DESC;


-- Q12  RFM segmentation (recency, frequency, monetary) with NTILE scores
--      Scores run 1 (worst) to 4 (best). Ties are broken by customer_id so the result is repeatable.
WITH customer_totals AS (
    SELECT c.customer_id,
           MAX(d.[date])                 AS last_order_date,
           COUNT(DISTINCT f.order_id)    AS frequency,
           SUM(f.net_revenue)            AS monetary
    FROM dbo.fact_sales   AS f
    JOIN dbo.dim_customer AS c ON c.customer_key = f.customer_key
    JOIN dbo.dim_date     AS d ON d.date_key     = f.order_date_key
    WHERE f.is_revenue_line = 1 AND c.customer_id <> 'UNKNOWN'
    GROUP BY c.customer_id
),
as_of AS (
    SELECT MAX(d.[date]) AS as_of_date
    FROM dbo.fact_orders AS o
    JOIN dbo.dim_date    AS d ON d.date_key = o.order_date_key
),
scored AS (
    SELECT t.customer_id, t.frequency, t.monetary,
           DATEDIFF(day, t.last_order_date, a.as_of_date)                                        AS recency_days,
           NTILE(4) OVER (ORDER BY DATEDIFF(day, t.last_order_date, a.as_of_date) DESC, t.customer_id) AS r_score,
           NTILE(4) OVER (ORDER BY t.frequency, t.customer_id)                                   AS f_score,
           NTILE(4) OVER (ORDER BY t.monetary,  t.customer_id)                                   AS m_score
    FROM customer_totals AS t
    CROSS JOIN as_of     AS a
),
labelled AS (
    SELECT customer_id, monetary, recency_days, frequency,
           CASE WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN '1 Champions'
                WHEN r_score >= 3 AND f_score >= 2                  THEN '2 Active'
                WHEN r_score <= 2 AND f_score >= 3                  THEN '3 At risk (used to buy often)'
                WHEN r_score = 1  AND f_score = 1                   THEN '5 Lost'
                ELSE                                                     '4 Occasional' END     AS segment
    FROM scored
)
SELECT segment,
       COUNT(*)                                                             AS customers,
       CAST(AVG(monetary) AS DECIMAL(12,2))                                 AS avg_revenue,
       CAST(AVG(CAST(frequency AS FLOAT)) AS DECIMAL(6,2))                  AS avg_orders,
       CAST(AVG(CAST(recency_days AS FLOAT)) AS DECIMAL(8,1))               AS avg_days_since_last_order
FROM labelled
GROUP BY segment
ORDER BY segment;


-- Q13  Cohort retention: of customers whose first order was in month X, how many ordered again N months later
WITH customer_days AS (
    SELECT c.customer_id, d.[date] AS order_date
    FROM dbo.fact_sales   AS f
    JOIN dbo.dim_customer AS c ON c.customer_key = f.customer_key
    JOIN dbo.dim_date     AS d ON d.date_key     = f.order_date_key
    WHERE f.is_revenue_line = 1 AND c.customer_id <> 'UNKNOWN'
    GROUP BY c.customer_id, d.[date]
),
first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM customer_days
    GROUP BY customer_id
),
activity AS (
    SELECT dd.year_month                                         AS cohort_month,
           DATEDIFF(month, fo.first_date, cd.order_date)         AS months_since_first,
           COUNT(DISTINCT cd.customer_id)                        AS active_customers
    FROM customer_days AS cd
    JOIN first_order   AS fo ON fo.customer_id = cd.customer_id
    JOIN dbo.dim_date  AS dd ON dd.[date]      = fo.first_date
    GROUP BY dd.year_month, DATEDIFF(month, fo.first_date, cd.order_date)
)
SELECT a.cohort_month,
       a.months_since_first,
       a.active_customers,
       CAST(100.0 * a.active_customers / s.active_customers AS DECIMAL(5,1)) AS retention_pct
FROM activity AS a
JOIN activity AS s ON s.cohort_month = a.cohort_month AND s.months_since_first = 0
WHERE a.months_since_first <= 6
ORDER BY a.cohort_month, a.months_since_first;


-- Q14  New versus returning customers per month
WITH customer_months AS (
    SELECT c.customer_id, d.year_month
    FROM dbo.fact_sales   AS f
    JOIN dbo.dim_customer AS c ON c.customer_key = f.customer_key
    JOIN dbo.dim_date     AS d ON d.date_key     = f.order_date_key
    WHERE f.is_revenue_line = 1 AND c.customer_id <> 'UNKNOWN'
    GROUP BY c.customer_id, d.year_month
),
first_month AS (
    SELECT customer_id, MIN(year_month) AS first_year_month
    FROM customer_months
    GROUP BY customer_id
)
SELECT cm.year_month,
       COUNT(*)                                                                      AS active_customers,
       SUM(CASE WHEN cm.year_month =  fm.first_year_month THEN 1 ELSE 0 END)         AS new_customers,
       SUM(CASE WHEN cm.year_month <> fm.first_year_month THEN 1 ELSE 0 END)         AS returning_customers
FROM customer_months AS cm
JOIN first_month     AS fm ON fm.customer_id = cm.customer_id
GROUP BY cm.year_month
ORDER BY cm.year_month;


-- Q15  SCD Type 2 in action: customers with more than one version, and the orders placed under each version
WITH multi AS (
    SELECT customer_id
    FROM dbo.dim_customer
    WHERE customer_id <> 'UNKNOWN'
    GROUP BY customer_id
    HAVING COUNT(*) > 1
),
versions AS (
    SELECT c.customer_key, c.customer_id, c.city, c.loyalty_tier, c.effective_start, c.effective_end, c.is_current,
           ROW_NUMBER() OVER (PARTITION BY c.customer_id ORDER BY c.effective_start) AS version_no
    FROM dbo.dim_customer AS c
    JOIN multi            AS m ON m.customer_id = c.customer_id
),
sales AS (
    SELECT customer_key, COUNT(DISTINCT order_id) AS orders, SUM(net_revenue) AS revenue
    FROM dbo.fact_sales
    GROUP BY customer_key
)
SELECT TOP 30
       v.customer_id, v.version_no, v.city, v.loyalty_tier, v.effective_start, v.effective_end, v.is_current,
       COALESCE(s.orders, 0)  AS orders_in_this_version,
       COALESCE(s.revenue, 0) AS revenue_in_this_version
FROM versions AS v
LEFT JOIN sales AS s ON s.customer_key = v.customer_key
ORDER BY v.customer_id, v.version_no;


-- Q16  How much revenue belongs to customer versions that are no longer current?
SELECT CASE WHEN c.is_current = 1 THEN 'Current version' ELSE 'Older version' END AS customer_version,
       COUNT(*)                                                             AS sale_lines,
       SUM(f.net_revenue)                                                   AS net_revenue
FROM dbo.fact_sales   AS f
JOIN dbo.dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY CASE WHEN c.is_current = 1 THEN 'Current version' ELSE 'Older version' END;


-- ==== SECTION C: PRODUCTS AND INVENTORY ================================================

-- Q17  Biggest list-price changes (SCD2 product history, LAG over versions)
WITH versions AS (
    SELECT product_id, product_name, effective_start, list_price,
           LAG(list_price) OVER (PARTITION BY product_id ORDER BY effective_start) AS previous_price
    FROM dbo.dim_product
    WHERE product_id <> 'UNKNOWN'
),
changes AS (
    SELECT product_id, product_name, effective_start, previous_price, list_price,
           CAST(100.0 * (list_price - previous_price) / NULLIF(previous_price, 0) AS DECIMAL(8,2)) AS change_pct
    FROM versions
    WHERE previous_price IS NOT NULL AND list_price <> previous_price
)
SELECT TOP 20 product_id, product_name, effective_start, previous_price, list_price, change_pct
FROM changes
ORDER BY ABS(change_pct) DESC, product_id;


-- Q18  Return rate by category (units returned / units sold on non-cancelled lines)
WITH sold AS (
    SELECT p.category_name, SUM(f.quantity) AS units_sold
    FROM dbo.fact_sales  AS f
    JOIN dbo.dim_product AS p ON p.product_key = f.product_key
    WHERE f.order_status <> 'Cancelled'
    GROUP BY p.category_name
),
returned AS (
    SELECT p.category_name,
           SUM(r.return_quantity) AS units_returned,
           SUM(CASE WHEN r.return_status = 'Refunded' THEN r.refund_amount ELSE 0 END) AS refunded_amount
    FROM dbo.fact_returns AS r
    JOIN dbo.dim_product  AS p ON p.product_key = r.product_key
    GROUP BY p.category_name
)
SELECT s.category_name,
       s.units_sold,
       COALESCE(r.units_returned, 0)                                        AS units_returned,
       CAST(100.0 * COALESCE(r.units_returned, 0) / NULLIF(s.units_sold, 0) AS DECIMAL(5,2)) AS return_rate_pct,
       COALESCE(r.refunded_amount, 0)                                       AS refunded_amount
FROM sold AS s
LEFT JOIN returned AS r ON r.category_name = s.category_name
ORDER BY return_rate_pct DESC;


-- Q19  ABC (Pareto) analysis: A = products that make the first 80% of revenue, B = next 15%, C = last 5%
WITH product_revenue AS (
    SELECT p.product_id, SUM(f.net_revenue) AS revenue
    FROM dbo.fact_sales  AS f
    JOIN dbo.dim_product AS p ON p.product_key = f.product_key
    WHERE p.product_id <> 'UNKNOWN'
    GROUP BY p.product_id
),
cumulative AS (
    SELECT product_id, revenue,
           SUM(revenue) OVER (ORDER BY revenue DESC, product_id
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)  AS running_revenue,
           SUM(revenue) OVER ()                                                  AS total_revenue
    FROM product_revenue
),
classified AS (
    SELECT product_id, revenue,
           CASE WHEN 100.0 * (running_revenue - revenue) / total_revenue < 80 THEN 'A'
                WHEN 100.0 * (running_revenue - revenue) / total_revenue < 95 THEN 'B'
                ELSE 'C' END                                                     AS abc_class
    FROM cumulative
)
SELECT abc_class,
       COUNT(*)                                                                  AS products,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS DECIMAL(5,1))            AS share_of_products_pct,
       SUM(revenue)                                                              AS revenue,
       CAST(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER () AS DECIMAL(5,1))    AS share_of_revenue_pct
FROM classified
GROUP BY abc_class
ORDER BY abc_class;


-- Q20  Products currently below their reorder level (latest stock movement per product)
WITH latest AS (
    SELECT p.product_id, p.product_name, i.running_stock, i.reorder_level, i.movement_date,
           ROW_NUMBER() OVER (PARTITION BY p.product_id ORDER BY i.movement_date DESC, i.movement_id DESC) AS rn
    FROM dbo.fact_inventory_movement AS i
    JOIN dbo.dim_product             AS p ON p.product_key = i.product_key
    WHERE p.product_id <> 'UNKNOWN'
)
SELECT TOP 20
       product_id, product_name, running_stock, reorder_level,
       reorder_level - running_stock AS shortfall,
       movement_date                 AS as_of
FROM latest
WHERE rn = 1 AND running_stock < reorder_level
ORDER BY shortfall DESC, product_id;


-- ==== SECTION D: PAYMENTS, SHIPPING, ORDERS, WEB =======================================

-- Q21  Payment success rate by method
SELECT payment_method,
       COUNT(*)                                                                  AS attempts,
       SUM(CASE WHEN is_success = 1 THEN 1 ELSE 0 END)                           AS successes,
       SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END)                AS failures,
       CAST(100.0 * SUM(CASE WHEN is_success = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS success_rate_pct
FROM dbo.fact_payments
GROUP BY payment_method
ORDER BY success_rate_pct DESC;


-- Q22  Why payments fail
SELECT COALESCE(failure_reason, '(no reason recorded)')                          AS failure_reason,
       COUNT(*)                                                                  AS failures,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS DECIMAL(5,2))            AS share_of_failures_pct
FROM dbo.fact_payments
WHERE payment_status = 'Failed'
GROUP BY COALESCE(failure_reason, '(no reason recorded)')
ORDER BY failures DESC;


-- Q23  Carrier performance: delivery time and on-time rate (delivered shipments only)
SELECT carrier,
       COUNT(*)                                                                  AS shipments,
       SUM(CASE WHEN is_delivered = 1 THEN 1 ELSE 0 END)                         AS delivered,
       CAST(AVG(CASE WHEN is_delivered = 1 THEN CAST(delivery_days AS FLOAT) END) AS DECIMAL(6,2)) AS avg_delivery_days,
       SUM(CASE WHEN is_late = 1 THEN 1 ELSE 0 END)                              AS late_shipments,
       CAST(100.0 * SUM(CASE WHEN is_delivered = 1 AND is_late = 0 THEN 1 ELSE 0 END)
            / NULLIF(SUM(CASE WHEN is_delivered = 1 THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS on_time_pct
FROM dbo.fact_shipments
GROUP BY carrier
ORDER BY on_time_pct DESC;


-- Q24  Order volume and cancellation rate per month
SELECT d.year_month,
       COUNT(*)                                                                  AS orders,
       SUM(CASE WHEN o.is_cancelled = 1 THEN 1 ELSE 0 END)                       AS cancelled_orders,
       CAST(100.0 * SUM(CASE WHEN o.is_cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS cancellation_rate_pct
FROM dbo.fact_orders AS o
JOIN dbo.dim_date    AS d ON d.date_key = o.order_date_key
GROUP BY d.year_month
ORDER BY d.year_month;


-- Q25  Website funnel by device: sessions that reached each stage
WITH stage_sessions AS (
    SELECT device, event_type, COUNT(DISTINCT session_id) AS sessions
    FROM dbo.fact_web_events
    GROUP BY device, event_type
)
SELECT device,
       SUM(CASE WHEN event_type = 'page_view'    THEN sessions END)              AS page_view,
       SUM(CASE WHEN event_type = 'product_view' THEN sessions END)              AS product_view,
       SUM(CASE WHEN event_type = 'add_to_cart'  THEN sessions END)              AS add_to_cart,
       SUM(CASE WHEN event_type = 'checkout'     THEN sessions END)              AS checkout,
       SUM(CASE WHEN event_type = 'purchase'     THEN sessions END)              AS purchase,
       CAST(100.0 * SUM(CASE WHEN event_type = 'purchase' THEN sessions END)
            / NULLIF(SUM(CASE WHEN event_type = 'page_view' THEN sessions END), 0) AS DECIMAL(5,2)) AS conversion_pct
FROM stage_sessions
GROUP BY device
ORDER BY page_view DESC;


-- Q26  Seller leaderboard with DENSE_RANK
WITH seller_totals AS (
    SELECT s.seller_id,
           MAX(s.seller_name) AS seller_name,
           MAX(s.seller_tier) AS seller_tier,
           SUM(f.net_revenue) AS revenue,
           SUM(CASE WHEN f.is_revenue_line = 1 THEN f.margin_amount ELSE 0 END) AS margin
    FROM dbo.fact_sales  AS f
    JOIN dbo.dim_seller  AS s ON s.seller_key = f.seller_key
    WHERE s.seller_id <> 'UNKNOWN'
    GROUP BY s.seller_id
)
SELECT TOP 10
       DENSE_RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
       seller_id, seller_name, seller_tier, revenue, margin
FROM seller_totals
ORDER BY revenue_rank, seller_id;


-- Q27  Reconciliation: every order's revenue in fact_orders equals the sum of its lines in fact_sales
WITH line_totals AS (
    SELECT order_id, SUM(net_revenue) AS revenue
    FROM dbo.fact_sales
    GROUP BY order_id
)
SELECT COUNT(*)                                                                   AS orders_checked,
       SUM(CASE WHEN o.net_revenue <> COALESCE(l.revenue, 0) THEN 1 ELSE 0 END)   AS mismatching_orders
FROM dbo.fact_orders AS o
LEFT JOIN line_totals AS l ON l.order_id = o.order_id;
