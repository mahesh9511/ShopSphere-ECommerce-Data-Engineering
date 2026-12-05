"""Run from the repository root:  python data_generation\\generate_data.py"""
import hashlib

import batches
import defects
import master_data as md
import transactions
import validate
from config import BATCH_DATE, MANIFEST, REPLAY, save


def checksum(path):
    return hashlib.md5(path.read_bytes()).hexdigest()[:10]


def stop_if_failed(checks):
    failed = [name for name, ok in checks if not ok]
    if failed:
        raise SystemExit("VALIDATION FAILED:\n  " + "\n  ".join(failed))
    return len(checks)


def main():
    categories = md.build_categories()
    locations = md.build_locations()
    sellers = md.build_sellers(locations)
    clean = {
        "categories": categories,
        "locations": locations,
        "sellers": sellers,
        "products": md.build_products(categories, sellers),
        "customers": md.build_customers(locations),
        "marketing_campaigns": md.build_campaigns(),
    }
    print("Building transactions, change batches and defects (a minute or two)...")
    clean.update(transactions.build_all(clean))
    passed = stop_if_failed(validate.run_all(clean))

    daily, expected, world = batches.build(clean)
    dirty, manifest = defects.inject(clean)
    passed += stop_if_failed(validate.check_outputs(clean, dirty, manifest, daily, world))

    print(f"\nINITIAL BATCH {BATCH_DATE}")
    print(f"{'table':<22}{'clean':>8}{'in file':>9}  checksum")
    for name, df in dirty.items():
        path = save(df, name)
        print(f"{name:<22}{len(clean[name]):>8}{len(df):>9}  {checksum(path)}")

    for day, files in daily.items():
        print(f"\nCHANGE BATCH {day}")
        for name, df in files.items():
            if day == "2026-12-03" and name == "payments":
                # corrupt file: wrong delimiter and a column missing. The good copy goes to replay/
                path = save(df.drop(columns="amount"), name, day, sep=";")
                save(df, name, day, base=REPLAY)
                print(f"{name:<22}{len(df):>8}  {checksum(path)}  (corrupt on purpose)")
                continue
            path = save(df, name, day)
            print(f"{name:<22}{len(df):>8}  {checksum(path)}")
    again = daily["2026-12-01"]["orders"]
    path = save(again, "orders", "2026-12-03", filename="orders_redelivery.csv")
    print(f"{'orders_redelivery':<22}{len(again):>8}  {checksum(path)}  (repeat of 1 Dec)")

    MANIFEST.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(MANIFEST / "defect_manifest.csv", index=False, lineterminator="\n")
    expected.to_csv(MANIFEST / "expected_counts.csv", index=False, lineterminator="\n")
    print(f"\nDefects recorded: {len(manifest)}")
    print(manifest.expected_action.value_counts().to_string())
    print(f"\nAll {passed} checks passed.")


if __name__ == "__main__":
    main()
