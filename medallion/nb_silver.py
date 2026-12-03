# %% [markdown]
# # Silver: clean, type, deduplicate and MERGE (Polars + delta-rs)
# Reads only bronze rows newer than silver's latest _ingested_at, keeps the
# latest version of each record, fixes types, drops bad rows, and upserts
# into silver. Re-running with no new bronze data changes nothing.

# %%
import polars as pl
from deltalake import DeltaTable

from config import BRONZE, SILVER, storage_options

opts = storage_options()

# %%
def upsert(df: pl.DataFrame, table: str, key: str) -> None:
    """MERGE df into a silver table on key; create the table on first run."""
    path = f"{SILVER}/{table}"
    if df.is_empty():
        print(f"{table}: no new rows")
        return
    if not DeltaTable.is_deltatable(path, storage_options=opts):
        df.write_delta(path, storage_options=opts)
        print(f"{table}: created with {df.height} rows")
        return

    stats = (
        DeltaTable(path, storage_options=opts)
        .merge(
            df.to_arrow(),
            predicate=f"t.{key} = s.{key}",
            source_alias="s",
            target_alias="t",
        )
        .when_matched_update_all()
        .when_not_matched_insert_all()
        .execute()
    )
    print(
        f"{table}: {stats['num_target_rows_inserted']} inserted, "
        f"{stats['num_target_rows_updated']} updated"
    )


def latest_per_key(df: pl.DataFrame, key: str) -> pl.DataFrame:
    return df.sort("_ingested_at").unique(subset=key, keep="last", maintain_order=True)


def new_bronze_rows(bronze_table: str, silver_table: str) -> pl.LazyFrame:
    """Incremental read: only bronze rows ingested after silver's high-water mark."""
    bronze = pl.scan_delta(f"{BRONZE}/{bronze_table}", storage_options=opts)
    silver_path = f"{SILVER}/{silver_table}"
    if not DeltaTable.is_deltatable(silver_path, storage_options=opts):
        return bronze  # first run: take everything
    watermark = (
        pl.scan_delta(silver_path, storage_options=opts)
        .select(pl.col("_ingested_at").max())
        .collect()
        .item()
    )
    return bronze.filter(pl.col("_ingested_at") > watermark)


# %% Orders
raw_orders = new_bronze_rows("orders_raw", "orders").collect()
orders = (
    raw_orders.filter(pl.col("order_id").is_not_null() & (pl.col("order_id") != ""))
    .with_columns(
        pl.col("order_date").str.to_date("%Y-%m-%d"),
        pl.col("amount").cast(pl.Decimal(18, 2)),
    )
    .pipe(latest_per_key, "order_id")
    .select("order_id", "customer_id", "order_date", "amount", "_ingested_at")
)
upsert(orders, "orders", "order_id")

# %% Customers
raw_customers = new_bronze_rows("customers_raw", "customers").collect()
customers = (
    raw_customers.filter(pl.col("customer_id").is_not_null())
    .with_columns(pl.col("customer_name").str.strip_chars())
    .pipe(latest_per_key, "customer_id")
    .select("customer_id", "customer_name", "region", "_ingested_at")
)
upsert(customers, "customers", "customer_id")
