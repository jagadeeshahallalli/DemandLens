import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

from app.features import (
    feature_vector,
    build_training_matrix
)

MODELS = [
    "Seasonal Naive",
    "Random Forest",
    "XGBoost"
]


def train_model(name, values, dates):

    if name == "Seasonal Naive":
        return None

    X, y = build_training_matrix(values, dates)

    if name == "Random Forest":

        model = RandomForestRegressor(
            n_estimators=80,
            max_depth=8,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=1
        )

    elif name == "XGBoost":

        model = XGBRegressor(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.05,
            objective="reg:squarederror",
            tree_method="hist",
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=42,
            n_jobs=1
        )

    else:
        raise ValueError("Unknown model")

    model.fit(X, y)

    return model


def predict_sequence(name, model, history, future_dates):

    current = list(map(float, history))
    predictions = []

    for date in future_dates:

        if name == "Seasonal Naive":
            prediction = current[-7]

        else:

            X = feature_vector(current, date).reshape(1, -1)
            prediction = float(model.predict(X)[0])

        prediction = max(0.0, prediction)

        predictions.append(prediction)
        current.append(prediction)

    return np.asarray(predictions)


def evaluate(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))

    denominator = float(np.sum(np.abs(actual)))

    wape = (
        float(np.sum(np.abs(errors)) / denominator * 100)
        if denominator > 0 else None
    )

    return {
        "mae": mae,
        "rmse": rmse,
        "wape": wape
    }


def rounded_metrics(metrics):

    return {
        key: round(value, 3) if value is not None else None
        for key, value in metrics.items()
    }


def forecast_product(df, product_id, horizon=30):

    if not 1 <= horizon <= 30:
        raise ValueError("Forecast horizon must be 1 to 30 days")

    product = df[
        df["product_id"] == product_id
    ].sort_values("date")

    if len(product) < 120:
        raise ValueError("Product missing or insufficient data")

    values = product["units_sold"].to_numpy(dtype=float)
    dates = product["date"].tolist()

    train_end = len(values) - 60
    validation_end = len(values) - 30

    results = []
    validation_scores = {}
    test_predictions = {}

    for name in MODELS:

        model = train_model(
            name,
            values[:train_end],
            dates[:train_end]
        )

        validation_pred = predict_sequence(
            name,
            model,
            values[:train_end],
            dates[train_end:validation_end]
        )

        validation_metrics = evaluate(
            values[train_end:validation_end],
            validation_pred
        )

        validation_scores[name] = validation_metrics["mae"]

        test_model = train_model(
            name,
            values[:validation_end],
            dates[:validation_end]
        )

        test_pred = predict_sequence(
            name,
            test_model,
            values[:validation_end],
            dates[validation_end:]
        )

        test_metrics = evaluate(
            values[validation_end:],
            test_pred
        )

        test_predictions[name] = test_pred

        results.append({
            "model": name,
            "validation": rounded_metrics(validation_metrics),
            "test": rounded_metrics(test_metrics)
        })

    best_model = min(
        validation_scores,
        key=validation_scores.get
    )

    final_model = train_model(
        best_model,
        values,
        dates
    )

    future_dates = pd.date_range(
        start=dates[-1] + pd.Timedelta(days=1),
        periods=horizon,
        freq="D"
    )

    future_predictions = predict_sequence(
        best_model,
        final_model,
        values,
        future_dates
    )

    return {
        "product_id": str(product_id),
        "product_name": str(product.iloc[0]["product_name"]),
        "selected_model": best_model,
        "selection_metric": "Validation MAE",
        "training_days": train_end,
        "validation_days": 30,
        "test_days": 30,
        "models": results,
        "total_predicted_demand": round(
            float(np.sum(future_predictions)), 2
        ),
        "forecast": [
            {
                "date": date.strftime("%Y-%m-%d"),
                "predicted_units": round(float(prediction), 2)
            }
            for date, prediction in zip(
                future_dates,
                future_predictions
            )
        ],
        "backtest": [
            {
                "date": date.strftime("%Y-%m-%d"),
                "actual": float(actual),
                "predicted": round(float(predicted), 2)
            }
            for date, actual, predicted in zip(
                dates[validation_end:],
                values[validation_end:],
                test_predictions[best_model]
            )
        ]
    }
