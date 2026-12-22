import sys
import zipfile
from io import BytesIO
from pathlib import Path

import pandas as pd

zip_path = Path(sys.argv[1])

with zipfile.ZipFile(zip_path) as archive:

    excel_name = next(
        name for name in archive.namelist()
        if name.lower().endswith(".xlsx")
    )

    raw = pd.read_excel(
        BytesIO(archive.read(excel_name)),
        usecols=[
            "InvoiceNo", "StockCode", "Description",
            "Quantity", "InvoiceDate", "UnitPrice", "Country"
        ],
        dtype={
            "InvoiceNo": "string",
            "StockCode": "string"
        }
    )

print("Original transactions:", len(raw))

raw["StockCode"] = raw["StockCode"].str.strip().str.upper()

raw["InvoiceDate"] = pd.to_datetime(
    raw["InvoiceDate"], errors="coerce"
)

raw["date"] = raw["InvoiceDate"].dt.normalize()

dates = pd.date_range(
    "2010-12-01",
    "2011-12-08",
    freq="D"
)

df = raw[
    raw["InvoiceNo"].notna()
    & ~raw["InvoiceNo"].str.upper().str.startswith("C", na=False)
    & raw["StockCode"].str.fullmatch(r"\d{5}[A-Z]?", na=False)
    & (raw["Quantity"] > 0)
    & (raw["UnitPrice"] > 0)
    & (raw["Country"] == "United Kingdom")
    & raw["date"].between(dates[0], dates[-1])
].copy()

cutoff = dates[-1] - pd.Timedelta(days=60)

training = df[df["date"] <= cutoff]

products = (
    training.groupby("StockCode")["Quantity"]
    .sum()
    .nlargest(8)
    .index
    .tolist()
)

records = []

for product_id in products:

    group = df[df["StockCode"] == product_id]

    names = training.loc[
        training["StockCode"] == product_id,
        "Description"
    ].dropna().astype(str).str.strip()

    names = names[names.ne("")].mode()

    product_name = (
        names.iloc[0][:100]
        if len(names) else product_id
    )

    daily = (
        group.groupby("date")["Quantity"]
        .sum()
        .reindex(dates, fill_value=0)
    )

    for date, quantity in daily.items():

        records.append({
            "date": date.strftime("%Y-%m-%d"),
            "product_id": product_id,
            "product_name": product_name,
            "category": "Uncategorized",
            "units_sold": int(quantity)
        })

output = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "uci_retail_daily.csv"
)

result = pd.DataFrame(records)

result.to_csv(output, index=False)

print("Real dataset prepared")
print("Products:", result["product_id"].nunique())
print("Daily records:", len(result))
print("Saved to:", output)
