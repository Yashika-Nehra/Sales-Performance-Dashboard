"""Generate the reproducible synthetic transaction file used by the project."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "sales_transactions.csv"


def main() -> None:
    rng = np.random.default_rng(2026)
    n = 2400
    products = [
        ("P001", "Everyday Mug", "Home", 12.50),
        ("P002", "Desk Lamp", "Home", 38.00),
        ("P003", "Canvas Tote", "Accessories", 18.00),
        ("P004", "Water Bottle", "Accessories", 22.00),
        ("P005", "Wireless Mouse", "Electronics", 29.00),
        ("P006", "USB-C Hub", "Electronics", 46.00),
        ("P007", "Notebook Set", "Stationery", 15.00),
        ("P008", "Pen Pack", "Stationery", 8.50),
        ("P009", "Throw Blanket", "Home", 54.00),
        ("P010", "Headphones", "Electronics", 72.00),
        ("P011", "Travel Pouch", "Accessories", 26.00),
        ("P012", "Planner", "Stationery", 19.00),
    ]
    product_idx = rng.choice(len(products), size=n, p=[.12,.08,.09,.11,.12,.07,.10,.08,.05,.05,.06,.07])
    dates = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 366, size=n), unit="D")
    month = pd.DatetimeIndex(dates).month.to_numpy()
    seasonal = np.where(np.isin(month, [10, 11, 12]), 1.18, 1.0)
    qty = rng.choice([1, 2, 3, 4], size=n, p=[.63,.25,.09,.03])
    base_orders = np.arange(1, n + 1)
    # Every fourth line shares its order with the preceding line.
    order_num = base_orders - (base_orders // 4)
    prices = np.round(np.array([products[i][3] for i in product_idx]) * seasonal, 2)
    discounts = rng.choice([0, .05, .10, .15, .20, .25, .30], size=n, p=[.35,.15,.20,.12,.10,.06,.02])
    gross = np.round(qty * prices, 2)
    net = np.round(gross * (1 - discounts), 2)
    frame = pd.DataFrame({
        "transaction_id": np.arange(1, n + 1),
        "order_id": [f"ORD-{v:05d}" for v in order_num],
        "order_date": pd.DatetimeIndex(dates).strftime("%Y-%m-%d"),
        "customer_id": [f"CUST-{v:04d}" for v in rng.integers(1, 301, size=n)],
        "region": rng.choice(["North", "South", "East", "West"], size=n, p=[.27,.23,.25,.25]),
        "product_id": [products[i][0] for i in product_idx],
        "product_name": [products[i][1] for i in product_idx],
        "category": [products[i][2] for i in product_idx],
        "quantity": qty,
        "unit_price": prices,
        "discount_pct": discounts,
        "gross_sales": gross,
        "net_sales": net,
    })
    # Deliberate quality issues, documented in the report and data dictionary.
    frame.loc[10, "region"] = ""
    frame.loc[40, "order_date"] = "not-a-date"
    frame.loc[75, "quantity"] = 0
    frame.loc[120, "discount_pct"] = 0.8
    frame = pd.concat([frame, frame.iloc[[5, 10, 15, 20, 25, 30]]], ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT, index=False)
    print(f"Wrote {len(frame):,} synthetic rows to {OUT}")


if __name__ == "__main__":
    main()
