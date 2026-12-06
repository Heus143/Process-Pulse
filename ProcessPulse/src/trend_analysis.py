"""Historical process trend analysis."""

import pandas as pd


def build_historical_trends(df, frequency="D"):
    """
    Calculate historical process trends.

    Supported frequencies:
    D = Daily
    W = Weekly
    ME = Month end
    """

    columns = [
        "period",
        "event_count",
        "case_count",
        "activity_count",
        "average_events_per_case",
    ]

    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    required = {"case_id", "activity", "timestamp"}

    if not required.issubset(df.columns):
        raise ValueError(
            "Required columns: case_id, activity, timestamp."
        )

    data = df.copy()

    data["timestamp"] = pd.to_datetime(
        data["timestamp"],
        errors="coerce",
        utc=True,
    )

    data = data.dropna(
        subset=["case_id", "activity", "timestamp"]
    )

    if data.empty:
        return pd.DataFrame(columns=columns)

    frequency_aliases = {
        "D": "D",
        "W": "W",
        "ME": "ME",
        "M": "ME",
    }

    if frequency not in frequency_aliases:
        raise ValueError(
            "Frequency must be D, W or ME."
        )

    alias = frequency_aliases[frequency]

    data["period"] = (
        data["timestamp"]
        .dt.tz_convert(None)
        .dt.to_period(alias)
        .dt.start_time
    )

    trends = (
        data.groupby("period")
        .agg(
            event_count=("activity", "size"),
            case_count=("case_id", "nunique"),
            activity_count=("activity", "nunique"),
        )
        .reset_index()
    )

    trends["average_events_per_case"] = (
        trends["event_count"]
        / trends["case_count"].replace(0, pd.NA)
    )

    return trends[columns].sort_values(
        "period"
    ).reset_index(drop=True)


def calculate_trend_summary(trends):
    """Summarize changes between historical periods."""

    if trends is None or trends.empty:
        return {
            "total_periods": 0,
            "total_events": 0,
            "average_events": 0.0,
            "event_change_percentage": 0.0,
        }

    first_events = float(
        trends["event_count"].iloc[0]
    )

    last_events = float(
        trends["event_count"].iloc[-1]
    )

    if first_events > 0:
        change = (
            (last_events - first_events)
            / first_events
        ) * 100
    else:
        change = 0.0

    return {
        "total_periods": len(trends),
        "total_events": int(
            trends["event_count"].sum()
        ),
        "average_events": float(
            trends["event_count"].mean()
        ),
        "event_change_percentage": float(change),
    }