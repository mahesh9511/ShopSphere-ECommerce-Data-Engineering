"""Three daily change batches (1-3 December 2026) built on top of the clean history.

Day 1: new and changed rows (watermarks, SCD Type 2)
Day 2: CDC feed with op and sequence_no, plus late-arriving orders
Day 3: new column, a re-delivered file and one corrupt file
"""
import numpy as np
import pandas as pd

from config import faker_for, rng_for

DAYS = ["2026-12-01", "2026-12-02", "2026-12-03"]
EXTRA_DAYS = ["2026-12-04", "2026-12-05", "2026-12-06"]  # ordinary days for the pipeline to pick up
ID_WIDTH = {"orders": ("ORD", 6), "order_items": ("ITM", 7), "payments": ("PAY", 6),
            "shipments": ("SHP", 6), "returns": ("RET", 5), "inventory": ("MOV", 6),
            "website_events": ("EVT", 7), "customers": ("CUS", 6), "products": ("PRD", 5)}


class World:
    """The current clean state of the source systems, updated day by day."""

    def __init__(self, clean):
        self.t = {k: v.copy() for k, v in clean.items()}
        self.columns = {k: list(v.columns) for k, v in clean.items()}
        self.next = {k: len(clean[k]) for k in ID_WIDTH}
        self.rng = rng_for(30)
        self.fake = faker_for(30)
        self.session = 900000
        self.deleted_customers = set()

    def new_ids(self, table, n):
        prefix, width = ID_WIDTH[table]
        start = self.next[table]
        self.next[table] += n
        return [f"{prefix}{i:0{width}d}" for i in range(start + 1, start + n + 1)]

    def times(self, day, n, first_hour=0, last_hour=23):
        low, high = first_hour * 3600, last_hour * 3600 + 3599
        return pd.Timestamp(day) + pd.to_timedelta(self.rng.integers(low, high, n), unit="s")

    def upsert(self, table, rows):
        key = self.columns[table][0]
        keep = self.t[table][~self.t[table][key].isin(rows[key])]
        self.t[table] = pd.concat([keep, rows], ignore_index=True)

    # ---- master data changes ----
    def new_customers(self, day, n):
        ids = self.new_ids("customers", n)
        when = self.times(day, n, 0, 5)
        first = [self.fake.first_name() for _ in ids]
        last = [self.fake.last_name() for _ in ids]
        return pd.DataFrame({
            "customer_id": ids, "first_name": first, "last_name": last,
            "email": [f"{f}.{l}.{i}@example.com".lower() for f, l, i in zip(first, last, ids)],
            "phone": [f"000-{x:07d}" for x in self.rng.integers(0, 10_000_000, n)],
            "date_of_birth": "1995-01-15",
            "location_id": self.rng.choice(self.t["locations"].location_id, n),
            "signup_channel": self.rng.choice(["Web", "Mobile App"], n),
            "loyalty_tier": "Standard", "created_at": when, "updated_at": when,
        })

    def moved_customers(self, day, n, exclude=()):
        pool = self.t["customers"][~self.t["customers"].customer_id.isin(exclude)]
        rows = pool.iloc[np.sort(self.rng.choice(len(pool), n, replace=False))].copy()
        locations = self.t["locations"].location_id.to_numpy()
        position = {v: i for i, v in enumerate(locations)}
        shift = self.rng.integers(1, len(locations), n)  # always a different city
        rows["location_id"] = [locations[(position[v] + s) % len(locations)]
                               for v, s in zip(rows.location_id, shift)]
        rows["updated_at"] = self.times(day, n, 0, 5)
        return rows

    def repriced_products(self, day, n):
        rows = self.t["products"].iloc[np.sort(self.rng.choice(len(self.t["products"]), n, replace=False))].copy()
        rows["list_price"] = (rows.list_price * self.rng.uniform(1.03, 1.15, n)).round(2)
        rows["updated_at"] = self.times(day, n, 0, 5)
        return rows

    # ---- one day of trading ----
    def new_orders(self, day, n, hours=(6, 20), stamp=None):
        rng = self.rng
        cust = self.t["customers"]
        who = cust.iloc[rng.choice(len(cust), n)]
        placed = pd.Series(self.times(stamp or day, n, *hours)).sort_values(ignore_index=True)
        ids = self.new_ids("orders", n)
        per = rng.choice([1, 2, 3], n, p=[.5, .3, .2])
        order_no = np.repeat(np.arange(n), per)
        prod_rows = np.concatenate([rng.choice(len(self.t["products"]), k, replace=False) for k in per])
        prod = self.t["products"].iloc[prod_rows]
        m = len(order_no)
        qty = rng.choice([1, 2], m, p=[.8, .2])
        unit = np.rint(prod.list_price.to_numpy() * 100).astype("int64")
        items = pd.DataFrame({
            "order_item_id": self.new_ids("order_items", m),
            "order_id": np.array(ids)[order_no],
            "product_id": prod.product_id.to_numpy(), "seller_id": prod.seller_id.to_numpy(),
            "quantity": qty, "unit_price": unit / 100, "discount_amount": 0.0,
            "updated_at": placed.to_numpy()[order_no],
        })
        net = np.bincount(order_no, weights=qty * unit).astype("int64")
        ship = np.where(net >= 5000, 0, 499)
        tax = (net * 8 + 50) // 100
        orders = pd.DataFrame({
            "order_id": ids, "customer_id": who.customer_id.to_numpy(), "order_date": placed,
            "ship_location_id": who.location_id.to_numpy(), "campaign_id": None,
            "shipping_fee": ship / 100, "tax_amount": tax / 100, "total_amount": (net + ship + tax) / 100,
            "order_status": "Processing", "created_at": placed,
            "updated_at": placed + pd.Timedelta(minutes=5),
        })
        paid_at = placed + pd.Timedelta(minutes=3)
        payments = pd.DataFrame({
            "payment_id": self.new_ids("payments", n), "order_id": ids, "attempt_no": 1,
            "payment_method": rng.choice(["Credit Card", "Debit Card", "UPI", "PayPal"], n),
            "amount": orders.total_amount, "payment_status": "Success", "payment_date": paid_at,
            "failure_reason": None, "updated_at": paid_at,
        })
        for table, df in [("orders", orders), ("order_items", items), ("payments", payments)]:
            self.upsert(table, df)
        return orders, items, payments

    def fulfil(self, day):
        """Ship some waiting orders and deliver some parcels already on the way."""
        o, s = self.t["orders"], self.t["shipments"]
        start = pd.Timestamp(day)
        waiting = o[(o.order_status == "Processing") & (o.order_date < start)].sort_values("order_id").head(80)
        moving = s[s.shipment_status == "In Transit"].sort_values("shipment_id").head(80)

        arrived = moving.copy()
        arrived["delivered_date"] = self.times(day, len(arrived), 8, 20)
        arrived["shipment_status"] = "Delivered"
        arrived["updated_at"] = arrived.delivered_date

        when = pd.Series(self.times(day, len(waiting), 8, 20))
        new = pd.DataFrame({
            "shipment_id": self.new_ids("shipments", len(waiting)), "order_id": waiting.order_id.to_numpy(),
            "carrier": self.rng.choice(["BlueDart", "DHL", "FedEx", "UPS"], len(waiting)),
            "shipped_date": when,
            "promised_delivery_date": (when + pd.Timedelta(days=5)).dt.strftime("%Y-%m-%d"),
            "delivered_date": pd.Series([pd.NaT] * len(waiting), dtype="datetime64[ns]"),
            "shipment_status": "In Transit", "updated_at": when,
        })

        changed = []
        for ids, status, stamps in [(new.order_id, "Shipped", new.updated_at),
                                    (arrived.order_id, "Delivered", arrived.updated_at)]:
            rows = o.set_index("order_id").loc[ids.to_numpy()].reset_index()
            rows["order_status"] = status
            rows["updated_at"] = stamps.to_numpy()
            changed.append(rows[self.columns["orders"]])
        shipments = pd.concat([arrived, new], ignore_index=True)
        orders = pd.concat(changed, ignore_index=True)
        self.upsert("shipments", shipments)
        self.upsert("orders", orders)
        return orders, shipments, new

    def new_returns(self, day, n=15):
        s, items, r = self.t["shipments"], self.t["order_items"], self.t["returns"]
        recent = s[(s.delivered_date >= pd.Timestamp(day) - pd.Timedelta(days=20)) &
                   (s.delivered_date < pd.Timestamp(day))]
        lines = items[items.order_id.isin(recent.order_id) & ~items.order_item_id.isin(r.order_item_id)]
        lines = lines.sort_values("order_item_id")
        lines = lines.iloc[np.sort(self.rng.choice(len(lines), n, replace=False))]
        when = self.times(day, n, 8, 20)
        rows = pd.DataFrame({
            "return_id": self.new_ids("returns", n), "order_item_id": lines.order_item_id.to_numpy(),
            "order_id": lines.order_id.to_numpy(), "return_date": when, "return_quantity": 1,
            "return_reason": self.rng.choice(["Damaged", "Size or fit", "Changed mind"], n),
            "return_status": "Requested", "refund_amount": 0.0, "updated_at": when,
        })
        self.upsert("returns", rows)
        return rows

    def stock_movements(self, day, new_shipments):
        inv, items = self.t["inventory"], self.t["order_items"]
        stock = inv.groupby("product_id").quantity.sum().to_dict()
        info = inv.drop_duplicates("product_id").set_index("product_id")
        sold = items[items.order_id.isin(new_shipments.order_id)].groupby("product_id").quantity.sum()
        rows = []
        for product, quantity in sold.items():
            # products launched after the history load have no stock rows yet: use the first centre
            i = info.loc[product] if product in info.index else info.iloc[0]
            base = [product, i.fulfilment_center_id, i.fulfilment_center_name]
            if stock.get(product, 0) < quantity:
                rows.append(base + ["Restock", int(quantity + 10), pd.Timestamp(day + " 06:00:00"), i.reorder_level])
            rows.append(base + ["Sale", -int(quantity), pd.Timestamp(day + " 22:00:00"), i.reorder_level])
        df = pd.DataFrame(rows, columns=self.columns["inventory"][1:])
        df.insert(0, "movement_id", self.new_ids("inventory", len(df)))
        self.upsert("inventory", df)
        return df

    def events(self, day, n=600):
        rng = self.rng
        sessions = n // 2
        self.session += sessions
        s = np.repeat(np.arange(sessions), 2)
        start = self.times(day, sessions, 0, 22)
        product = rng.choice(self.t["products"].product_id, sessions)
        df = pd.DataFrame({
            "event_id": self.new_ids("website_events", n),
            "session_id": [f"SES{self.session - sessions + i + 1:06d}" for i in s],
            "customer_id": None,
            "event_type": np.tile(["page_view", "product_view"], sessions),
            "event_time": start[s] + pd.to_timedelta(np.tile([0, 60], sessions), unit="s"),
            "product_id": np.where(np.tile([True, False], sessions), None, product[s]),
            "campaign_id": None, "order_id": None,
            "device": rng.choice(["Mobile", "Desktop", "Tablet"], sessions)[s],
        })
        self.upsert("website_events", df)
        return df


def with_op(rows, op, first_sequence):
    out = rows.copy()
    out["op"] = op
    out["sequence_no"] = np.arange(first_sequence, first_sequence + len(out))
    return out


def trading_day(w, day, n_orders):
    changed_orders, shipments, new_shipments = w.fulfil(day)
    orders, items, payments = w.new_orders(day, n_orders)
    return {
        "orders": pd.concat([changed_orders, orders], ignore_index=True),
        "order_items": items, "payments": payments, "shipments": shipments,
        "returns": w.new_returns(day), "inventory": w.stock_movements(day, new_shipments),
        "website_events": w.events(day),
    }


def day_one(w):
    day = DAYS[0]
    moved = w.moved_customers(day, 200)
    new = w.new_customers(day, 30)
    prices = w.repriced_products(day, 100)
    w.upsert("customers", pd.concat([moved, new]))
    w.upsert("products", prices)
    files = {"customers": pd.concat([moved, new], ignore_index=True), "products": prices}
    files.update(trading_day(w, day, 180))
    return files


def day_two(w):
    day = DAYS[1]
    # customers who never ordered can be deleted without breaking order history
    never = w.t["customers"][~w.t["customers"].customer_id.isin(w.t["orders"].customer_id)]
    never = never.sort_values("customer_id")
    doomed = never.iloc[np.sort(w.rng.choice(len(never), 20, replace=False))].copy()
    doomed["updated_at"] = w.times(day, len(doomed), 4, 4)

    first = w.moved_customers(day, 100, exclude=doomed.customer_id)
    first["updated_at"] = w.times(day, len(first), 1, 1)
    second = first.head(15).copy()  # same key changes twice in one batch
    second["loyalty_tier"] = "Gold"
    second["updated_at"] = w.times(day, len(second), 3, 3)
    inserts = w.new_customers(day, 43)
    short_lived = inserts.tail(3).copy()  # inserted and deleted the same day
    short_lived["updated_at"] = pd.Timestamp(day + " 06:00:00")

    feed = pd.concat([
        with_op(first, "U", 1), with_op(second, "U", 101), with_op(inserts, "I", 201),
        with_op(doomed, "D", 301), with_op(short_lived, "D", 401),
    ], ignore_index=True)
    feed = feed.sample(frac=1, random_state=42).reset_index(drop=True)  # arrives out of order

    w.upsert("customers", pd.concat([first.iloc[15:], second, inserts]))
    gone = set(doomed.customer_id) | set(short_lived.customer_id)
    w.deleted_customers |= gone
    w.t["customers"] = w.t["customers"][~w.t["customers"].customer_id.isin(gone)]

    prices = w.repriced_products(day, 40)
    new_products = w.t["products"].head(10).copy()
    new_products["product_id"] = w.new_ids("products", 10)
    new_products["product_name"] = new_products.product_name + " V2"
    new_products["created_at"] = new_products["updated_at"] = pd.Timestamp(day + " 02:00:00")
    product_feed = pd.concat([with_op(prices, "U", 1), with_op(new_products, "I", 101)], ignore_index=True)
    w.upsert("products", pd.concat([prices, new_products]))

    files = {"customers_cdc": feed, "products_cdc": product_feed}
    files.update(trading_day(w, day, 150))
    late = w.new_orders(day, 12, stamp="2026-11-28")  # happened 28 Nov, delivered now
    for name, df in zip(["orders", "order_items", "payments"], late):
        files[name] = pd.concat([files[name], df], ignore_index=True)
    return files


def day_three(w):
    day = DAYS[2]
    files = trading_day(w, day, 160)
    orders = files["orders"].copy()  # schema change: a column the pipeline has never seen
    orders["coupon_code"] = w.rng.choice([None, "WELCOME10", "FESTIVE15"], len(orders), p=[.7, .2, .1])
    files["orders"] = orders
    return files


def ordinary_day(w, day):
    """A normal trading day: a few moved and new customers, a few price changes, new orders."""
    moved = w.moved_customers(day, 20)
    new = w.new_customers(day, 10)
    prices = w.repriced_products(day, 10)
    w.upsert("customers", pd.concat([moved, new]))
    w.upsert("products", prices)
    files = {"customers": pd.concat([moved, new], ignore_index=True), "products": prices}
    files.update(trading_day(w, day, 150))
    orders = files["orders"].copy()
    orders["coupon_code"] = w.rng.choice([None, "WELCOME10", "FESTIVE15"], len(orders), p=[.7, .2, .1])
    files["orders"] = orders
    return files


def build(clean):
    w = World(clean)
    expected = []

    def snapshot(batch):
        for name in ID_WIDTH:
            expected.append((batch, name, len(w.t[name])))

    snapshot("2026-11-30")
    batches = {}
    for day, step in zip(DAYS, [day_one, day_two, day_three]):
        batches[day] = step(w)
        snapshot(day)
    for day in EXTRA_DAYS:  # built after the days above, so their files do not change
        batches[day] = ordinary_day(w, day)
        snapshot(day)
    expected = pd.DataFrame(expected, columns=["batch_date", "table", "expected_current_rows"])
    return batches, expected, w
