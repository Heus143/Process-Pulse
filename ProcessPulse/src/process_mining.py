"""Process metrics, workflow transitions and process paths."""

import pandas as pd


def _prepare_event_log(df):
    """Return a safely sorted event log."""

    required = {"case_id", "activity", "timestamp"}

    if df is None or df.empty:
        return pd.DataFrame(
            columns=["case_id", "activity", "timestamp", "user"]
        )

    if not required.issubset(df.columns):
        raise ValueError(
            "Event log must contain case_id, activity and timestamp."
        )

    data = df.copy()

    if "user" not in data.columns:
        data["user"] = "Unknown"

    data["timestamp"] = pd.to_datetime(
        data["timestamp"],
        errors="coerce",
        utc=True,
    )

    data = data.dropna(
        subset=["case_id", "activity", "timestamp"]
    )

    return data.sort_values(
        ["case_id", "timestamp"],
        kind="stable",
    ).reset_index(drop=True)


def build_case_metrics(df):
    """Calculate case-level execution metrics."""

    data = _prepare_event_log(df)

    columns = [
        "case_id",
        "start_time",
        "end_time",
        "duration_hours",
        "event_count",
        "activity_count",
        "user_count",
        "activity_path",
    ]

    if data.empty:
        return (
            pd.DataFrame(columns=columns),
            pd.DataFrame(
                columns=[
                    "case_id",
                    "duration_hours",
                    "event_count",
                    "activity_count",
                    "user_count",
                ]
            ),
        )

    records = []

    for case_id, group in data.groupby("case_id", sort=False):

        group = group.sort_values("timestamp")

        start_time = group["timestamp"].iloc[0]
        end_time = group["timestamp"].iloc[-1]

        activities = group["activity"].astype(str).tolist()

        records.append({
            "case_id": case_id,
            "start_time": start_time,
            "end_time": end_time,
            "duration_hours": (
                end_time - start_time
            ).total_seconds() / 3600,
            "event_count": len(group),
            "activity_count": group["activity"].nunique(),
            "user_count": group["user"].nunique(),
            "activity_path": " → ".join(activities),
        })

    cases = pd.DataFrame(records)

    features = cases[
        [
            "case_id",
            "duration_hours",
            "event_count",
            "activity_count",
            "user_count",
        ]
    ].copy()

    return cases, features


def build_activity_metrics(df):
    """Calculate event and case counts for each activity."""

    data = _prepare_event_log(df)

    if data.empty:
        return pd.DataFrame(
            columns=["activity", "event_count", "case_count"]
        )

    result = (
        data.groupby("activity")
        .agg(
            event_count=("activity", "size"),
            case_count=("case_id", "nunique"),
        )
        .reset_index()
        .sort_values("event_count", ascending=False)
    )

    return result.reset_index(drop=True)


def build_transition_metrics(df, top_n=15):
    """Calculate consecutive activity transitions per case."""

    data = _prepare_event_log(df)

    columns = ["from_activity", "to_activity", "count"]

    if data.empty:
        return pd.DataFrame(columns=columns)

    data["next_activity"] = (
        data.groupby("case_id")["activity"].shift(-1)
    )

    transitions = data.dropna(subset=["next_activity"])

    if transitions.empty:
        return pd.DataFrame(columns=columns)

    result = (
        transitions.groupby(
            ["activity", "next_activity"]
        )
        .size()
        .reset_index(name="count")
        .rename(columns={
            "activity": "from_activity",
            "next_activity": "to_activity",
        })
        .sort_values("count", ascending=False)
        .reset_index(drop=True)
    )

    if top_n is not None:
        result = result.head(top_n)

    return result


def build_process_flow_metrics(df):
    """Build activity nodes, transition edges and frequent paths."""

    data = _prepare_event_log(df)

    node_columns = [
        "activity",
        "event_count",
        "case_count",
        "is_start_activity",
        "is_end_activity",
    ]

    path_columns = ["activity_path", "case_count"]

    if data.empty:
        return (
            pd.DataFrame(columns=node_columns),
            pd.DataFrame(
                columns=["from_activity", "to_activity", "count"]
            ),
            pd.DataFrame(columns=path_columns),
        )

    activity_nodes = (
        data.groupby("activity")
        .agg(
            event_count=("activity", "size"),
            case_count=("case_id", "nunique"),
        )
        .reset_index()
    )

    first_activities = (
        data.groupby("case_id", sort=False)
        .first()["activity"]
        .value_counts()
    )

    last_activities = (
        data.groupby("case_id", sort=False)
        .last()["activity"]
        .value_counts()
    )

    activity_nodes["is_start_activity"] = (
        activity_nodes["activity"]
        .map(first_activities)
        .fillna(0)
        .gt(0)
    )

    activity_nodes["is_end_activity"] = (
        activity_nodes["activity"]
        .map(last_activities)
        .fillna(0)
        .gt(0)
    )

    transition_edges = build_transition_metrics(
        data,
        top_n=None,
    )

    path_records = []

    for case_id, group in data.groupby("case_id", sort=False):

        activities = group["activity"].astype(str).tolist()

        path_records.append(
            " → ".join(activities)
        )

    process_paths = (
        pd.Series(path_records, name="activity_path")
        .value_counts()
        .reset_index()
    )

    process_paths.columns = path_columns
    process_paths = process_paths.head(10)

    return (
        activity_nodes,
        transition_edges,
        process_paths,
    )


def build_process_summary(df, cases, scored):
    """Create an executive summary of process performance."""

    data = _prepare_event_log(df)

    total_cases = (
        int(data["case_id"].nunique())
        if not data.empty else 0
    )

    total_events = len(data)
    activity_count = (
        int(data["activity"].nunique())
        if not data.empty else 0
    )

    if cases is not None and not cases.empty:
        average_duration = float(
            cases["duration_hours"].mean()
        )
        median_duration = float(
            cases["duration_hours"].median()
        )
    else:
        average_duration = 0.0
        median_duration = 0.0

    flagged_cases = 0

    if (
        scored is not None
        and not scored.empty
        and "is_anomaly" in scored.columns
    ):
        flagged_cases = int(
            scored["is_anomaly"].fillna(False).sum()
        )

    anomaly_percentage = (
        flagged_cases / total_cases * 100
        if total_cases else 0.0
    )

    top_activities = {}

    if not data.empty:
        top_activities = (
            data["activity"]
            .value_counts()
            .head(5)
            .to_dict()
        )

    return {
        "total_cases": total_cases,
        "total_events": total_events,
        "activity_count": activity_count,
        "average_duration_hours": average_duration,
        "median_duration_hours": median_duration,
        "flagged_cases": flagged_cases,
        "top_activities": top_activities,
        "anomaly_percentage": anomaly_percentage,
    }