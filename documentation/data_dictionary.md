# Data dictionary

All data is synthetic. Money is in USD and timestamps are UTC.

## categories
Grain: one subcategory.

| Column | Description |
| --- | --- |
| category_id | Primary key |
| category_name | Top-level category |
| subcategory_name | Subcategory |
| updated_at | Last change (UTC) |

## locations
Grain: one city.

| Column | Description |
| --- | --- |
| location_id | Primary key |
| city | City |
| state | State or region name |
| country | Country |
| region | Continent-level region |
| updated_at | Last change (UTC) |

## sellers
Grain: one seller.

| Column | Description |
| --- | --- |
| seller_id | Primary key |
| seller_name | Seller name |
| location_id | FK locations |
| seller_tier | Bronze, Silver or Gold |
| seller_rating | 3.0 to 5.0 |
| created_at | Onboarded (UTC) |
| updated_at | Last change (UTC) |

## products
Grain: one product.

| Column | Description |
| --- | --- |
| product_id | Primary key |
| product_name | Display name |
| brand | Brand; may be empty |
| category_id | FK categories |
| seller_id | FK sellers |
| cost_price | Unit cost, USD |
| list_price | Selling price, USD |
| product_status | Active or Discontinued |
| created_at | Created (UTC) |
| updated_at | Last change (UTC) |

## customers
Grain: one customer.

| Column | Description |
| --- | --- |
| customer_id | Primary key |
| first_name | First name |
| last_name | Last name |
| email | Synthetic address at example.com |
| phone | Synthetic; may be empty |
| date_of_birth | YYYY-MM-DD |
| location_id | FK locations |
| signup_channel | Web, Mobile App, Referral, Marketplace |
| loyalty_tier | Standard, Silver, Gold, Platinum |
| created_at | Signed up (UTC) |
| updated_at | Last change (UTC) |

## marketing_campaigns
Grain: one campaign.

| Column | Description |
| --- | --- |
| campaign_id | Primary key |
| campaign_name | Name |
| channel | Marketing channel |
| start_date | First day |
| end_date | Last day |
| budget | Planned, USD |
| actual_spend | Spent, USD |
| created_at | Created (UTC) |
| updated_at | Last change (UTC) |

## orders
Grain: one order.

| Column | Description |
| --- | --- |
| order_id | Primary key |
| customer_id | FK customers |
| order_date | Placed (UTC) |
| ship_location_id | FK locations |
| campaign_id | FK marketing_campaigns; empty = none |
| shipping_fee | USD |
| tax_amount | USD, 8% of item net |
| total_amount | Item net + shipping + tax, USD |
| order_status | Pending, Processing, Shipped, Delivered, Returned, Cancelled |
| created_at | Created (UTC) |
| updated_at | Watermark column (UTC) |

## order_items
Grain: one order line.

| Column | Description |
| --- | --- |
| order_item_id | Primary key |
| order_id | FK orders |
| product_id | FK products |
| seller_id | FK sellers |
| quantity | Units, positive |
| unit_price | Price at order time, USD |
| discount_amount | Line discount, USD |
| updated_at | Watermark column (UTC) |

## payments
Grain: one payment attempt.

| Column | Description |
| --- | --- |
| payment_id | Primary key |
| order_id | FK orders |
| attempt_no | 1, 2, ... |
| payment_method | Method used |
| amount | USD, equals order total |
| payment_status | Success, Failed, Pending |
| payment_date | Attempted (UTC) |
| failure_reason | Only for failed attempts |
| updated_at | Watermark column (UTC) |

## shipments
Grain: one shipment (one per order).

| Column | Description |
| --- | --- |
| shipment_id | Primary key |
| order_id | FK orders |
| carrier | Courier; may be empty |
| shipped_date | Dispatched (UTC) |
| promised_delivery_date | Promised date |
| delivered_date | Empty while in transit |
| shipment_status | In Transit or Delivered |
| updated_at | Watermark column (UTC) |

## returns
Grain: one returned order line.

| Column | Description |
| --- | --- |
| return_id | Primary key |
| order_item_id | FK order_items |
| order_id | FK orders |
| return_date | Requested (UTC) |
| return_quantity | Units returned |
| return_reason | Reason |
| return_status | Requested, Approved, Rejected, Refunded |
| refund_amount | USD, excludes tax; 0 unless Refunded |
| updated_at | Watermark column (UTC) |

## inventory
Grain: one stock movement.

| Column | Description |
| --- | --- |
| movement_id | Primary key |
| product_id | FK products |
| fulfilment_center_id | Centre code |
| fulfilment_center_name | Centre name |
| movement_type | Opening, Restock, Sale, Return, Adjustment |
| quantity | Signed units; stock = running sum |
| movement_date | Watermark column (UTC) |
| reorder_level | Low stock threshold |

## website_events
Grain: one website event.

| Column | Description |
| --- | --- |
| event_id | Primary key |
| session_id | Visit identifier |
| customer_id | Empty = anonymous |
| event_type | page_view, product_view, add_to_cart, checkout, purchase |
| event_time | Watermark column (UTC) |
| product_id | Empty for page views |
| campaign_id | Empty = no campaign |
| order_id | Only on purchase events |
| device | Mobile, Desktop, Tablet; may be empty |

## Change batches
| Date | Contents |
| --- | --- |
| 2026-12-01 | New and changed rows |
| 2026-12-02 | customers_cdc and products_cdc (adds `op`: I, U, D and `sequence_no`), plus late-arriving orders |
| 2026-12-03 | New `coupon_code` column in orders, repeated orders file, corrupt payments file (good copy in `datasets/replay`) |

## Known simplifications
- Inventory sales are summarised monthly per product in the history.
- Each product is stocked in one fulfilment centre.
- Website conversion is far higher than a real store.
