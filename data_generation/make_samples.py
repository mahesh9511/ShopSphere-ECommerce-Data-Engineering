"""Copy the first 20 rows of selected files to datasets/sample for GitHub.
Run from the repository root after generate_data.py."""
from itertools import islice

from config import LANDING, ROOT

SAMPLE = ROOT / "datasets" / "sample"


def main():
    SAMPLE.mkdir(parents=True, exist_ok=True)
    files = sorted(LANDING.glob("*/batch_date=2026-11-30/*.csv"))
    files += sorted(LANDING.glob("*_cdc/batch_date=2026-12-02/*.csv"))
    for path in files:
        with path.open(encoding="utf-8") as source:
            lines = list(islice(source, 21))  # header + 20 rows
        (SAMPLE / path.name).write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"{len(files)} sample files written to datasets/sample")


if __name__ == "__main__":
    main()
