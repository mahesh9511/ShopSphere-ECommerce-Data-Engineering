"""Shared settings for the ShopSphere data generator."""
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
BATCH_DATE = "2026-11-30"            # initial (history) load
HISTORY_END = "2026-11-30 23:59:59"  # nothing in this batch is newer

ROOT = Path(__file__).resolve().parents[1]
LANDING = ROOT / "datasets" / "landing"
REPLAY = ROOT / "datasets" / "replay"      # corrected copy of the bad file
MANIFEST = ROOT / "datasets" / "manifest"  # answer key: never upload to Bronze

COUNTS = {"categories": 40, "locations": 200, "sellers": 200,
          "products": 2000, "customers": 10000, "marketing_campaigns": 60,
          "orders": 50000, "returns": 5000, "website_events": 200000}


def rng_for(stream: int) -> np.random.Generator:
    """Each table has its own random stream, so changing one leaves the others alone."""
    return np.random.default_rng([SEED, stream])


def faker_for(stream: int) -> Faker:
    fake = Faker("en_US")
    fake.seed_instance(SEED * 1000 + stream)
    return fake


def random_times(rng, start: str, end: str, n: int) -> pd.Series:
    """n random timestamps (UTC, whole seconds) between start and end."""
    lo, hi = pd.Timestamp(start), pd.Timestamp(end)
    span = int((hi - lo).total_seconds())
    seconds = rng.integers(0, span + 1, n)
    return pd.Series(lo + pd.to_timedelta(seconds, unit="s"))


def later_times(rng, created: pd.Series, share_changed: float) -> pd.Series:
    """updated_at: same as created_at, except for a share of rows changed later."""
    end = pd.Timestamp(HISTORY_END)
    gap = (end - created).dt.total_seconds().to_numpy()
    extra = (rng.random(len(created)) * gap).astype("int64")
    changed = rng.random(len(created)) < share_changed
    return created + pd.to_timedelta(np.where(changed, extra, 0), unit="s")


def ids(prefix: str, n: int, width: int) -> list:
    return [f"{prefix}{i:0{width}d}" for i in range(1, n + 1)]


def save(df: pd.DataFrame, entity: str, batch_date: str = BATCH_DATE,
         filename: str = None, base: Path = LANDING, sep: str = ",") -> Path:
    folder = base / entity / f"batch_date={batch_date}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (filename or f"{entity}.csv")
    df.to_csv(path, index=False, sep=sep, encoding="utf-8", lineterminator="\n",
              float_format="%.2f", date_format="%Y-%m-%d %H:%M:%S")
    return path
