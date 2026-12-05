"""Run from the repository root:  python data_generation\\generate_data.py"""
import hashlib

import master_data as md
import transactions
import validate
from config import save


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
    print("Master data built. Building transactions (this can take a minute or two)...")
    tables.update(transactions.build_all(tables))

    checks = validate.run_all(tables)
    failed = [name for name, ok in checks if not ok]
    if failed:
        raise SystemExit("VALIDATION FAILED:\n  " + "\n  ".join(failed))

    print(f"{'table':<22}{'rows':>8}  checksum")
    total = 0
    for name, df in tables.items():
        path = save(df, name)
        total += len(df)
        digest = hashlib.md5(path.read_bytes()).hexdigest()[:10]
        print(f"{name:<22}{len(df):>8}  {digest}")
    print(f"{'TOTAL':<22}{total:>8}")
    print(f"\nAll {len(checks)} checks passed. Files are in datasets/landing/")


if __name__ == "__main__":
    main()
