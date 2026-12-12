-- 02_load_from_lakehouse.sql  |  full reload of every table from lh_shopsphere.gold
-- Prerequisite: lh_shopsphere is added to this Warehouse's Explorer with '+ Warehouses'.
-- Safe to rerun: each table is emptied (DELETE, not TRUNCATE: Fabric blocks TRUNCATE on a table that a foreign key
-- points to, even a NOT ENFORCED one, error 4712) and refilled. Dimensions load first, then facts.

DELETE FROM dbo.dim_date;
INSERT INTO dbo.dim_date ([date_key], [date], [year], [quarter], [month], [month_name], [year_month], [day], [day_name], [day_of_week], [week_of_year], [is_weekend])
SELECT [date_key], [date], [year], [quarter], [month], [month_name], [year_month], [day], [day_name], [day_of_week], [week_of_year], [is_weekend]
FROM lh_shopsphere.gold.dim_date;

DELETE FROM dbo.dim_location;
INSERT INTO dbo.dim_location ([location_key], [location_id], [city], [state], [country], [region])
SELECT [location_key], [location_id], [city], [state], [country], [region]
FROM lh_shopsphere.gold.dim_location;

DELETE FROM dbo.dim_seller;
INSERT INTO dbo.dim_seller ([seller_key], [seller_id], [seller_name], [seller_tier], [seller_rating], [seller_city], [seller_country])
SELECT [seller_key], [seller_id], [seller_name], [seller_tier], [seller_rating], [seller_city], [seller_country]
FROM lh_shopsphere.gold.dim_seller;

DELETE FROM dbo.dim_campaign;
INSERT INTO dbo.dim_campaign ([campaign_key], [campaign_id], [campaign_name], [channel], [start_date], [end_date], [budget], [actual_spend])
SELECT [campaign_key], [campaign_id], [campaign_name], [channel], [start_date], [end_date], [budget], [actual_spend]
FROM lh_shopsphere.gold.dim_campaign;

DELETE FROM dbo.dim_customer;
INSERT INTO dbo.dim_customer ([customer_key], [customer_id], [customer_name], [first_name], [last_name], [email], [birth_year], [signup_channel], [loyalty_tier], [city], [state], [country], [region], [customer_since], [effective_start], [effective_end], [is_current], [is_deleted])
SELECT [customer_key], [customer_id], [customer_name], [first_name], [last_name], [email], [birth_year], [signup_channel], [loyalty_tier], [city], [state], [country], [region], [customer_since], [effective_start], [effective_end], [is_current], [is_deleted]
FROM lh_shopsphere.gold.dim_customer;

DELETE FROM dbo.dim_product;
INSERT INTO dbo.dim_product ([product_key], [product_id], [product_name], [brand], [category_id], [category_name], [subcategory_name], [seller_id], [cost_price], [list_price], [product_status], [effective_start], [effective_end], [is_current], [is_deleted])
SELECT [product_key], [product_id], [product_name], [brand], [category_id], [category_name], [subcategory_name], [seller_id], [cost_price], [list_price], [product_status], [effective_start], [effective_end], [is_current], [is_deleted]
FROM lh_shopsphere.gold.dim_product;

DELETE FROM dbo.fact_sales;
INSERT INTO dbo.fact_sales ([order_item_id], [order_id], [order_date_key], [customer_key], [product_key], [seller_key], [ship_location_key], [campaign_key], [order_status], [quantity], [unit_price], [discount_amount], [gross_amount], [net_item_amount], [unit_cost], [cost_amount], [margin_amount], [refund_amount], [has_successful_payment], [is_revenue_line], [net_revenue])
SELECT [order_item_id], [order_id], [order_date_key], [customer_key], [product_key], [seller_key], [ship_location_key], [campaign_key], [order_status], [quantity], [unit_price], [discount_amount], [gross_amount], [net_item_amount], [unit_cost], [cost_amount], [margin_amount], [refund_amount], [has_successful_payment], [is_revenue_line], [net_revenue]
FROM lh_shopsphere.gold.fact_sales;

DELETE FROM dbo.fact_orders;
INSERT INTO dbo.fact_orders ([order_id], [order_date_key], [order_timestamp], [customer_key], [ship_location_key], [campaign_key], [order_status], [coupon_code], [shipping_fee], [tax_amount], [total_amount], [item_net_amount], [line_count], [units], [payment_attempts], [has_successful_payment], [is_cancelled], [net_revenue])
SELECT [order_id], [order_date_key], [order_timestamp], [customer_key], [ship_location_key], [campaign_key], [order_status], [coupon_code], [shipping_fee], [tax_amount], [total_amount], [item_net_amount], [line_count], [units], [payment_attempts], [has_successful_payment], [is_cancelled], [net_revenue]
FROM lh_shopsphere.gold.fact_orders;

DELETE FROM dbo.fact_payments;
INSERT INTO dbo.fact_payments ([payment_id], [order_id], [payment_date_key], [customer_key], [attempt_no], [payment_method], [payment_status], [amount], [failure_reason], [is_success])
SELECT [payment_id], [order_id], [payment_date_key], [customer_key], [attempt_no], [payment_method], [payment_status], [amount], [failure_reason], [is_success]
FROM lh_shopsphere.gold.fact_payments;

DELETE FROM dbo.fact_shipments;
INSERT INTO dbo.fact_shipments ([shipment_id], [order_id], [shipped_date_key], [customer_key], [ship_location_key], [carrier], [shipped_date], [promised_delivery_date], [delivered_date], [shipment_status], [delivery_days], [delay_days], [is_delivered], [is_late])
SELECT [shipment_id], [order_id], [shipped_date_key], [customer_key], [ship_location_key], [carrier], [shipped_date], [promised_delivery_date], [delivered_date], [shipment_status], [delivery_days], [delay_days], [is_delivered], [is_late]
FROM lh_shopsphere.gold.fact_shipments;

DELETE FROM dbo.fact_returns;
INSERT INTO dbo.fact_returns ([return_id], [order_item_id], [order_id], [return_date_key], [customer_key], [product_key], [seller_key], [return_reason], [return_status], [return_quantity], [refund_amount])
SELECT [return_id], [order_item_id], [order_id], [return_date_key], [customer_key], [product_key], [seller_key], [return_reason], [return_status], [return_quantity], [refund_amount]
FROM lh_shopsphere.gold.fact_returns;

DELETE FROM dbo.fact_inventory_movement;
INSERT INTO dbo.fact_inventory_movement ([movement_id], [movement_date_key], [movement_date], [product_key], [fulfilment_center_id], [fulfilment_center_name], [movement_type], [quantity], [running_stock], [reorder_level], [is_low_stock])
SELECT [movement_id], [movement_date_key], [movement_date], [product_key], [fulfilment_center_id], [fulfilment_center_name], [movement_type], [quantity], [running_stock], [reorder_level], [is_low_stock]
FROM lh_shopsphere.gold.fact_inventory_movement;

DELETE FROM dbo.fact_web_events;
INSERT INTO dbo.fact_web_events ([event_id], [session_id], [event_date_key], [event_time], [customer_key], [product_key], [campaign_key], [event_type], [order_id], [device])
SELECT [event_id], [session_id], [event_date_key], [event_time], [customer_key], [product_key], [campaign_key], [event_type], [order_id], [device]
FROM lh_shopsphere.gold.fact_web_events;
