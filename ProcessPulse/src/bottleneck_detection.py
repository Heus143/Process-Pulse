
"""Identify potential workflow bottlenecks."""

import pandas as pd


def detect_bottlenecks(df, top_n=10):
    """
    Identify potential workflow bottlenecks using waiting times.

    Waiting time is calculated between consecutive activities
    within the same case.

    Returns:
        DataFrame containing transition counts, waiting-time
        metrics, bottleneck scores and risk levels.
    """

    columns = [
        "activity",
        "next_activity",
        "transition_count",
        "average_wait_hours",
        "median_wait_hours",
        "max_wait_hours",
        "bottleneck_score",
        "risk_level",
    ]

    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    required = {"case_id", "activity", "timestamp"}

    if not required.issubset(df.columns):
        raise ValueError(
            "Required columns: case_id, activity, timestamp."
        )

    if top_n is not None and (
        not isinstance(top_n, int) or top_n < 1
    ):
        raise ValueError("top_n must be a positive integer or None.")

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

    data = data.sort_values(
        ["case_id", "timestamp"],
        kind="stable",
    )

    # Identify the next activity within each case.
    grouped = data.groupby("case_id", sort=False)

    data["next_activity"] = grouped["activity"].shift(-1)
    data["next_timestamp"] = grouped["timestamp"].shift(-1)

    # Calculate waiting time in hours.
    data["wait_hours"] = (
        data["next_timestamp"] - data["timestamp"]
    ).dt.total_seconds() / 3600

    transitions = data.dropna(
        subset=["next_activity", "wait_hours"]
    )

    transitions = transitions[
        transitions["wait_hours"] >= 0
    ]

    if transitions.empty:
        return pd.DataFrame(columns=columns)

    # Aggregate waiting-time metrics by activity transition.
    result = (
        transitions.groupby(
            ["activity", "next_activity"],
            as_index=False,
        )
        .agg(
            transition_count=("wait_hours", "size"),
            average_wait_hours=("wait_hours", "mean"),
            median_wait_hours=("wait_hours", "median"),
            max_wait_hours=("wait_hours", "max"),
        )
    )

    # Calculate relative bottleneck score.
    maximum_wait = result["average_wait_hours"].max()

    if maximum_wait > 0:
        result["bottleneck_score"] = (
            result["average_wait_hours"]
            / maximum_wait
            * 100
        )
    else:
        result["bottleneck_score"] = 0.0

    # Assign relative risk levels.
    result["risk_level"] = result["bottleneck_score"].apply(
        lambda score: (
            "High" if score >= 75
            else "Medium" if score >= 40
            else "Low"
        )
    )

    # Rank transitions by average waiting time.
    result = result.sort_values(
        ["average_wait_hours", "transition_count"],
        ascending=[False, False],
    )

    if top_n is not None:
        result = result.head(top_n)

    return result[columns].reset_index(drop=True)


def build_bottleneck_summary(bottlenecks):
    """Generate a concise bottleneck summary."""

    if bottlenecks is None or bottlenecks.empty:
        return {
            "total_transitions_analyzed": 0,
            "high_risk_transitions": 0,
            "average_wait_hours": 0.0,
            "highest_wait_transition": "None",
        }

    high_risk = int(
        (bottlenecks["risk_level"] == "High").sum()
    )

    highest = bottlenecks.iloc[0]

    return {
        "total_transitions_analyzed": len(bottlenecks),
        "high_risk_transitions": high_risk,
        "average_wait_hours": float(
            bottlenecks["average_wait_hours"].mean()
        ),
        "highest_wait_transition": (
            f"{highest['activity']} → {highest['next_activity']}"
        ),
    }
