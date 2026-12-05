"""Checks run before anything is saved. Each check is (name, passed)."""
import numpy as np
import pandas as pd

from config import COUNTS, HISTORY_END


def cents(series):
    return np.rint(series * 100).astype("int64")


def check_master(t):
    out = []
    for name in ["categories", "locations", "sellers", "products", "customers", "marketing_campaigns"]:
        df = t[name]
        out.append((f"{name}: row count", len(df) == COUNTS[name]))
        out.append((f"{name}: key unique", df.iloc[:, 0].is_unique))
        out.append((f"{name}: no missing values", not df.isna().any().any()))
    p, c, m = t["products"], t["customers"], t["marketing_campaigns"]
    out.append(("products: 0 < cost < list price", bool(((p.cost_price > 0) & (p.cost_price < p.list_price)).all())))
    out.append(("customers: email unique", c.email.is_unique))
    for name in ["sellers", "products", "customers", "marketing_campaigns"]:
        out.append((f"{name}: updated_at >= created_at", bool((t[name].updated_at >= t[name].created_at).all())))
    out.append(("campaigns: end after start", bool((pd.to_datetime(m.end_date) > pd.to_datetime(m.start_date)).all())))
    return out


def check_foreign_keys(t):
    links = [
        ("sellers", "location_id", "locations"), ("customers", "location_id", "locations"),
        ("products", "category_id", "categories"), ("products", "seller_id", "sellers"),
        ("orders", "customer_id", "customers"), ("orders", "ship_location_id", "locations"),
        ("orders", "campaign_id", "marketing_campaigns"), ("order_items", "order_id", "orders"),
        ("order_items", "product_id", "products"), ("order_items", "seller_id", "sellers"),
        ("payments", "order_id", "orders"), ("shipments", "order_id", "orders"),
        ("returns", "order_item_id", "order_items"), ("inventory", "product_id", "products"),
        ("website_events", "customer_id", "customers"), ("website_events", "product_id", "products"),
        ("website_events", "campaign_id", "marketing_campaigns"), ("website_events", "order_id", "orders"),
    ]
    out = []
    for child, column, parent in links:
        key = "location_id" if column == "ship_location_id" else column
        values = t[child][column].dropna()  # empty means "no link", which is allowed
        out.append((f"{child}.{column} exists in {parent}", bool(values.isin(t[parent][key]).all())))
    return out


def check_transactions(t):
    o, i, p = t["orders"], t["order_items"], t["payments"]
    s, r, inv, e = t["shipments"], t["returns"], t["inventory"], t["website_events"]
    end = pd.Timestamp(HISTORY_END)
    out = []
    for name in ["orders", "order_items", "payments", "shipments", "returns", "inventory", "website_events"]:
        out.append((f"{name}: key unique", t[name].iloc[:, 0].is_unique))
    out.append(("orders: row count", len(o) == COUNTS["orders"]))
    out.append(("returns: row count", len(r) == COUNTS["returns"]))
    out.append(("website_events: row count", len(e) == COUNTS["website_events"]))
    out.append(("order_items: at least 100,000", len(i) >= 100000))
    out.append(("shipments: at least 40,000", len(s) >= 40000))

    signup = t["customers"].set_index("customer_id").created_at
    out.append(("orders: placed after customer signup", bool((o.order_date > o.customer_id.map(signup)).all())))

    line = i.quantity * cents(i.unit_price) - cents(i.discount_amount)
    net = line.groupby(i.order_id).sum().reindex(o.order_id).to_numpy()
    out.append(("orders: total = lines + shipping + tax",
                bool((net + cents(o.shipping_fee) + cents(o.tax_amount) == cents(o.total_amount)).all())))
    total = o.set_index("order_id").total_amount
    out.append(("payments: amount = order total", bool((cents(p.amount) == cents(p.order_id.map(total))).all())))
    success = p[p.payment_status == "Success"].order_id
    out.append(("payments: at most one success per order", success.is_unique))
    out.append(("shipments: only for paid orders", bool(s.order_id.isin(success).all())))
    out.append(("shipments: one per order", s.order_id.is_unique))
    done = s.dropna(subset=["delivered_date"])
    out.append(("shipments: delivered after shipped", bool((done.delivered_date > done.shipped_date).all())))
    arrived = r.order_id.map(done.set_index("order_id").delivered_date)
    out.append(("returns: after delivery", bool((r.return_date > arrived).all())))
    bought = r.order_item_id.map(i.set_index("order_item_id").quantity)
    out.append(("returns: quantity not above bought", bool((r.return_quantity <= bought).all())))
    running = inv.groupby("product_id").quantity.cumsum()
    out.append(("inventory: stock never negative", bool((running >= 0).all())))
    for name, column in [("orders", "updated_at"), ("payments", "payment_date"), ("shipments", "updated_at"),
                         ("returns", "return_date"), ("inventory", "movement_date"),
                         ("website_events", "event_time")]:
        out.append((f"{name}.{column}: not after history end", bool((t[name][column] <= end).all())))
    return out


def run_all(tables):
    return check_master(tables) + check_foreign_keys(tables) + check_transactions(tables)


def check_outputs(clean, dirty, manifest, daily, world):
    """Check that injected defects and change batches are exactly what we intended."""
    out = []
    for name, df in dirty.items():
        key = df.columns[0]
        log = manifest[manifest.table == name]
        bad = set(log[log.expected_action == "quarantine"].key)
        repeats = log.expected_action.isin(["deduplicate", "keep latest"]).sum()
        out.append((f"{name}: file rows = clean + bad + duplicates",
                    len(df) == len(clean[name]) + len(bad) + repeats))
        out.append((f"{name}: removing bad and duplicate keys gives clean keys",
                    set(df[key]) - bad == set(clean[name][key])))

    w = world.t
    for child, column, parent in [("orders", "customer_id", "customers"), ("order_items", "order_id", "orders"),
                                  ("order_items", "product_id", "products"), ("payments", "order_id", "orders"),
                                  ("shipments", "order_id", "orders"), ("returns", "order_item_id", "order_items")]:
        out.append((f"after batches: {child}.{column} exists in {parent}",
                    bool(w[child][column].isin(w[parent][column]).all())))
    out.append(("after batches: stock never negative",
                bool((w["inventory"].groupby("product_id").quantity.sum() >= 0).all())))
    feed = daily["2026-12-02"]["customers_cdc"]
    out.append(("CDC: sequence_no unique", feed.sequence_no.is_unique))
    out.append(("CDC: has I, U and D", set(feed.op) == {"I", "U", "D"}))
    out.append(("day 3 orders have the new column", "coupon_code" in daily["2026-12-03"]["orders"].columns))
    for day, files in daily.items():
        for name, df in files.items():
            if not name.endswith("_cdc"):
                out.append((f"{day} {name}: key unique in batch", df.iloc[:, 0].is_unique))
    return out
