# %% [markdown]
# # Bronze: land raw files as-is (Polars + delta-rs)
# Reads new CSVs from the landing folder and appends them to bronze Delta
# tables, adding ingest metadata. Files already loaded are skipped, so the
# notebook is safe to re-run.

# %%
import glob
import os
from datetime import datetime, timezone

import polars as pl
from deltalake import DeltaTable

from config import BRONZE, LANDING, storage_options

opts = storage_options()

# %%
def already_loaded(table_path: str) -> set[str]:
    """File names that a previous run already appended to this table."""
    if not DeltaTable.is_deltatable(table_path, storage_options=opts):
        return set()
    df = pl.read_delta(table_path, columns=["_source_file"], storage_options=opts)
    return set(df["_source_file"].unique().to_list())


def land(prefix: str, table: str) -> None:
    table_path = f"{BRONZE}/{table}"
    done = already_loaded(table_path)
    files = sorted(f for f in glob.glob(f"{LANDING}/{prefix}_*.csv") if os.path.basename(f) not in done)
    if not files:
        print(f"{table}: no new files")
        return

    now = datetime.now(timezone.utc)
    frames = [
        # Read everything as text: bronze keeps the source exactly as received.
        pl.read_csv(f, infer_schema=False).with_columns(
            _source_file=pl.lit(os.path.basename(f)),
            _ingested_at=pl.lit(now).dt.cast_time_unit("us"),
        )
        for f in files
    ]
    df = pl.concat(frames, how="diagonal")
    df.write_delta(
        table_path,
        mode="append",
        storage_options=opts,
        delta_write_options={"schema_mode": "merge"},  # tolerate new source columns
    )
    print(f"{table}: appended {df.height} rows from {len(files)} file(s)")


# %%
land("orders", "orders_raw")
land("customers", "customers_raw")
