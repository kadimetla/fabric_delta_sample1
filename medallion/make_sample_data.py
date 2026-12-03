"""Drop sample CSV files into the landing folder (local testing only).

Each run adds a new batch of orders, including some updates to existing
orders, so you can see silver's MERGE handle new and changed rows.
"""

import random
from datetime import date, datetime, timedelta
from pathlib import Path

import polars as pl

from config import LANDING

REGIONS = {"C001": "North", "C002": "South", "C003": "East", "C004": "West", "C005": "North"}


def main() -> None:
    landing = Path(LANDING)
    landing.mkdir(parents=True, exist_ok=True)
    batch = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    customers = pl.DataFrame(
        {
            "customer_id": list(REGIONS),
            "customer_name": ["Acme", "Globex", "Initech", "Umbrella", "Hooli"],
            "region": list(REGIONS.values()),
        }
    )
    customers.write_csv(landing / f"customers_{batch}.csv")

    rng = random.Random()
    start = rng.randint(1, 10)
    rows = []
    for i in range(start, start + 8):  # overlapping ids across runs -> updates
        rows.append(
            {
                "order_id": f"O{i:04d}",
                "customer_id": rng.choice(list(REGIONS)),
                "order_date": (date(2026, 11, 1) + timedelta(days=i % 7)).isoformat(),
                "amount": f"{rng.uniform(20, 500):.2f}",
            }
        )
    rows.append({"order_id": "", "customer_id": "C001", "order_date": "2026-11-02", "amount": "10.00"})  # bad row
    pl.DataFrame(rows).write_csv(landing / f"orders_{batch}.csv")

    print(f"Wrote customers_{batch}.csv and orders_{batch}.csv to {landing}")


if __name__ == "__main__":
    main()
