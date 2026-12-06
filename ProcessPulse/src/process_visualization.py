
"""Interactive process flow visualization for ProcessPulse."""

import pandas as pd
import plotly.graph_objects as go


def create_process_flow_figure(
    activity_nodes,
    transition_edges,
    title="Process Flow Visualization",
):
    """Create an interactive Sankey diagram of workflow transitions."""

    required_node_columns = {
        "activity",
        "event_count",
        "case_count",
        "is_start_activity",
        "is_end_activity",
    }

    required_edge_columns = {
        "from_activity",
        "to_activity",
        "count",
    }

    if activity_nodes is None or activity_nodes.empty:
        return _empty_figure("No activity data available.")

    if transition_edges is None or transition_edges.empty:
        return _empty_figure("No process transitions available.")

    if not required_node_columns.issubset(activity_nodes.columns):
        return _empty_figure("Activity data has an invalid structure.")

    if not required_edge_columns.issubset(transition_edges.columns):
        return _empty_figure("Transition data has an invalid structure.")

    nodes = activity_nodes.copy()
    edges = transition_edges.copy()

    nodes["activity"] = nodes["activity"].astype(str)
    edges["from_activity"] = edges["from_activity"].astype(str)
    edges["to_activity"] = edges["to_activity"].astype(str)

    nodes = nodes.drop_duplicates(subset=["activity"])

    edges["count"] = pd.to_numeric(
        edges["count"],
        errors="coerce",
    )

    edges = edges.dropna(subset=["count"])
    edges = edges[edges["count"] > 0]

    activities = nodes["activity"].tolist()

    activity_index = {
        activity: index
        for index, activity in enumerate(activities)
    }

    edges = edges[
        edges["from_activity"].isin(activity_index)
        & edges["to_activity"].isin(activity_index)
    ]

    if edges.empty:
        return _empty_figure("No valid activity connections found.")

    sources = [
        activity_index[activity]
        for activity in edges["from_activity"]
    ]

    targets = [
        activity_index[activity]
        for activity in edges["to_activity"]
    ]

    values = edges["count"].astype(float).tolist()

    labels = []

    for _, node in nodes.iterrows():
        activity = node["activity"]
        event_count = int(node["event_count"])
        case_count = int(node["case_count"])

        label = (
            f"{activity}"
            f"<br>Events: {event_count}"
            f"<br>Cases: {case_count}"
        )

        labels.append(label)

    custom_data = [
        [
            row["from_activity"],
            row["to_activity"],
            int(row["count"]),
        ]
        for _, row in edges.iterrows()
    ]

    node_colors = []

    for _, node in nodes.iterrows():
        if node["is_start_activity"] and node["is_end_activity"]:
            node_colors.append("#64748B")
        elif node["is_start_activity"]:
            node_colors.append("#16A085")
        elif node["is_end_activity"]:
            node_colors.append("#D97706")
        else:
            node_colors.append("#315FA8")

    figure = go.Figure(
        data=[
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=22,
                    thickness=20,
                    line=dict(
                        color="#CBD5E1",
                        width=0.8,
                    ),
                    label=labels,
                    color=node_colors,
                    hovertemplate="%{label}<extra></extra>",
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    customdata=custom_data,
                    color="rgba(49, 95, 168, 0.25)",
                    hovertemplate=(
                        "%{customdata[0]} → %{customdata[1]}"
                        "<br>Transition count: %{value}"
                        "<extra></extra>"
                    ),
                ),
            )
        ]
    )

    figure.update_layout(
        title=dict(
            text=title,
            x=0.02,
            xanchor="left",
        ),
        font=dict(
            family="Arial, sans-serif",
            size=12,
            color="#17243A",
        ),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=520,
        margin=dict(
            l=20,
            r=20,
            t=65,
            b=20,
        ),
    )

    return figure


def _empty_figure(message):
    """Display a clean message when flow data is unavailable."""

    figure = go.Figure()

    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            size=14,
            color="#64748B",
        ),
    )

    figure.update_layout(
        height=350,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(
            l=20,
            r=20,
            t=30,
            b=20,
        ),
    )

    return figure
