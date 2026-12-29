"""Load and validate a store-week-product panel, synthetic or external (Parquet or CSV)."""

from pathlib import Path

import polars as pl

KEYS = ["store_id", "week", "product_id"]
POSITIVE = ["price", "quantity", "wholesale_cost", "traffic_index"]  # these get logged
NUMERIC = [*POSITIVE, "competitor_promo"]


def load_panel(path: str | Path, products: list[str]) -> pl.DataFrame:
    """Read a panel with one row per store, week and product; raise ValueError if unusable.

    `week` is an integer week counter and `wholesale_cost` must be a valid cost-side instrument.
    Extra columns and products outside `products` are dropped.
    """
    path = Path(path)
    readers = {".parquet": pl.read_parquet, ".csv": pl.read_csv}
    if path.suffix not in readers:
        raise ValueError(f"unsupported panel format {path.suffix!r}: use .parquet or .csv")
    df = readers[path.suffix](path)

    missing = set(KEYS + NUMERIC) - set(df.columns)
    if missing:
        raise ValueError(f"panel is missing columns: {sorted(missing)}")
    df = df.select(
        "store_id",
        pl.col("week").cast(pl.Int64),
        pl.col("product_id").cast(pl.String),
        pl.col(NUMERIC).cast(pl.Float64),
    ).filter(pl.col("product_id").is_in(products))

    if df.is_empty():
        raise ValueError(f"panel has no rows for products {products}")
    if sum(df.null_count().row(0)) or not df.select(pl.all_horizontal(
        pl.col(NUMERIC).is_finite().all())).item():
        raise ValueError("panel contains null or non-finite values")
    if not df.select(pl.all_horizontal((pl.col(POSITIVE) > 0).all())).item():
        raise ValueError(f"columns {POSITIVE} must be strictly positive (they are logged)")
    if df.select(pl.struct(KEYS).is_duplicated().any()).item():
        raise ValueError(f"panel has duplicate rows for {KEYS}")
    if (df.group_by("store_id", "week").len()["len"] != len(products)).any():
        raise ValueError("every store-week must contain all products")
    return df
