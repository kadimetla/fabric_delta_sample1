# %% [markdown]
# # Gold: business-ready tables (DuckDB SQL + delta-rs)
# Builds a customer dimension and a daily sales fact from silver.
# Gold tables are rebuilt in full each run (mode="overwrite").

# %%
import duckdb
import polars as pl
from deltalake import write_deltalake

from config import GOLD, SILVER, storage_options

opts = storage_options()

# %%
# Polars reads the Delta tables (works locally and on OneLake with a token);
# DuckDB then queries the DataFrames directly by variable name.
orders = pl.read_delta(f"{SILVER}/orders", storage_options=opts)
customers = pl.read_delta(f"{SILVER}/customers", storage_options=opts)

con = duckdb.connect()

dim_customer = con.sql("""
    SELECT customer_id, customer_name, region
    FROM customers
    ORDER BY customer_id
""").to_arrow_table()

fact_sales_daily = con.sql("""
    SELECT o.order_date,
           c.region,
           count(*)       AS orders,
           sum(o.amount)  AS revenue
    FROM orders o
    JOIN customers c USING (customer_id)
    GROUP BY ALL
    ORDER BY o.order_date, c.region
""").to_arrow_table()

# %%
write_deltalake(f"{GOLD}/dim_customer", dim_customer, mode="overwrite",
                schema_mode="overwrite", storage_options=opts)
write_deltalake(f"{GOLD}/fact_sales_daily", fact_sales_daily, mode="overwrite",
                schema_mode="overwrite", partition_by=["region"], storage_options=opts)
print(f"dim_customer: {dim_customer.num_rows} rows")
print(f"fact_sales_daily: {fact_sales_daily.num_rows} rows")

# %%
print(con.sql("SELECT * FROM fact_sales_daily LIMIT 10"))
