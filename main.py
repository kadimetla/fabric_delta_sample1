"""Sample: create, append to, update, query and time-travel a Delta table
using the `deltalake` (delta-rs) package -- no Spark needed."""

import pyarrow as pa
from deltalake import DeltaTable, QueryBuilder, write_deltalake

TABLE_PATH = "./data/people"


def show(dt: DeltaTable) -> None:
    # Query the table with SQL (DataFusion engine bundled in deltalake)
    result = QueryBuilder().register("people", dt).execute(
        "SELECT * FROM people ORDER BY id"
    )
    for row in pa.table(result.read_all()).to_pylist():
        print("  ", row)


def main() -> None:
    # 1. Create the table (mode="overwrite" so re-running the script works)
    data = pa.table(
        {
            "id": pa.array([1, 2, 3], pa.int64()),
            "name": ["Alice", "Bob", "Carol"],
            "country": ["US", "IN", "UK"],
        }
    )
    write_deltalake(TABLE_PATH, data, mode="overwrite", partition_by=["country"])

    # 2. Append more rows -> new table version
    more = pa.table(
        {
            "id": pa.array([4, 5], pa.int64()),
            "name": ["Dave", "Eve"],
            "country": ["US", "IN"],
        }
    )
    write_deltalake(TABLE_PATH, more, mode="append")

    # 3. Read it back
    dt = DeltaTable(TABLE_PATH)
    print(f"Version: {dt.version()}")
    print("All rows:")
    show(dt)

    # 4. Update / delete in place (each is a new commit)
    dt.update(predicate="id = 2", updates={"name": "'Bobby'"})
    dt.delete(predicate="country = 'UK'")
    print(f"\nAfter update + delete (version {dt.version()}):")
    show(dt)

    # 5. Time travel back to the first version written by this run
    first = dt.version() - 3  # the overwrite from step 1
    print(f"\nTime travel to version {first}:")
    show(DeltaTable(TABLE_PATH, version=first))

    # 6. Commit history (newest first)
    print("\nHistory:")
    for h in dt.history(limit=4):
        print(f"   v{h['version']}: {h['operation']}")


if __name__ == "__main__":
    main()
