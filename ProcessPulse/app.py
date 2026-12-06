# ============================================================
# ProcessPulse - Workflow Intelligence Platform
# ============================================================

import json
import os
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from src.data_loader import load_event_log, validate_event_log
from src.process_mining import (
    build_process_summary,
    build_case_metrics,
    build_activity_metrics,
    build_transition_metrics,
    build_process_flow_metrics,
)
from src.process_visualization import create_process_flow_figure
from src.bottleneck_detection import (
    detect_bottlenecks,
    build_bottleneck_summary,
)
from src.anomaly_detection import detect_anomalies
from src.trend_analysis import (
    build_historical_trends,
    calculate_trend_summary,
)
from src.api_integration import call_api
from src.genai_helper import (
    generate_insights,
    generate_advanced_report,
)
from src.reporting import (
    build_report,
    build_advanced_report,
    build_pdf_report,
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="ProcessPulse | Workflow Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# PROFESSIONAL THEME
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background: #F4F7FB;
        color: #17243A;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #E5EAF1;
    }

    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E1E7EF;
        padding: 16px;
        border-radius: 10px;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid #E1E7EF;
        border-radius: 8px;
    }

    h1, h2, h3 {
        color: #17243A !important;
    }

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 7px;
        font-weight: 600;
    }

    footer {
        visibility: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# HEADER
# ============================================================

st.caption("PROCESSPULSE  /  WORKFLOW INTELLIGENCE")

st.title("ProcessPulse")

st.subheader(
    "Understand your workflows. Identify what slows them down."
)

st.write(
    "Analyze business process events, identify bottlenecks, "
    "detect unusual workflow patterns, explore historical trends, "
    "and generate actionable process intelligence."
)

st.divider()


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

PAGES = [
    "Executive Dashboard",
    "API Intelligence",
    "Machine Learning",
    "GenAI Insights",
    "Process Analytics",
    "Data & Reports",
]

with st.sidebar:
    st.title("ProcessPulse")
    st.caption("WORKFLOW INTELLIGENCE PLATFORM")
    st.divider()

    st.markdown("### Workspace")

    page = st.radio(
        "Navigation",
        PAGES,
        label_visibility="collapsed",
    )

    st.divider()

    st.markdown("### Data source")

    uploaded_file = st.file_uploader(
        "Upload process event log",
        type=["csv"],
        help="Required columns: case_id, activity, timestamp",
    )

    use_sample = st.toggle(
        "Use demonstration dataset",
        value=uploaded_file is None,
    )

    st.divider()

    st.caption("SUPPORTED DATA FORMAT")

    st.code(
        "case_id\nactivity\ntimestamp",
        language="text",
    )

    st.caption("Optional column: user")
    st.divider()

    st.caption("Process Analytics  |  ML  |  GenAI")


# ============================================================
# PAGE DESCRIPTIONS
# ============================================================

page_descriptions = {
    "Executive Dashboard":
        "A consolidated view of operational performance and workflow health.",

    "API Intelligence":
        "Connect to external REST APIs and inspect their responses.",

    "Machine Learning":
        "Detect unusual workflow behaviour using machine learning.",

    "GenAI Insights":
        "Generate business insights and advanced process reports.",

    "Process Analytics":
        "Explore process flows, bottlenecks, activities and historical trends.",

    "Data & Reports":
        "Inspect source records and export process intelligence reports.",
}

st.title(page)
st.write(page_descriptions[page])
st.divider()


# ============================================================
# LOAD AND VALIDATE DATA
# ============================================================

try:

    if uploaded_file is not None:
        df = load_event_log(uploaded_file)
        data_label = uploaded_file.name

    elif use_sample:
        df = load_event_log("ProcessPulse/data/sample_event_logs.csv")
        data_label = "Sample dataset"

    else:
        st.info(
            "Upload a CSV file or enable the demonstration dataset."
        )
        st.stop()

    errors = validate_event_log(df)

    if errors:
        st.error("Dataset validation failed.")

        for error in errors:
            st.write(f"- {error}")

        st.stop()

    if df.empty:
        st.warning("The selected dataset contains no event records.")
        st.stop()

    st.success(
        f"{data_label} loaded successfully | "
        f"{len(df):,} event records"
    )


    # ========================================================
    # DASHBOARD FILTERS
    # ========================================================

    st.subheader("Dashboard Filters")

    filter_col1, filter_col2, filter_col3 = st.columns(3)

    with filter_col1:
        activity_options = sorted(
            df["activity"].dropna().astype(str).unique().tolist()
        )

        selected_activities = st.multiselect(
            "Activities",
            options=activity_options,
            default=activity_options,
        )

    with filter_col2:
        if "user" in df.columns:
            user_options = sorted(
                df["user"].dropna().astype(str).unique().tolist()
            )
        else:
            user_options = []

        selected_users = st.multiselect(
            "Users",
            options=user_options,
            default=user_options,
        )

    with filter_col3:
        case_options = sorted(
            df["case_id"].dropna().astype(str).unique().tolist()
        )

        selected_cases = st.multiselect(
            "Cases",
            options=case_options,
            default=case_options,
        )

    date_col1, date_col2 = st.columns(2)

    min_date = pd.to_datetime(df["timestamp"]).min().date()
    max_date = pd.to_datetime(df["timestamp"]).max().date()

    with date_col1:
        start_date = st.date_input(
            "Start date",
            value=min_date,
            min_value=min_date,
            max_value=max_date,
        )

    with date_col2:
        end_date = st.date_input(
            "End date",
            value=max_date,
            min_value=min_date,
            max_value=max_date,
        )

    if start_date > end_date:
        st.error("Start date cannot be later than end date.")
        st.stop()

    filtered_df = df.copy()

    filtered_df["timestamp"] = pd.to_datetime(
        filtered_df["timestamp"],
        errors="coerce",
        utc=True,
    )

    filtered_df = filtered_df[
        filtered_df["timestamp"].dt.date.between(
            start_date,
            end_date,
        )
    ]

    filtered_df = filtered_df[
        filtered_df["activity"].astype(str).isin(
            selected_activities
        )
    ]

    filtered_df = filtered_df[
        filtered_df["case_id"].astype(str).isin(
            selected_cases
        )
    ]

    if "user" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["user"].astype(str).isin(
                selected_users
            )
        ]

    filtered_df = filtered_df.sort_values(
        ["case_id", "timestamp"]
    ).reset_index(drop=True)

    if filtered_df.empty:
        st.warning(
            "No records match the selected filters. "
            "Change the filters to continue."
        )
        st.stop()

    st.caption(
        f"Showing {len(filtered_df):,} of {len(df):,} event records"
    )

    st.divider()


    # ========================================================
    # ANALYTICS ENGINE
    # ========================================================

    cases, case_features = build_case_metrics(filtered_df)

    scored = detect_anomalies(case_features)

    activities = build_activity_metrics(filtered_df)

    transitions = build_transition_metrics(filtered_df)

    activity_nodes, transition_edges, process_paths = (
        build_process_flow_metrics(filtered_df)
    )

    bottlenecks = detect_bottlenecks(filtered_df)

    bottleneck_summary = build_bottleneck_summary(
        bottlenecks
    )

    trends = build_historical_trends(
        filtered_df,
        frequency="D",
    )

    trend_summary = calculate_trend_summary(trends)

    summary = build_process_summary(
        filtered_df,
        cases,
        scored,
    )

    total_cases = int(filtered_df["case_id"].nunique())
    total_events = len(filtered_df)
    total_activities = int(filtered_df["activity"].nunique())

    anomaly_count = (
        int(scored["is_anomaly"].sum())
        if not scored.empty and "is_anomaly" in scored.columns
        else 0
    )

    report = build_report(
        summary,
        scored,
        activities,
        transitions,
    )

    ai_report = ""


    # ========================================================
    # 1. EXECUTIVE DASHBOARD
    # ========================================================

    if page == "Executive Dashboard":

        st.subheader("Operational Overview")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total Cases",
            f"{total_cases:,}",
        )

        c2.metric(
            "Total Events",
            f"{total_events:,}",
        )

        c3.metric(
            "Unique Activities",
            f"{total_activities:,}",
        )

        c4.metric(
            "Anomalies Detected",
            f"{anomaly_count:,}",
        )

        st.divider()

        st.subheader("Workflow Activity")

        left, right = st.columns(2)

        with left:
            st.markdown("**Activity Frequency**")

            if not activities.empty:
                activity_chart = activities.set_index(
                    "activity"
                )[["event_count"]]

                st.bar_chart(
                    activity_chart,
                    use_container_width=True,
                )
            else:
                st.info("No activity data available.")

        with right:
            st.markdown("**Activity Transitions**")

            if not transitions.empty:
                st.dataframe(
                    transitions,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No transition data available.")

        st.divider()

        st.subheader("Case Performance")

        if not cases.empty:
            st.dataframe(
                cases.sort_values(
                    "duration_hours",
                    ascending=False,
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No case metrics available.")

        st.divider()

        st.subheader("Operational Bottlenecks")

        if not bottlenecks.empty:
            st.dataframe(
                bottlenecks.head(10),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(
                "No bottleneck transitions were identified "
                "for the selected data."
            )


    # ========================================================
    # 2. API INTELLIGENCE
    # ========================================================

    elif page == "API Intelligence":

        st.subheader("REST API Integration")

        st.write(
            "Connect ProcessPulse to an external REST API. "
            "Enter an endpoint and optional request headers or parameters."
        )

        with st.container(border=True):

            api_url = st.text_input(
                "API Endpoint URL",
                placeholder="https://api.example.com/data",
            )

            api_method = st.selectbox(
                "HTTP Method",
                ["GET", "POST", "PUT", "PATCH", "DELETE"],
            )

            api_timeout = st.slider(
                "Request Timeout (seconds)",
                min_value=5,
                max_value=120,
                value=20,
            )

            headers_text = st.text_area(
                "Request Headers (JSON)",
                value='{\n  "Accept": "application/json"\n}',
                height=100,
            )

            params_text = st.text_area(
                "Query Parameters (JSON)",
                value="{}",
                height=80,
            )

            payload_text = st.text_area(
                "Request Body (JSON)",
                value="{}",
                height=120,
                disabled=api_method == "GET" or api_method == "DELETE",
            )

            execute_api = st.button(
                "Execute API Request",
                type="primary",
            )

        if execute_api:

            try:
                headers = json.loads(headers_text or "{}")
                params = json.loads(params_text or "{}")
                payload = json.loads(payload_text or "{}")

                if not isinstance(headers, dict):
                    raise ValueError("Headers must be a JSON object.")

                if not isinstance(params, dict):
                    raise ValueError("Query parameters must be a JSON object.")

                if not isinstance(payload, dict):
                    raise ValueError("Request body must be a JSON object.")

                if not api_url.strip():
                    raise ValueError("Enter an API endpoint URL.")

                with st.spinner("Sending API request..."):

                    api_result = call_api(
                        url=api_url,
                        method=api_method,
                        headers=headers,
                        params=params,
                        payload=payload,
                        timeout=api_timeout,
                    )

                st.session_state["processpulse_api_result"] = api_result

            except json.JSONDecodeError:
                st.error("Invalid JSON. Check headers, parameters and body.")

            except ValueError as exc:
                st.error(str(exc))

        api_result = st.session_state.get(
            "processpulse_api_result"
        )

        if api_result:

            st.divider()
            st.subheader("API Response")

            if api_result["success"]:
                st.success(
                    f"Request successful | HTTP "
                    f"{api_result['status_code']}"
                )
            else:
                st.error(
                    api_result.get("error", "API request failed.")
                )

                if api_result.get("status_code"):
                    st.caption(
                        f"HTTP status: {api_result['status_code']}"
                    )

            st.json(api_result.get("data"))

        st.info(
            "This is a configurable REST API client. "
            "A valid external endpoint and any required credentials "
            "must be supplied by you."
        )


    # ========================================================
    # 3. MACHINE LEARNING
    # ========================================================

    elif page == "Machine Learning":

        st.subheader("Advanced Anomaly Detection")

        st.write(
            "ProcessPulse analyzes case-level workflow features "
            "to identify unusual execution patterns."
        )

        st.caption(
            "The detection module uses Isolation Forest when enough "
            "case records are available and a statistical fallback "
            "for smaller datasets."
        )

        if not scored.empty:

            anomaly_total = int(
                scored["is_anomaly"].sum()
            ) if "is_anomaly" in scored.columns else 0

            normal_total = len(scored) - anomaly_total

            c1, c2, c3 = st.columns(3)

            c1.metric("Cases Analyzed", f"{len(scored):,}")
            c2.metric("Anomalies", f"{anomaly_total:,}")
            c3.metric("Normal Cases", f"{normal_total:,}")

            if "is_anomaly" in scored.columns:
                anomaly_view = scored[
                    scored["is_anomaly"].astype(bool)
                ]

                st.subheader("Detected Anomalies")

                if not anomaly_view.empty:
                    st.dataframe(
                        anomaly_view,
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.success(
                        "No anomalous cases were detected "
                        "in the selected dataset."
                    )

            st.subheader("Complete Model Results")

            st.dataframe(
                scored,
                use_container_width=True,
                hide_index=True,
            )

            if "is_anomaly" in scored.columns:
                chart_data = pd.DataFrame({
                    "Category": ["Normal", "Anomaly"],
                    "Cases": [normal_total, anomaly_total],
                })

                fig = px.pie(
                    chart_data,
                    names="Category",
                    values="Cases",
                    title="Normal vs Anomalous Cases",
                    hole=0.45,
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                )

        else:
            st.info(
                "Not enough case-level data is available "
                "for anomaly detection."
            )


    # ========================================================
    # 4. GENAI INSIGHTS
    # ========================================================

    elif page == "GenAI Insights":

        st.subheader("AI-Powered Process Insights")

        st.write(
            "Generate a business-oriented interpretation of "
            "process performance, bottlenecks, trends and anomalies."
        )

        with st.container(border=True):

            api_key = st.text_input(
                "Gemini API Key (optional)",
                type="password",
                placeholder="Enter your Gemini API key",
                help=(
                    "Without an API key, ProcessPulse uses "
                    "local rule-based insights."
                ),
            )

            report_type = st.radio(
                "Report Type",
                [
                    "Quick Process Insights",
                    "Advanced Process Intelligence Report",
                ],
            )

            generate_button = st.button(
                "Generate Insights",
                type="primary",
            )

        if generate_button:

            with st.spinner("Analyzing process metrics..."):

                if report_type == "Quick Process Insights":

                    generated_text, generation_mode = (
                        generate_insights(
                            summary,
                            api_key.strip() or None,
                        )
                    )

                else:

                    generated_text, generation_mode = (
                        generate_advanced_report(
                            summary=summary,
                            bottlenecks=bottlenecks,
                            trends=trends,
                            anomalies=scored,
                            api_key=api_key.strip() or None,
                        )
                    )

                st.session_state["processpulse_ai_report"] = (
                    generated_text
                )

                st.session_state["processpulse_ai_mode"] = (
                    generation_mode
                )

        saved_report = st.session_state.get(
            "processpulse_ai_report"
        )

        if saved_report:

            st.divider()
            st.subheader("Generated Analysis")

            st.caption(
                "Generation mode: "
                + st.session_state.get(
                    "processpulse_ai_mode",
                    "Unknown",
                )
            )

            with st.container(border=True):
                st.markdown(saved_report)

            st.download_button(
                "Download AI Report",
                data=saved_report.encode("utf-8"),
                file_name="processpulse_ai_report.txt",
                mime="text/plain",
            )

        st.caption(
            "Avoid sending confidential or personally identifiable "
            "business information to external AI services."
        )


    # ========================================================
    # 5. PROCESS ANALYTICS
    # ========================================================

    elif page == "Process Analytics":

        st.subheader("Process Flow Visualization")

        st.write(
            "Explore how cases move between activities "
            "and identify frequently used process paths."
        )

        if not activity_nodes.empty and not transition_edges.empty:

            flow_figure = create_process_flow_figure(
                activity_nodes,
                transition_edges,
            )

            st.plotly_chart(
                flow_figure,
                use_container_width=True,
            )

        else:
            st.info(
                "Process flow visualization requires sequential "
                "activity transitions."
            )

        st.divider()

        st.subheader("Process Paths")

        if not process_paths.empty:
            st.dataframe(
                process_paths,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No process paths available.")

        st.divider()

        st.subheader("Bottleneck Detection")

        st.write(
            "Waiting times between consecutive activities are "
            "calculated to highlight transitions that may require review."
        )

        if not bottlenecks.empty:

            st.dataframe(
                bottlenecks,
                use_container_width=True,
                hide_index=True,
            )

            if (
                "activity" in bottlenecks.columns
                and "average_wait_hours" in bottlenecks.columns
            ):
                bottleneck_chart = px.bar(
                    bottlenecks.head(10),
                    x="activity",
                    y="average_wait_hours",
                    color="risk_level"
                    if "risk_level" in bottlenecks.columns
                    else None,
                    title="Average Waiting Time by Activity",
                    labels={
                        "activity": "Activity",
                        "average_wait_hours": "Average Wait (Hours)",
                    },
                )

                st.plotly_chart(
                    bottleneck_chart,
                    use_container_width=True,
                )

            st.markdown("**Bottleneck Summary**")
            st.write(bottleneck_summary)

        else:
            st.info(
                "No bottleneck transitions were found "
                "for the selected records."
            )

        st.divider()

        st.subheader("Historical Trend Analysis")

        trend_frequency = st.selectbox(
            "Trend Grouping",
            ["Daily", "Weekly", "Monthly"],
        )

        frequency_map = {
            "Daily": "D",
            "Weekly": "W",
            "Monthly": "ME",
        }

        selected_frequency = frequency_map[trend_frequency]

        selected_trends = build_historical_trends(
            filtered_df,
            frequency=selected_frequency,
        )

        selected_trend_summary = calculate_trend_summary(
            selected_trends
        )

        if not selected_trends.empty:

            st.dataframe(
                selected_trends,
                use_container_width=True,
                hide_index=True,
            )

            numeric_columns = selected_trends.select_dtypes(
                include="number"
            ).columns.tolist()

            if numeric_columns:
                trend_chart = px.line(
                    selected_trends,
                    x="period",
                    y=numeric_columns,
                    markers=True,
                    title=f"{trend_frequency} Process Trends",
                )

                st.plotly_chart(
                    trend_chart,
                    use_container_width=True,
                )

            st.markdown("**Trend Summary**")
            st.write(selected_trend_summary)

        else:
            st.info(
                "Historical trend data is not available "
                "for the selected date range."
            )


    # ========================================================
    # 6. DATA & REPORTS
    # ========================================================

    elif page == "Data & Reports":

        st.subheader("Event Log Explorer")

        st.write(
            "Inspect the filtered event records used by "
            "the analytics and machine learning modules."
        )

        with st.container(border=True):
            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True,
            )

        st.download_button(
            "Download Filtered Event Data",
            data=filtered_df.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="processpulse_event_data.csv",
            mime="text/csv",
        )

        st.divider()

        st.subheader("Process Intelligence Report")

        advanced_text_report = build_advanced_report(
            summary=summary,
            scored=scored,
            activities=activities,
            transitions=transitions,
            bottlenecks=bottlenecks,
            trends=trends,
            ai_report=st.session_state.get(
                "processpulse_ai_report",
                "",
            ),
        )

        st.download_button(
            "Download Advanced Text Report",
            data=advanced_text_report.encode("utf-8"),
            file_name="processpulse_advanced_report.txt",
            mime="text/plain",
            type="primary",
        )

        st.divider()

        st.subheader("PDF Report Export")

        st.write(
            "Export the selected process analysis as a formatted PDF report."
        )

        if st.button("Generate PDF Report", type="primary"):

            with st.spinner("Generating PDF report..."):

                pdf_bytes = build_pdf_report(
                    summary=summary,
                    scored=scored,
                    activities=activities,
                    transitions=transitions,
                    bottlenecks=bottlenecks,
                    trends=trends,
                    ai_report=st.session_state.get(
                        "processpulse_ai_report",
                        "",
                    ),
                )

                st.session_state["processpulse_pdf"] = pdf_bytes

        saved_pdf = st.session_state.get("processpulse_pdf")

        if saved_pdf:
            st.download_button(
                "Download ProcessPulse PDF",
                data=saved_pdf,
                file_name="processpulse_process_intelligence_report.pdf",
                mime="application/pdf",
            )

        st.divider()

        st.subheader("Dataset Summary")

        summary_col1, summary_col2, summary_col3 = st.columns(3)

        summary_col1.metric(
            "Source Records",
            f"{len(df):,}",
        )

        summary_col2.metric(
            "Filtered Records",
            f"{len(filtered_df):,}",
        )

        summary_col3.metric(
            "Filtered Cases",
            f"{total_cases:,}",
        )


    # ========================================================
    # FOOTER
    # ========================================================

    st.divider()

    st.caption(
        "ProcessPulse  |  Workflow Intelligence Platform"
    )


except Exception as exc:

    st.error(
        f"Unable to process the selected dataset: {exc}"
    )

    with st.expander("Technical Details"):
        st.exception(exc)