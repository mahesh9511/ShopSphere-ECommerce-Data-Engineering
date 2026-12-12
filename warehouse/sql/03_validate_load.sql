-- 03_validate_load.sql  |  run after the load. Every row should say OK.
-- Part 1: row counts, Lakehouse Gold versus Warehouse. Part 2: revenue totals. Part 3: orphan keys (should be 0).

-- Part 1: row counts
SELECT check_name, expected, actual, CASE WHEN expected = actual THEN 'OK' ELSE 'MISMATCH' END AS result
FROM (
SELECT 'dim_date' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_date) AS expected, (SELECT COUNT(*) FROM dbo.dim_date) AS actual
UNION ALL
SELECT 'dim_location' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_location) AS expected, (SELECT COUNT(*) FROM dbo.dim_location) AS actual
UNION ALL
SELECT 'dim_seller' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_seller) AS expected, (SELECT COUNT(*) FROM dbo.dim_seller) AS actual
UNION ALL
SELECT 'dim_campaign' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_campaign) AS expected, (SELECT COUNT(*) FROM dbo.dim_campaign) AS actual
UNION ALL
SELECT 'dim_customer' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_customer) AS expected, (SELECT COUNT(*) FROM dbo.dim_customer) AS actual
UNION ALL
SELECT 'dim_product' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.dim_product) AS expected, (SELECT COUNT(*) FROM dbo.dim_product) AS actual
UNION ALL
SELECT 'fact_sales' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_sales) AS expected, (SELECT COUNT(*) FROM dbo.fact_sales) AS actual
UNION ALL
SELECT 'fact_orders' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_orders) AS expected, (SELECT COUNT(*) FROM dbo.fact_orders) AS actual
UNION ALL
SELECT 'fact_payments' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_payments) AS expected, (SELECT COUNT(*) FROM dbo.fact_payments) AS actual
UNION ALL
SELECT 'fact_shipments' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_shipments) AS expected, (SELECT COUNT(*) FROM dbo.fact_shipments) AS actual
UNION ALL
SELECT 'fact_returns' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_returns) AS expected, (SELECT COUNT(*) FROM dbo.fact_returns) AS actual
UNION ALL
SELECT 'fact_inventory_movement' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_inventory_movement) AS expected, (SELECT COUNT(*) FROM dbo.fact_inventory_movement) AS actual
UNION ALL
SELECT 'fact_web_events' AS check_name, (SELECT COUNT(*) FROM lh_shopsphere.gold.fact_web_events) AS expected, (SELECT COUNT(*) FROM dbo.fact_web_events) AS actual
) AS c
ORDER BY check_name;

-- Part 2: money totals must match to the cent
SELECT check_name, expected, actual, CASE WHEN expected = actual THEN 'OK' ELSE 'MISMATCH' END AS result
FROM (
SELECT 'fact_sales net_revenue' AS check_name, (SELECT SUM(net_revenue) FROM lh_shopsphere.gold.fact_sales) AS expected, (SELECT SUM(net_revenue) FROM dbo.fact_sales) AS actual
UNION ALL
SELECT 'fact_orders net_revenue', (SELECT SUM(net_revenue) FROM lh_shopsphere.gold.fact_orders), (SELECT SUM(net_revenue) FROM dbo.fact_orders)
UNION ALL
SELECT 'fact_payments amount', (SELECT SUM(amount) FROM lh_shopsphere.gold.fact_payments), (SELECT SUM(amount) FROM dbo.fact_payments)
UNION ALL
SELECT 'fact_returns refund_amount', (SELECT SUM(refund_amount) FROM lh_shopsphere.gold.fact_returns), (SELECT SUM(refund_amount) FROM dbo.fact_returns)
) AS m;

-- Part 3: facts whose key has no row in the dimension (must all be 0; keys are not enforced, so check them)
SELECT check_name, orphan_rows, CASE WHEN orphan_rows = 0 THEN 'OK' ELSE 'ORPHANS' END AS result
FROM (
SELECT 'fact_sales.order_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[order_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_sales.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_sales.product_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_product AS d ON d.[product_key] = f.[product_key] WHERE d.[product_key] IS NULL
UNION ALL
SELECT 'fact_sales.seller_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_seller AS d ON d.[seller_key] = f.[seller_key] WHERE d.[seller_key] IS NULL
UNION ALL
SELECT 'fact_sales.ship_location_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_location AS d ON d.[location_key] = f.[ship_location_key] WHERE d.[location_key] IS NULL
UNION ALL
SELECT 'fact_sales.campaign_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_sales AS f LEFT JOIN dbo.dim_campaign AS d ON d.[campaign_key] = f.[campaign_key] WHERE d.[campaign_key] IS NULL
UNION ALL
SELECT 'fact_orders.order_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_orders AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[order_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_orders.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_orders AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_orders.ship_location_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_orders AS f LEFT JOIN dbo.dim_location AS d ON d.[location_key] = f.[ship_location_key] WHERE d.[location_key] IS NULL
UNION ALL
SELECT 'fact_orders.campaign_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_orders AS f LEFT JOIN dbo.dim_campaign AS d ON d.[campaign_key] = f.[campaign_key] WHERE d.[campaign_key] IS NULL
UNION ALL
SELECT 'fact_payments.payment_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_payments AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[payment_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_payments.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_payments AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_shipments.shipped_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_shipments AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[shipped_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_shipments.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_shipments AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_shipments.ship_location_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_shipments AS f LEFT JOIN dbo.dim_location AS d ON d.[location_key] = f.[ship_location_key] WHERE d.[location_key] IS NULL
UNION ALL
SELECT 'fact_returns.return_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_returns AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[return_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_returns.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_returns AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_returns.product_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_returns AS f LEFT JOIN dbo.dim_product AS d ON d.[product_key] = f.[product_key] WHERE d.[product_key] IS NULL
UNION ALL
SELECT 'fact_returns.seller_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_returns AS f LEFT JOIN dbo.dim_seller AS d ON d.[seller_key] = f.[seller_key] WHERE d.[seller_key] IS NULL
UNION ALL
SELECT 'fact_inventory_movement.movement_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_inventory_movement AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[movement_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_inventory_movement.product_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_inventory_movement AS f LEFT JOIN dbo.dim_product AS d ON d.[product_key] = f.[product_key] WHERE d.[product_key] IS NULL
UNION ALL
SELECT 'fact_web_events.event_date_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_web_events AS f LEFT JOIN dbo.dim_date AS d ON d.[date_key] = f.[event_date_key] WHERE d.[date_key] IS NULL
UNION ALL
SELECT 'fact_web_events.customer_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_web_events AS f LEFT JOIN dbo.dim_customer AS d ON d.[customer_key] = f.[customer_key] WHERE d.[customer_key] IS NULL
UNION ALL
SELECT 'fact_web_events.product_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_web_events AS f LEFT JOIN dbo.dim_product AS d ON d.[product_key] = f.[product_key] WHERE d.[product_key] IS NULL
UNION ALL
SELECT 'fact_web_events.campaign_key' AS check_name, COUNT(*) AS orphan_rows FROM dbo.fact_web_events AS f LEFT JOIN dbo.dim_campaign AS d ON d.[campaign_key] = f.[campaign_key] WHERE d.[campaign_key] IS NULL
) AS o
ORDER BY check_name;
