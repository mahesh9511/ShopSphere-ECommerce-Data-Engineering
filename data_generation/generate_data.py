"""Run from the repository root:  python data_generation\\generate_data.py"""
import hashlib

import pandas as pd

import master_data as md
from config import COUNTS, save


def validate(t: dict) -> list:
    """Return (check name, passed) pairs."""
    checks = []
    for name, df in t.items():
        key = df.columns[0]
        checks.append((f"{name}: row count = {COUNTS[name]}", len(df) == COUNTS[name]))
        checks.append((f"{name}: {key} unique", df[key].is_unique))
        checks.append((f"{name}: no missing values", not df.isna().any().any()))

    def fk(child, column, parent):
        ok = t[child][column].isin(t[parent][column]).all()
        checks.append((f"{child}.{column} exists in {parent}", bool(ok)))

    fk("sellers", "location_id", "locations")
    fk("customers", "location_id", "locations")
    fk("products", "category_id", "categories")
    fk("products", "seller_id", "sellers")

    p, c, m = t["products"], t["customers"], t["marketing_campaigns"]
    checks.append(("products: 0 < cost_price < list_price",
                   bool(((p.cost_price > 0) & (p.cost_price < p.list_price)).all())))
    checks.append(("customers: email unique", c.email.is_unique))
    for name in ["sellers", "products", "customers", "marketing_campaigns"]:
        df = t[name]
        checks.append((f"{name}: updated_at >= created_at", bool((df.updated_at >= df.created_at).all())))
    checks.append(("marketing_campaigns: end_date after start_date",
                   bool((pd.to_datetime(m.end_date) > pd.to_datetime(m.start_date)).all())))
    return checks


def main():
    categories = md.build_categories()
    locations = md.build_locations()
    sellers = md.build_sellers(locations)
    tables = {
        "categories": categories,
        "locations": locations,
        "sellers": sellers,
        "products": md.build_products(categories, sellers),
        "customers": md.build_customers(locations),
        "marketing_campaigns": md.build_campaigns(),
    }

    checks = validate(tables)
    failed = [name for name, ok in checks if not ok]
    if failed:
        raise SystemExit("VALIDATION FAILED:\n  " + "\n  ".join(failed))

    print(f"{'table':<22}{'rows':>8}  checksum")
    for name, df in tables.items():
        path = save(df, name)
        digest = hashlib.md5(path.read_bytes()).hexdigest()[:10]
        print(f"{name:<22}{len(df):>8}  {digest}")
    print(f"\nAll {len(checks)} checks passed. Files are in datasets/landing/")


if __name__ == "__main__":
    main()
