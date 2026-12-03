# sample1: Delta Lake without Spark

Examples of working with Delta tables using `deltalake` (delta-rs), Polars and DuckDB.

## Basic Delta table

```sh
uv run main.py
```

Creates `./data/people`, then appends, updates, deletes, queries with SQL, time-travels and shows history.

## Medallion pipeline (bronze → silver → gold)

`medallion/` holds three notebooks written as Python scripts with `# %%` cells:

| Notebook | Tools | What it does |
|---|---|---|
| `nb_bronze.py` | Polars | Appends new landing CSVs to bronze tables as raw text, with `_source_file` and `_ingested_at`. Files already loaded are skipped. |
| `nb_silver.py` | Polars + delta-rs MERGE | Reads only bronze rows newer than silver's latest `_ingested_at`, cleans, dedupes and upserts. |
| `nb_gold.py` | DuckDB + delta-rs | Rebuilds `dim_customer` and `fact_sales_daily` (partitioned by region). |

Run locally:

```sh
uv run medallion/make_sample_data.py   # drop a batch of sample CSVs
uv run medallion/run_all.py            # bronze -> silver -> gold
```

Local Lakehouses live under `./data/lakehouse/{bronze,silver,gold}`.

### In Microsoft Fabric

`medallion/config.py` detects a Fabric Python notebook (via `notebookutils`) and switches to OneLake paths with a storage token. Workspaces follow the "engineering + consumption" layout:

- `Sales-Data-Prod`: `bronze` and `silver` Lakehouses
- `Sales-Gold-Prod`: `gold` Lakehouse

To use it in Fabric:

1. Override the workspace names with `FABRIC_DATA_WORKSPACE` / `FABRIC_GOLD_WORKSPACE`, or edit `config.py`.
2. Attach `bronze` as each notebook's default Lakehouse so `Files/landing` is mounted.
3. Paste `config.py` into the first cell of each notebook, or upload it as a notebook resource.
4. Run the three notebooks in order from a Data Pipeline.
