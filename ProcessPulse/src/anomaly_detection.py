"""Machine learning and statistical anomaly detection."""

import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest


FEATURE_COLUMNS = [
    "duration_hours",
    "event_count",
    "activity_count",
    "user_count",
]


def prepare_features(features):
    """Prepare numeric features for anomaly detection."""

    if features is None:
        raise ValueError("Features cannot be None.")

    data = features.copy()

    missing = [
        column
        for column in FEATURE_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            "Missing feature columns: " + ", ".join(missing)
        )

    for column in FEATURE_COLUMNS:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce",
        )

        data[column] = data[column].replace(
            [np.inf, -np.inf],
            np.nan,
        )

        median = data[column].median()

        if pd.isna(median):
            median = 0.0

        data[column] = data[column].fillna(median)

    return data


def _small_data_detection(data):
    """Use a statistical fallback for small datasets."""

    result = data.copy()

    values = result[FEATURE_COLUMNS].astype(float)

    medians = values.median()

    deviations = (values - medians).abs()

    mad = deviations.median().replace(0, np.nan)

    scores = deviations.div(mad).replace(
        [np.inf, -np.inf],
        np.nan,
    ).fillna(0)

    result["anomaly_score"] = scores.mean(axis=1)

    if len(result) < 3:
        result["is_anomaly"] = False
    else:
        threshold = result["anomaly_score"].quantile(0.80)

        result["is_anomaly"] = (
            result["anomaly_score"] > threshold
        )

    result["detection_method"] = (
        "Small-data statistical fallback"
    )

    return result


def detect_anomalies(
    features,
    contamination=0.10,
    random_state=42,
):
    """Detect unusual cases using Isolation Forest."""

    if not 0 < contamination <= 0.5:
        raise ValueError(
            "Contamination must be greater than 0 and at most 0.5."
        )

    data = prepare_features(features)

    if data.empty:
        data["anomaly_score"] = pd.Series(dtype=float)
        data["is_anomaly"] = pd.Series(dtype=bool)
        data["detection_method"] = pd.Series(dtype=str)

        return data

    if len(data) < 5:
        return _small_data_detection(data)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )

    predictions = model.fit_predict(
        data[FEATURE_COLUMNS]
    )

    raw_scores = model.decision_function(
        data[FEATURE_COLUMNS]
    )

    data["anomaly_score"] = -raw_scores

    data["is_anomaly"] = predictions == -1

    data["detection_method"] = "Isolation Forest"

    return data