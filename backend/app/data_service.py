from pathlib import Path
import pandas as pd
import numpy as np

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "retail_sales.csv"

REQUIRED_COLUMNS = [
    "date",
    "product_id",
    "product_name",
    "category",
    "units_sold"
]


def load_sales(source=DATA_PATH):

    df = pd.read_csv(
        source,
        dtype={
            "product_id": "string",
            "product_name": "string",
            "category": "string"
        }
    )

    missing = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    df = df[REQUIRED_COLUMNS].copy()

    if df.empty:
        raise ValueError("Dataset is empty")

    if df.isnull().any().any():
        raise ValueError("Dataset contains missing values")

    for column in ["product_id", "product_name", "category"]:
        df[column] = df[column].str.strip()

        if df[column].eq("").any():
            raise ValueError(f"Empty values in {column}")

    df["date"] = pd.to_datetime(
        df["date"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    df["units_sold"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce"
    )

    if df["date"].isna().any():
        raise ValueError("Invalid dates detected")

    units = df["units_sold"].to_numpy(dtype=float)

    if not np.isfinite(units).all():
        raise ValueError("Invalid sales values detected")

    if ((units < 0) | (units > 1_000_000_000) | (units % 1 != 0)).any():
        raise ValueError("Sales must be valid non-negative integers")

    df["units_sold"] = df["units_sold"].astype("int64")

    if df.duplicated(["date", "product_id"]).any():
        raise ValueError("Duplicate product-date records detected")

    df = df.sort_values(["product_id", "date"]).reset_index(drop=True)

    for product_id, group in df.groupby("product_id"):

        if len(group) < 120:
            raise ValueError(f"{product_id} requires at least 120 days")

        expected_days = (group["date"].max() - group["date"].min()).days + 1

        if len(group) != expected_days:
            raise ValueError(f"Missing daily records for {product_id}")

        if group["product_name"].nunique() != 1 or group["category"].nunique() != 1:
            raise ValueError(f"Inconsistent product details for {product_id}")

    return df


def summarize_sales(df):

    return {
        "total_records": int(len(df)),
        "total_products": int(df["product_id"].nunique()),
        "total_categories": int(df["category"].nunique()),
        "total_units_sold": int(df["units_sold"].sum()),
        "average_units_per_record": round(float(df["units_sold"].mean()), 2),
        "start_date": df["date"].min().strftime("%Y-%m-%d"),
        "end_date": df["date"].max().strftime("%Y-%m-%d")
    }
