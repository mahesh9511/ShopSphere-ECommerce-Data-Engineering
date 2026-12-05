"""Transactions: orders, items, payments, shipments, returns, inventory, website events.

Money is calculated in whole cents (integers) and converted to dollars at the end,
so totals match exactly.
"""
import numpy as np
import pandas as pd

from config import COUNTS, HISTORY_END, ids, rng_for

START = pd.Timestamp("2024-12-01")
END = pd.Timestamp(HISTORY_END)
HOUR, DAY = 3600, 86400


def secs(values):
    return pd.to_timedelta(values, unit="s")


def active_campaigns(rng, times, campaigns, probability):
    """Give some rows a campaign that was running on that date (last touch)."""
    starts = pd.to_datetime(campaigns.start_date).to_numpy()
    ends = (pd.to_datetime(campaigns.end_date) + pd.Timedelta(days=1)).to_numpy()
    names = campaigns.campaign_id.to_numpy()
    out = np.full(len(times), None, dtype=object)
    pick = rng.random(len(times))
    choose = rng.random(len(times))
    for i, t in enumerate(times.to_numpy()):
        if pick[i] < probability:
            running = np.flatnonzero((starts <= t) & (t < ends))
            if len(running):
                out[i] = names[running[int(choose[i] * len(running))]]
    return out


def build_orders_and_items(customers, products, campaigns):
    rng = rng_for(10)
    n = COUNTS["orders"]

    # more orders over time, with a Nov-Dec festive peak
    days = pd.date_range(START, END.normalize())
    weight = np.linspace(1.0, 2.2, len(days)) * np.where(days.month.isin([11, 12]), 1.35, 1.0)
    day = rng.choice(len(days), n, p=weight / weight.sum())
    order_date = pd.Series(days[day] + secs(rng.integers(0, DAY, n))).sort_values(ignore_index=True)

    # only customers who signed up at least an hour earlier can order;
    # some customers are far more active than others (repeat buyers)
    signup = (customers.created_at + pd.Timedelta(hours=1)).to_numpy()
    eligible = np.searchsorted(signup, order_date.to_numpy(), side="right")
    activity = np.cumsum(rng.lognormal(0, 1.0, len(customers)))
    who = np.searchsorted(activity, rng.random(n) * activity[eligible - 1], side="right")

    orders = pd.DataFrame({
        "order_id": ids("ORD", n, 6),
        "customer_id": customers.customer_id.to_numpy()[who],
        "order_date": order_date,
        "ship_location_id": customers.location_id.to_numpy()[who],
        "campaign_id": active_campaigns(rng, order_date, campaigns, 0.35),
    })

    # order lines
    per_order = rng.choice([1, 2, 3, 4, 5], n, p=[.38, .29, .18, .10, .05])
    order_no = np.repeat(np.arange(n), per_order)
    m = len(order_no)
    popularity = 1 / np.arange(1, len(products) + 1) ** 0.6
    popularity = rng.permutation(popularity / popularity.sum())
    prod = rng.choice(len(products), m, p=popularity)
    while True:  # a product appears once per order
        repeat = pd.DataFrame({"o": order_no, "p": prod}).duplicated().to_numpy()
        if not repeat.any():
            break
        prod[repeat] = rng.choice(len(products), repeat.sum(), p=popularity)

    qty = rng.choice([1, 2, 3, 4], m, p=[.70, .20, .07, .03])
    list_cents = np.rint(products.list_price.to_numpy()[prod] * 100).astype("int64")
    unit_cents = np.rint(list_cents * rng.choice([1.0, .97, 1.03], m, p=[.7, .2, .1])).astype("int64")
    pct = rng.choice([0, 5, 10, 20], m, p=[.65, .15, .13, .07])
    discount_cents = (qty * unit_cents * pct) // 100

    items = pd.DataFrame({
        "order_item_id": ids("ITM", m, 7),
        "order_id": orders.order_id.to_numpy()[order_no],
        "product_id": products.product_id.to_numpy()[prod],
        "seller_id": products.seller_id.to_numpy()[prod],
        "quantity": qty,
        "unit_price": unit_cents / 100,
        "discount_amount": discount_cents / 100,
        "updated_at": orders.order_date.to_numpy()[order_no],
    })

    net = np.bincount(order_no, weights=qty * unit_cents - discount_cents).astype("int64")
    shipping = np.where(net >= 5000, 0, 499)
    tax = (net * 8 + 50) // 100
    orders["shipping_fee"] = shipping / 100
    orders["tax_amount"] = tax / 100
    orders["total_amount"] = (net + shipping + tax) / 100
    return orders, items


def build_payments_and_shipments(orders):
    rng = rng_for(11)
    n = len(orders)
    placed = orders.order_date

    roll = rng.random(n)
    pending = ((placed > END - pd.Timedelta(days=2)) & (rng.random(n) < .20)).to_numpy()
    never_paid = (roll < .04) & ~pending
    retried = (roll >= .04) & (roll < .115) & ~pending
    second_failure = never_paid & (rng.random(n) < .5)
    cancelled_after_paying = (rng.random(n) < .03) & ~never_paid & ~pending

    method = rng.choice(["Credit Card", "Debit Card", "UPI", "PayPal", "Net Banking", "Wallet"],
                        n, p=[.30, .22, .18, .15, .07, .08])
    delay = rng.integers(30, 600, n)
    rows = []
    for i in range(n):
        t = placed.iat[i] + pd.Timedelta(seconds=int(delay[i]))
        if pending[i]:
            attempts = ["Pending"]
        elif never_paid[i]:
            attempts = ["Failed", "Failed"] if second_failure[i] else ["Failed"]
        elif retried[i]:
            attempts = ["Failed", "Success"]
        else:
            attempts = ["Success"]
        for no, status in enumerate(attempts, 1):
            when = min(t + pd.Timedelta(minutes=7 * (no - 1)), END)
            rows.append((orders.order_id.iat[i], no, method[i], orders.total_amount.iat[i], status, when))
    payments = pd.DataFrame(rows, columns=["order_id", "attempt_no", "payment_method", "amount",
                                           "payment_status", "payment_date"])
    payments.insert(0, "payment_id", ids("PAY", len(payments), 6))
    reasons = rng.choice(["Insufficient funds", "Card declined", "Gateway timeout", "Authentication failed"],
                         len(payments))
    payments["failure_reason"] = np.where(payments.payment_status == "Failed", reasons, None)
    payments["updated_at"] = payments.payment_date

    # shipments: only paid, not cancelled, and dispatched before the end of history
    paid = ~pending & ~never_paid & ~cancelled_after_paying
    shipped = placed + secs(rng.integers(6 * HOUR, 60 * HOUR, n))
    transit_days = rng.choice(np.arange(1, 10), n, p=[.08, .17, .24, .21, .15, .06, .04, .03, .02])
    delivered = shipped + secs(transit_days * DAY + rng.integers(0, 8 * HOUR, n))
    has_shipment = paid & (shipped <= END).to_numpy()
    arrived = has_shipment & (delivered <= END).to_numpy()

    s = np.flatnonzero(has_shipment)
    shipments = pd.DataFrame({
        "shipment_id": ids("SHP", len(s), 6),
        "order_id": orders.order_id.to_numpy()[s],
        "carrier": rng.choice(["BlueDart", "DHL", "FedEx", "UPS", "Local Express"], len(s)),
        "shipped_date": shipped.iloc[s].reset_index(drop=True),
        "promised_delivery_date": (shipped.iloc[s] + pd.Timedelta(days=5)).dt.strftime("%Y-%m-%d").to_numpy(),
        "delivered_date": delivered.where(arrived).iloc[s].reset_index(drop=True),
        "shipment_status": np.where(arrived[s], "Delivered", "In Transit"),
    })
    shipments["updated_at"] = shipments.delivered_date.fillna(shipments.shipped_date)

    status = np.full(n, "Processing", dtype=object)
    status[has_shipment] = "Shipped"
    status[arrived] = "Delivered"
    status[never_paid | cancelled_after_paying] = "Cancelled"
    status[pending] = "Pending"
    orders["order_status"] = status

    changed = placed + secs(delay)
    changed.iloc[s] = shipments.updated_at.to_numpy()
    cancel = np.flatnonzero(cancelled_after_paying)
    changed.iloc[cancel] = (placed.iloc[cancel] + pd.Timedelta(hours=4)).to_numpy()
    orders["created_at"] = placed
    orders["updated_at"] = changed.where(changed <= END, END)
    return orders, payments, shipments


def build_returns(orders, items, shipments, products, categories):
    rng = rng_for(12)
    n = COUNTS["returns"]
    lines = items.merge(shipments[["order_id", "delivered_date"]], on="order_id")
    lines = lines[lines.delivered_date < END - pd.Timedelta(days=2)]
    category = products.merge(categories, on="category_id").set_index("product_id").category_name
    risk = lines.product_id.map(category).map({"Fashion": 2.5, "Electronics": 1.4}).fillna(1.0).to_numpy()
    chosen = lines.iloc[np.sort(rng.choice(len(lines), n, replace=False, p=risk / risk.sum()))]
    chosen = chosen.reset_index(drop=True)

    earliest = chosen.delivered_date + pd.Timedelta(days=1)
    latest = (chosen.delivered_date + pd.Timedelta(days=30)).clip(upper=END)
    window = (latest - earliest).dt.total_seconds().to_numpy()
    return_date = earliest + secs((rng.random(n) * window).astype("int64"))

    qty = 1 + (rng.random(n) * chosen.quantity.to_numpy()).astype(int)
    line_cents = np.rint((chosen.quantity * chosen.unit_price - chosen.discount_amount) * 100).astype("int64")
    status = rng.choice(["Refunded", "Rejected"], n, p=[.90, .10]).astype(object)
    recent = (return_date > END - pd.Timedelta(days=7)).to_numpy()
    status[recent] = rng.choice(["Requested", "Approved"], recent.sum())
    refund = np.where(status == "Refunded", (line_cents.to_numpy() * qty) // chosen.quantity.to_numpy(), 0)

    returns = pd.DataFrame({
        "order_item_id": chosen.order_item_id,
        "order_id": chosen.order_id,
        "return_date": return_date,
        "return_quantity": qty,
        "return_reason": rng.choice(["Damaged", "Wrong item", "Size or fit", "Not as described",
                                     "Changed mind"], n, p=[.20, .12, .25, .18, .25]),
        "return_status": status,
        "refund_amount": refund / 100,
    }).sort_values(["return_date", "order_item_id"], ignore_index=True)
    returns.insert(0, "return_id", ids("RET", n, 5))
    returns["updated_at"] = returns.return_date

    refunded = returns[returns.return_status == "Refunded"]
    last_refund = refunded.groupby("order_id").return_date.max()
    hit = orders.order_id.isin(last_refund.index)
    orders.loc[hit, "order_status"] = "Returned"
    orders.loc[hit, "updated_at"] = orders.loc[hit, "order_id"].map(last_refund)
    return orders, returns


def build_inventory(products, items, shipments, returns):
    """Stock movements per product. Sales are summarised once per month."""
    rng = rng_for(13)
    centres = ["Mumbai FC", "Dallas FC", "London FC", "Frankfurt FC", "Sydney FC", "Sao Paulo FC"]
    home = rng.integers(0, len(centres), len(products))

    sold = items.merge(shipments[["order_id", "shipped_date"]], on="order_id")
    sold = sold.groupby(["product_id", sold.shipped_date.dt.to_period("M")]).quantity.sum().to_dict()
    back = returns[returns.return_status == "Refunded"].merge(
        items[["order_item_id", "product_id"]], on="order_item_id")
    back_by_key = {}
    for r in back.itertuples():
        back_by_key.setdefault((r.product_id, r.return_date.to_period("M")), []).append(
            (r.return_date, r.return_quantity))

    months = pd.period_range(START, END, freq="M")
    rows = []
    for p, product in enumerate(products.product_id):
        reorder = int(rng.integers(5, 16))
        stock = int(rng.integers(20, 60))
        centre = int(home[p])

        def add(kind, quantity, when):
            rows.append((product, f"FC{centre + 1:02d}", centres[centre], kind, quantity, when, reorder))

        add("Opening", stock, START - pd.Timedelta(days=1))
        runs_low = rng.random() < .10
        for month in months:
            first, last = month.start_time, month.end_time.floor("s")
            demand = int(sold.get((product, month), 0))
            skip_restock = runs_low and month >= months[-2]
            needed = demand if skip_restock else demand + reorder
            if stock < needed:
                extra = needed - stock if skip_restock else needed - stock + int(rng.integers(5, 30))
                add("Restock", extra, first + pd.Timedelta(hours=int(rng.integers(1, 12))))
                stock += extra
            if demand:
                add("Sale", -demand, last - pd.Timedelta(minutes=30))
                stock -= demand
            for when, quantity in back_by_key.get((product, month), []):
                add("Return", int(quantity), when)
                stock += int(quantity)
            if rng.random() < .17 and stock > 3:
                lost = int(rng.integers(1, 4))
                add("Adjustment", -lost, last - pd.Timedelta(minutes=5))
                stock -= lost

    inventory = pd.DataFrame(rows, columns=["product_id", "fulfilment_center_id", "fulfilment_center_name",
                                            "movement_type", "quantity", "movement_date", "reorder_level"])
    inventory = inventory.sort_values(["movement_date", "product_id", "movement_type"], ignore_index=True)
    inventory.insert(0, "movement_id", ids("MOV", len(inventory), 6))
    return inventory


def build_website_events(orders, items, customers, products, campaigns):
    rng = rng_for(14)
    total = COUNTS["website_events"]
    funnel = ["page_view", "product_view", "add_to_cart", "checkout", "purchase"]

    # sessions that ended in a real order
    buying = orders[orders.order_status.isin(["Delivered", "Shipped", "Returned", "Processing"])]
    buying = buying.iloc[np.sort(rng.choice(len(buying), 15000, replace=False))]
    first_product = items.drop_duplicates("order_id").set_index("order_id").product_id
    k = len(buying)
    buy = pd.DataFrame({
        "session_no": np.repeat(np.arange(k), 5),
        "customer_id": np.repeat(buying.customer_id.to_numpy(), 5),
        "event_type": np.tile(funnel, k),
        "event_time": pd.Series(np.repeat(buying.order_date.to_numpy(), 5))
        - secs(np.tile([480, 360, 240, 90, 0], k)),
        "product_id": np.repeat(buying.order_id.map(first_product).to_numpy(), 5),
        "campaign_id": np.repeat(buying.campaign_id.to_numpy(), 5),
        "order_id": np.repeat(buying.order_id.to_numpy(), 5),
        "device": np.repeat(rng.choice(["Mobile", "Desktop", "Tablet"], k, p=[.62, .31, .07]), 5),
    })
    buy.loc[buy.event_type == "page_view", "product_id"] = None
    buy.loc[buy.event_type != "purchase", "order_id"] = None

    # sessions that stopped before buying
    rest = total - len(buy)
    lengths = rng.choice([1, 2, 3, 4], rest, p=[.42, .31, .18, .09])
    sessions = int(np.searchsorted(np.cumsum(lengths), rest)) + 1
    lengths = lengths[:sessions]
    lengths[-1] -= lengths.sum() - rest
    start = START + secs(rng.integers(HOUR, int((END - START).total_seconds()) - HOUR, sessions))
    start = pd.Series(start)
    signed_up = np.searchsorted(customers.created_at.to_numpy(), start.to_numpy())
    who = (rng.random(sessions) * signed_up).astype(int)
    customer = customers.customer_id.to_numpy()[who].astype(object)
    customer[rng.random(sessions) < .55] = None  # anonymous visitor
    campaign = active_campaigns(rng, start, campaigns, 0.25)
    product = products.product_id.to_numpy()[rng.integers(0, len(products), sessions)]
    step = np.arange(rest) - np.repeat(np.cumsum(lengths) - lengths, lengths)
    s = np.repeat(np.arange(sessions), lengths)
    browse = pd.DataFrame({
        "session_no": k + s,
        "customer_id": customer[s],
        "event_type": np.array(funnel)[step],
        "event_time": start.to_numpy()[s] + secs(step * 75).to_numpy(),
        "product_id": product[s],
        "campaign_id": campaign[s],
        "order_id": None,
        "device": rng.choice(["Mobile", "Desktop", "Tablet"], sessions, p=[.62, .31, .07])[s],
    })
    browse.loc[browse.event_type == "page_view", "product_id"] = None

    events = pd.concat([buy, browse], ignore_index=True)
    events = events.sort_values(["event_time", "session_no"], kind="stable", ignore_index=True)
    events.insert(0, "event_id", ids("EVT", len(events), 7))
    events.insert(1, "session_id", "SES" + (events.pop("session_no") + 1).astype(str).str.zfill(6))
    return events


def build_all(master):
    customers, products = master["customers"], master["products"]
    campaigns, categories = master["marketing_campaigns"], master["categories"]
    orders, items = build_orders_and_items(customers, products, campaigns)
    orders, payments, shipments = build_payments_and_shipments(orders)
    orders, returns = build_returns(orders, items, shipments, products, categories)
    return {
        "orders": orders,
        "order_items": items,
        "payments": payments,
        "shipments": shipments,
        "returns": returns,
        "inventory": build_inventory(products, items, shipments, returns),
        "website_events": build_website_events(orders, items, customers, products, campaigns),
    }
