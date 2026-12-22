import os
import pandas as pd

from io import BytesIO
from functools import lru_cache
from threading import BoundedSemaphore

from fastapi import (
    FastAPI, HTTPException, Query,
    Depends, UploadFile, File
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import Base, engine, get_db
from app.auth import router as auth_router, current_user, User
from app.models import UserDataset
from app.data_service import (
    load_sales, summarize_sales, DATA_PATH
)
from app.forecast_service import forecast_product
from app.inventory_service import recommend_inventory

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="DemandLens",
    description="Intelligent Retail Forecasting and Inventory Management",
    version="1.0.0"
)

origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "FRONTEND_ORIGIN",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"]
)

app.include_router(auth_router)

MAX_BYTES = 1024 * 1024
MAX_ROWS = 10000
MAX_PRODUCTS = 20

forecast_slot = BoundedSemaphore(1)


def workspace_data(user, db):

    dataset = db.get(UserDataset, user.id)

    if dataset is None:
        return load_sales(), None

    return load_sales(BytesIO(dataset.content)), dataset


@lru_cache(maxsize=32)
def demo_forecast(product_id, horizon):

    return forecast_product(
        load_sales(),
        product_id,
        horizon
    )


def run_forecast(df, dataset, product_id, horizon):

    if not forecast_slot.acquire(blocking=False):
        raise HTTPException(
            503,
            "Forecast engine is busy. Please retry shortly."
        )

    try:

        if dataset is None:
            return demo_forecast(product_id, horizon)

        return forecast_product(df, product_id, horizon)

    finally:
        forecast_slot.release()


@app.get("/")
def home():

    return {
        "application": "DemandLens",
        "message": "Backend is running"
    }


@app.get("/api/health")
def health():

    return {
        "application": "DemandLens",
        "version": "1.0.0",
        "status": "UP"
    }


@app.get("/api/summary")
def summary(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    return summarize_sales(df)


@app.get("/api/products")
def products(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    result = df.groupby(
        ["product_id", "product_name", "category"],
        as_index=False
    )["units_sold"].sum()

    return result.to_dict(orient="records")


@app.get("/api/sales/trend")
def sales_trend(
    product_id: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    if product_id is not None:

        df = df[df["product_id"] == product_id]

        if df.empty:
            raise HTTPException(404, "Product not found")

    result = df.groupby(
        "date",
        as_index=False
    )["units_sold"].sum()

    result["date"] = result["date"].dt.strftime("%Y-%m-%d")

    return result.to_dict(orient="records")


@app.get("/api/forecast/{product_id}")
def forecast(
    product_id: str,
    horizon: int = Query(default=30, ge=1, le=30),
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    try:
        return run_forecast(
            df, dataset, product_id, horizon
        )

    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/inventory/{product_id}")
def inventory(
    product_id: str,
    stock_on_hand: int = Query(default=100, ge=0),
    lead_time_days: int = Query(default=7, ge=1, le=30),
    review_period_days: int = Query(default=7, ge=1, le=30),
    buffer_days: int = Query(default=3, ge=0, le=30),
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    try:

        result = run_forecast(
            df, dataset, product_id, 30
        )

        recommendation = recommend_inventory(
            result["forecast"],
            stock_on_hand,
            lead_time_days,
            review_period_days,
            buffer_days
        )

        return {
            "product_id": product_id,
            "product_name": result["product_name"],
            "forecasting_model": result["selected_model"],
            **recommendation
        }

    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/dataset")
def dataset_info(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    df, dataset = workspace_data(user, db)

    return {
        "source": "uploaded" if dataset else "demo",
        "filename": dataset.filename if dataset else "retail_sales.csv",
        **summarize_sales(df)
    }


@app.get("/api/dataset/sample")
def download_sample(
    user: User = Depends(current_user)
):

    return FileResponse(
        DATA_PATH,
        media_type="text/csv",
        filename="retail_sales_sample.csv"
    )


@app.post("/api/dataset")
def upload_dataset(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    filename = (
        (file.filename or "dataset.csv")
        .replace("\\", "/")
        .split("/")[-1][:160]
    )

    if not filename.lower().endswith(".csv"):
        raise HTTPException(400, "Only CSV files are supported")

    raw = file.file.read(MAX_BYTES + 1)

    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "CSV file must be below 1 MB")

    try:
        df = load_sales(BytesIO(raw))

    except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
        raise HTTPException(400, f"Invalid dataset: {exc}")

    if len(df) > MAX_ROWS:
        raise HTTPException(400, "Maximum 10000 records allowed")

    if df["product_id"].nunique() > MAX_PRODUCTS:
        raise HTTPException(400, "Maximum 20 products allowed")

    for column in ["product_id", "product_name", "category"]:

        if df[column].str.len().gt(100).any():
            raise HTTPException(
                400, f"{column} exceeds 100 characters"
            )

    content = df.to_csv(
        index=False,
        date_format="%Y-%m-%d"
    ).encode("utf-8")

    dataset = db.get(UserDataset, user.id)

    if dataset is None:

        dataset = UserDataset(
            owner_id=user.id,
            filename=filename,
            content=content
        )

        db.add(dataset)

    else:

        dataset.filename = filename
        dataset.content = content

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409, "Dataset changed concurrently. Please retry."
        )

    return {
        "message": "Dataset saved successfully",
        "source": "uploaded",
        "filename": filename,
        **summarize_sales(df)
    }


@app.delete("/api/dataset")
def reset_dataset(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):

    dataset = db.get(UserDataset, user.id)

    if dataset is not None:

        db.delete(dataset)
        db.commit()

    return {
        "message": "Restored synthetic demo dataset"
    }
