from pathlib import Path
import pandas as pd
import numpy as np

rng = np.random.default_rng(42)

products = [
    ("P001", "Laptop", "Electronics", 25),
    ("P002", "Smartphone", "Electronics", 65),
    ("P003", "Headphones", "Electronics", 85),
    ("P004", "Running Shoes", "Fashion", 55),
    ("P005", "T-Shirt", "Fashion", 110),
    ("P006", "Coffee", "Grocery", 140),
    ("P007", "Rice", "Grocery", 180),
    ("P008", "Office Chair", "Furniture", 18)
]

dates = pd.date_range(
    end="2026-12-20",
    periods=540,
    freq="D"
)

records = []

for product_id, name, category, base in products:

    for day, date in enumerate(dates):

        trend = 1 + day * 0.0008
        weekly = 1.20 if date.dayofweek >= 5 else 1.0

        seasonal = 1 + 0.15 * np.sin(
            2 * np.pi * day / 365
        )

        noise = rng.normal(0, base * 0.12)

        sales = max(
            0,
            round(base * trend * weekly * seasonal + noise)
        )

        records.append({
            "date": date.strftime("%Y-%m-%d"),
            "product_id": product_id,
            "product_name": name,
            "category": category,
            "units_sold": sales
        })

df = pd.DataFrame(records)

output = Path(__file__).resolve().parents[1] / "data"
output.mkdir(exist_ok=True)

df.to_csv(output / "retail_sales.csv", index=False)

print("\n===== DATASET CREATED =====")
print("Total records:", len(df))
print("Total products:", df["product_id"].nunique())
print("Days per product:", len(dates))
print("\nSample data:")
print(df.head(10).to_string(index=False))
