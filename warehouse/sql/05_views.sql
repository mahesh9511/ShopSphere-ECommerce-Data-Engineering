-- 05_views.sql  |  Reporting views on top of the star schema.
-- Run each statement ON ITS OWN: select just that DROP or CREATE and click Run (CREATE VIEW wants its own batch).

-- Current, non-deleted customers only (the dimension itself keeps every historical version)
DROP VIEW IF EXISTS dbo.vw_customer_current;

CREATE VIEW dbo.vw_customer_current AS
SELECT customer_key, customer_id, customer_name, email, loyalty_tier, signup_channel,
       city, state, country, region, customer_since
FROM dbo.dim_customer
WHERE is_current = 1 AND is_deleted = 0 AND customer_id <> 'UNKNOWN';

-- Current, non-deleted products only
DROP VIEW IF EXISTS dbo.vw_product_current;

CREATE VIEW dbo.vw_product_current AS
SELECT product_key, product_id, product_name, brand, category_name, subcategory_name,
       cost_price, list_price, product_status
FROM dbo.dim_product
WHERE is_current = 1 AND is_deleted = 0 AND product_id <> 'UNKNOWN';

-- One row per month: the numbers on the executive dashboard
DROP VIEW IF EXISTS dbo.vw_monthly_kpis;

CREATE VIEW dbo.vw_monthly_kpis AS
SELECT d.year_month,
       COUNT(DISTINCT CASE WHEN f.is_revenue_line = 1 THEN f.order_id END)           AS revenue_orders,
       SUM(CASE WHEN f.is_revenue_line = 1 THEN f.quantity ELSE 0 END)               AS units_sold,
       SUM(f.net_revenue)                                                            AS net_revenue,
       SUM(CASE WHEN f.is_revenue_line = 1 THEN f.margin_amount ELSE 0 END)          AS gross_margin
FROM dbo.fact_sales AS f
JOIN dbo.dim_date   AS d ON d.date_key = f.order_date_key
GROUP BY d.year_month;
