"""Add controlled data quality problems to the initial batch and record every one.

Two kinds:
  * repairable (formatting, missing optional values): change an existing row
  * rejectable (bad amounts, orphan keys, impossible dates): add an EXTRA bad row
So after cleaning, Silver should hold exactly the clean row count, and
quarantine should hold exactly the rows marked 'quarantine' in the manifest.
"""
import io

import numpy as np
import pandas as pd

from config import rng_for

TS = "%Y-%m-%d %H:%M:%S"


def as_text(df):
    """The table exactly as it would appear in a CSV, with every value as text."""
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, float_format="%.2f", date_format=TS, lineterminator="\n")
    buffer.seek(0)
    return pd.read_csv(buffer, dtype=str, keep_default_na=False)


class Injector:
    def __init__(self, tables):
        self.rng = rng_for(20)
        self.t = {name: as_text(df) for name, df in tables.items()}
        self.log = []

    def note(self, table, keys, column, defect, action):
        self.log += [(table, k, column, defect, action) for k in keys]

    def pick(self, table, rate, mask=None):
        df = self.t[table]
        pool = np.arange(len(df)) if mask is None else np.flatnonzero(mask)
        n = min(len(pool), max(1, round(len(df) * rate)))
        return np.sort(self.rng.choice(pool, n, replace=False))

    # ---- repairable ----
    def change(self, table, column, rate, defect, func, action, mask=None):
        df = self.t[table]
        rows = self.pick(table, rate, mask)
        col = df.columns.get_loc(column)
        df.iloc[rows, col] = [func(v) for v in df.iloc[rows, col]]
        self.note(table, df.iloc[rows, 0], column, defect, action)

    # ---- rejectable: new rows built from a copy of a good row ----
    def add_bad(self, table, prefix, width, rate, column, defect, values, source=None):
        df = self.t[table]
        n = max(1, round(len(df) * rate))
        pool = df if source is None else source
        bad = pool.iloc[self.rng.choice(len(pool), n, replace=False)].copy()
        start = sum(1 for row in self.log if row[0] == table and row[4] == "quarantine")
        keys = [f"{prefix}9{start + i:0{width - 1}d}" for i in range(1, n + 1)]  # 9xxxxx = injected
        bad.iloc[:, 0] = keys
        for name, value in values.items():
            bad[name] = value(bad) if callable(value) else value
        self.t[table] = pd.concat([df, bad], ignore_index=True)
        self.note(table, keys, column, defect, "quarantine")

    # ---- duplicates ----
    def duplicate(self, table, exact=0.006, older=0.004, changes=None):
        df = self.t[table]
        original = df[~df.iloc[:, 0].str.match(r"^[A-Z]{3}9")]
        n = round(len(original) * exact)
        copies = original.iloc[self.rng.choice(len(original), n, replace=False)]
        self.note(table, copies.iloc[:, 0], "*", "exact duplicate", "deduplicate")
        extra = [copies]
        if changes:
            pool = original[~original.iloc[:, 0].isin(copies.iloc[:, 0])]
            if "created_at" in pool.columns:
                gap = pd.to_datetime(pool.updated_at, format=TS) - pd.to_datetime(pool.created_at, format=TS)
                pool = pool[gap > pd.Timedelta(hours=1)]
            m = min(round(len(original) * older), len(pool))
            old = pool.iloc[self.rng.choice(len(pool), m, replace=False)].copy()
            old["updated_at"] = (pd.to_datetime(old.updated_at, format=TS)
                                 - pd.Timedelta(minutes=30)).dt.strftime(TS)
            for name, value in changes.items():
                old[name] = value
            self.note(table, old.iloc[:, 0], "updated_at", "older version of same key", "keep latest")
            extra.append(old)
        self.t[table] = pd.concat([df] + extra, ignore_index=True)

    def shuffle(self, table):
        self.t[table] = self.t[table].sample(frac=1, random_state=42).reset_index(drop=True)


def messy_case(value):
    return f"  {value.upper()} "


def slash_date(value):
    """2026-05-31 -> 31/05/2026 (keeps the time part if there is one)."""
    date, _, time = value.partition(" ")
    y, m, d = date.split("-")
    return f"{d}/{m}/{y}" + (f" {time}" if time else "")


def inject(clean):
    x = Injector(clean)
    blank = lambda v: ""

    # repairable: formatting
    x.change("customers", "first_name", .02, "casing and spaces", messy_case, "standardise")
    x.change("customers", "email", .02, "upper case", str.upper, "standardise")
    x.change("customers", "date_of_birth", .02, "dd/mm/yyyy date", slash_date, "standardise")
    x.change("products", "product_status", .02, "casing and spaces", messy_case, "standardise")
    x.change("orders", "order_status", .02, "casing and spaces", messy_case, "standardise")
    x.change("orders", "order_date", .01, "dd/mm/yyyy date", slash_date, "standardise")

    # repairable: missing optional values
    x.change("customers", "phone", .02, "missing value", blank, "keep null")
    x.change("products", "brand", .02, "missing value", blank, "default Unknown")
    x.change("shipments", "carrier", .02, "missing value", blank, "default Unknown")
    x.change("website_events", "device", .02, "missing value", blank, "default Unknown")

    # rejectable
    x.add_bad("orders", "ORD", 6, .002, "customer_id", "customer does not exist",
              {"customer_id": "CUS999999"})
    x.add_bad("order_items", "ITM", 7, .0015, "quantity", "quantity not positive", {"quantity": "-1"})
    x.add_bad("order_items", "ITM", 7, .001, "product_id", "product does not exist",
              {"product_id": "PRD99999"})
    x.add_bad("order_items", "ITM", 7, .001, "order_id", "order does not exist", {"order_id": "ORD888888"})
    x.add_bad("payments", "PAY", 6, .003, "amount", "negative amount",
              {"amount": lambda d: "-" + d.amount})
    x.add_bad("payments", "PAY", 6, .002, "order_id", "order does not exist", {"order_id": "ORD888888"})
    cancelled = clean["orders"].query("order_status == 'Cancelled'")
    base = x.t["shipments"].iloc[:len(cancelled)].copy()
    base["order_id"] = cancelled.order_id.to_numpy()[:len(base)]
    x.add_bad("shipments", "SHP", 6, .002, "delivered_date", "delivered before shipped",
              {"delivered_date": lambda d: (pd.to_datetime(d.shipped_date, format=TS)
                                            - pd.Timedelta(days=2)).dt.strftime(TS),
               "shipment_status": "Delivered"}, source=base)
    x.add_bad("website_events", "EVT", 7, .002, "product_id", "product does not exist",
              {"product_id": "PRD99999", "event_type": "product_view", "order_id": ""})

    # duplicates
    x.duplicate("customers", changes={"loyalty_tier": "Standard"})
    x.duplicate("products", changes={"product_status": "Active"})
    x.duplicate("orders", changes={"order_status": "Processing"})
    x.duplicate("order_items", changes={"discount_amount": "0.00"})
    x.duplicate("payments", changes={"payment_status": "Pending", "failure_reason": ""})
    x.duplicate("shipments", changes={"shipment_status": "In Transit", "delivered_date": ""})
    x.duplicate("website_events")

    for name in ["customers", "products", "orders", "order_items", "payments", "shipments", "website_events"]:
        x.shuffle(name)

    manifest = pd.DataFrame(x.log, columns=["table", "key", "column", "defect", "expected_action"])
    return x.t, manifest
