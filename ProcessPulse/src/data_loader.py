"""Load and validate process event log data."""

from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = ["case_id", "activity", "timestamp"]
OPTIONAL_COLUMNS = ["user"]


def load_event_log(source):
    """Load a CSV event log and normalize its columns."""

    try:
        df = pd.read_csv(
            source,
            encoding="utf-8-sig",
            dtype={
                "case_id": "string",
                "activity": "string",
                "user": "string",
            },
        )
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The uploaded CSV file is empty.") from exc
    except FileNotFoundError as exc:
        raise ValueError(f"CSV file not found: {source}") from exc
    except Exception as exc:
        raise ValueError(f"Unable to read CSV file: {exc}") from exc

    if df.empty and len(df.columns) == 0:
        raise ValueError("The uploaded CSV file has no columns.")

    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    if df.columns.duplicated().any():
        raise ValueError("CSV contains duplicate column names.")

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing)
        )

    for column in OPTIONAL_COLUMNS:
        if column not in df.columns:
            df[column] = "Unknown"

    for column in ["case_id", "activity", "user"]:
        df[column] = df[column].astype("string").str.strip()

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True,
    )

    return df


def validate_event_log(df):
    """Return validation errors for an event log."""

    errors = []

    if df is None:
        return ["No event log was provided."]

    if not isinstance(df, pd.DataFrame):
        return ["Input must be a pandas DataFrame."]

    if df.empty:
        return ["Event log contains no records."]

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        errors.append(
            "Missing required columns: " + ", ".join(missing)
        )
        return errors

    for column in REQUIRED_COLUMNS:
        if df[column].isna().any():
            errors.append(
                f"Column '{column}' contains missing values."
            )

        if (
            df[column].astype("string").str.strip().eq("").any()
        ):
            errors.append(
                f"Column '{column}' contains blank values."
            )

    if df["timestamp"].isna().any():
        errors.append(
            "Timestamp column contains invalid or missing timestamps."
        )

    if df["case_id"].nunique(dropna=True) < 1:
        errors.append("At least one valid case is required.")

    if df["activity"].nunique(dropna=True) < 1:
        errors.append("At least one valid activity is required.")

    return errors