import numpy as np
import pandas as pd

FEATURE_NAMES = [
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_28",
    "rolling_std_7",
    "weekly_sin",
    "weekly_cos",
    "annual_sin",
    "annual_cos",
    "time_index"
]


def feature_vector(history, target_date):

    values = np.asarray(history, dtype=float)

    if len(values) < 28:
        raise ValueError("At least 28 historical days required")

    date = pd.Timestamp(target_date)

    weekly_angle = 2 * np.pi * date.day_of_week / 7
    annual_angle = 2 * np.pi * (date.day_of_year - 1) / 365.25

    return np.array([
        values[-1],
        values[-7],
        values[-14],
        values[-28],
        np.mean(values[-7:]),
        np.mean(values[-14:]),
        np.mean(values[-28:]),
        np.std(values[-7:]),
        np.sin(weekly_angle),
        np.cos(weekly_angle),
        np.sin(annual_angle),
        np.cos(annual_angle),
        len(values)
    ], dtype=float)


def build_training_matrix(history, dates):

    values = np.asarray(history, dtype=float)

    if len(values) != len(dates) or len(values) <= 28:
        raise ValueError("Invalid training data")

    X = []
    y = []

    for i in range(28, len(values)):

        X.append(
            feature_vector(values[:i], dates[i])
        )

        y.append(values[i])

    return np.asarray(X), np.asarray(y)
