from src.process_mining import (
    build_case_metrics,
    build_activity_metrics,
    build_transition_metrics,
    build_process_summary,
    build_process_flow_metrics,
)

from src.process_visualization import create_process_flow_figure
import pandas as pd
import pytest
import requests

from types import SimpleNamespace

from src.data_loader import load_event_log, validate_event_log
from src.process_mining import (
    build_case_metrics,
    build_activity_metrics,
    build_transition_metrics,
    build_process_summary,
)
from src.anomaly_detection import detect_anomalies
from src.genai_helper import generate_insights
from src.reporting import build_report


# =========================================================
# SAMPLE DATA
# =========================================================

def sample_df():
    data = []

    for i in range(1, 9):
        base = (
            pd.Timestamp("2026-01-01", tz="UTC")
            + pd.Timedelta(days=i)
        )

        data.extend([
            [f"C{i}", "Submitted", base, "A"],
            [f"C{i}", "Reviewed", base + pd.Timedelta(hours=2), "B"],
            [f"C{i}", "Approved", base + pd.Timedelta(hours=4), "C"],
        ])

    return pd.DataFrame(
        data,
        columns=["case_id", "activity", "timestamp", "user"],
    )


def sample_summary():
    return {
        "total_cases": 8,
        "total_events": 24,
        "activity_count": 3,
        "average_duration_hours": 4.0,
        "median_duration_hours": 4.0,
        "flagged_cases": 1,
        "anomaly_percentage": 12.5,
        "top_activities": {
            "Submitted": 8,
            "Reviewed": 8,
            "Approved": 8,
        },
    }


# =========================================================
# DATA LOADER TESTS
# =========================================================

def test_event_log_validation():
    df = sample_df()

    assert validate_event_log(df) == []


def test_csv_loader(tmp_path):
    path = tmp_path / "events.csv"

    path.write_text(
        "case_id,activity,timestamp\n"
        "A,Start,2026-01-01 10:00:00\n"
        "B,Start,2026-01-02 10:00:00\n"
        "A,End,2026-01-01 11:00:00\n"
        "B,End,2026-01-02 11:00:00\n",
        encoding="utf-8",
    )

    loaded = load_event_log(path)

    assert loaded["case_id"].nunique() == 2
    assert "user" in loaded.columns
    assert validate_event_log(loaded) == []


def test_csv_loader_preserves_leading_zeros(tmp_path):
    path = tmp_path / "leading_zeros.csv"

    path.write_text(
        "case_id,activity,timestamp\n"
        "001,Start,2026-01-01 10:00:00\n"
        "002,Start,2026-01-02 10:00:00\n",
        encoding="utf-8",
    )

    loaded = load_event_log(path)

    assert "001" in loaded["case_id"].tolist()
    assert "002" in loaded["case_id"].tolist()


def test_csv_loader_missing_required_column(tmp_path):
    path = tmp_path / "invalid.csv"

    path.write_text(
        "case_id,timestamp\n"
        "A,2026-01-01 10:00:00\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_event_log(path)


def test_csv_loader_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError):
        load_event_log(path)


def test_validation_detects_invalid_timestamps():
    df = sample_df()

    df.loc[0, "timestamp"] = pd.NaT

    errors = validate_event_log(df)

    assert any("timestamp" in error.lower() for error in errors)


# =========================================================
# PROCESS MINING TESTS
# =========================================================

def test_process_metrics_and_transitions():
    df = sample_df()

    cases, features = build_case_metrics(df)

    assert len(cases) == 8
    assert len(features) == 8

    assert cases.iloc[0]["event_count"] == 3
    assert cases.iloc[0]["duration_hours"] == 4.0

    activities = build_activity_metrics(df)
    transitions = build_transition_metrics(df)

    assert not activities.empty
    assert not transitions.empty

    assert "event_count" in activities.columns
    assert "from_activity" in transitions.columns
    assert "to_activity" in transitions.columns


def test_process_summary():
    df = sample_df()

    cases, features = build_case_metrics(df)
    scored = detect_anomalies(features)

    summary = build_process_summary(
        df,
        cases,
        scored,
    )

    assert summary["total_cases"] == 8
    assert summary["total_events"] == 24
    assert summary["activity_count"] == 3
    assert "flagged_cases" in summary


def test_empty_transition_metrics():
    df = pd.DataFrame(
        columns=[
            "case_id",
            "activity",
            "timestamp",
            "user",
        ]
    )

    transitions = build_transition_metrics(df)

    assert transitions.empty
    assert list(transitions.columns) == [
        "from_activity",
        "to_activity",
        "count",
    ]


# =========================================================
# ANOMALY DETECTION TESTS
# =========================================================

def test_anomaly_detection_returns_expected_columns():
    df = sample_df()

    cases, features = build_case_metrics(df)

    scored = detect_anomalies(features)

    assert "anomaly_score" in scored.columns
    assert "is_anomaly" in scored.columns
    assert "detection_method" in scored.columns

    assert len(scored) == 8


def test_anomaly_detection_small_dataset():
    features = pd.DataFrame({
        "case_id": ["A", "B", "C"],
        "duration_hours": [2, 3, 100],
        "event_count": [3, 4, 15],
        "activity_count": [2, 3, 8],
        "user_count": [1, 1, 5],
    })

    scored = detect_anomalies(features)

    assert len(scored) == 3

    assert (
        scored["detection_method"]
        == "Small-data statistical fallback"
    ).all()


def test_anomaly_detection_empty_dataset():
    features = pd.DataFrame(columns=[
        "case_id",
        "duration_hours",
        "event_count",
        "activity_count",
        "user_count",
    ])

    scored = detect_anomalies(features)

    assert scored.empty
    assert "anomaly_score" in scored.columns
    assert "is_anomaly" in scored.columns


def test_anomaly_detection_invalid_contamination():
    features = pd.DataFrame({
        "case_id": ["A", "B"],
        "duration_hours": [2, 3],
        "event_count": [3, 4],
        "activity_count": [2, 3],
        "user_count": [1, 1],
    })

    with pytest.raises(ValueError):
        detect_anomalies(
            features,
            contamination=0,
        )


# =========================================================
# GENAI FALLBACK TESTS
# =========================================================

def test_genai_fallback_without_api_key():
    result, mode = generate_insights(
        sample_summary()
    )

    assert "Process snapshot" in result
    assert "Local fallback" in result
    assert "fallback" in mode.lower()


def test_gemini_api_success_is_parsed(monkeypatch):
    import src.genai_helper as helper

    captured = {}

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = json
        captured["timeout"] = timeout

        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": "Validated GenAI insight"
                                }
                            ]
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(
        helper.requests,
        "post",
        fake_post,
    )

    result, mode = generate_insights(
        sample_summary(),
        "test-api-key",
    )

    assert result == "Validated GenAI insight"
    assert mode.startswith("Gemini GenAI")

    assert (
        captured["headers"]["x-goog-api-key"]
        == "test-api-key"
    )

    assert captured["timeout"] == 30

    assert (
        "Do not invent business facts"
        in captured["payload"]["contents"][0]["parts"][0]["text"]
    )


def test_gemini_api_failure_uses_safe_fallback(monkeypatch):
    import src.genai_helper as helper

    def fake_post(*args, **kwargs):
        raise requests.Timeout("simulated timeout")

    monkeypatch.setattr(
        helper.requests,
        "post",
        fake_post,
    )

    result, mode = generate_insights(
        sample_summary(),
        "test-api-key",
    )

    assert "Process snapshot" in result
    assert "timed out" in mode.lower()


def test_gemini_empty_response_uses_fallback(monkeypatch):
    import src.genai_helper as helper

    def fake_post(*args, **kwargs):
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"candidates": []},
        )

    monkeypatch.setattr(
        helper.requests,
        "post",
        fake_post,
    )

    result, mode = generate_insights(
        sample_summary(),
        "test-api-key",
    )

    assert "Process snapshot" in result
    assert "fallback" in mode.lower()


# =========================================================
# REPORT GENERATION TESTS
# =========================================================

def test_report_generation():
    df = sample_df()

    cases, features = build_case_metrics(df)
    scored = detect_anomalies(features)

    summary = build_process_summary(
        df,
        cases,
        scored,
    )

    report = build_report(
        summary,
        scored,
        build_activity_metrics(df),
        build_transition_metrics(df),
    )

    assert "PROCESSPULSE" in report
    assert "EXECUTIVE SUMMARY" in report
    assert "ACTIVITY ANALYSIS" in report
    assert "ANOMALY REVIEW" in report
    assert "WORKFLOW TRANSITIONS" in report
    assert "ANALYTICAL LIMITATIONS" in report
    assert "END OF REPORT" in report


def test_report_handles_empty_data():
    summary = {
        "total_cases": 0,
        "total_events": 0,
        "activity_count": 0,
        "average_duration_hours": 0,
        "median_duration_hours": 0,
        "flagged_cases": 0,
        "top_activities": {},
    }

    empty_scored = pd.DataFrame(
        columns=[
            "case_id",
            "anomaly_score",
            "is_anomaly",
        ]
    )

    empty_activities = pd.DataFrame(
        columns=["activity", "event_count"]
    )

    empty_transitions = pd.DataFrame(
        columns=[
            "from_activity",
            "to_activity",
            "count",
        ]
    )

    report = build_report(
        summary,
        empty_scored,
        empty_activities,
        empty_transitions,
    )

    assert "PROCESSPULSE" in report
    assert "0" in report
    assert "END OF REPORT" in report
# =========================================================
# PROCESS FLOW VISUALIZATION TESTS
# =========================================================

def test_process_flow_metrics():

    df = sample_df()

    activity_nodes, transition_edges, process_paths = (
        build_process_flow_metrics(df)
    )

    # Activity nodes validation
    assert not activity_nodes.empty

    assert {
        "activity",
        "event_count",
        "case_count",
        "is_start_activity",
        "is_end_activity",
    }.issubset(activity_nodes.columns)

    # Transition edges validation
    assert not transition_edges.empty

    assert {
        "from_activity",
        "to_activity",
        "count",
    }.issubset(transition_edges.columns)

    # Process paths validation
    assert not process_paths.empty

    assert {
        "activity_path",
        "case_count",
    }.issubset(process_paths.columns)

    # Sample dataset has 8 cases and 3 activities
    assert len(activity_nodes) == 3

    assert activity_nodes["event_count"].sum() == 24

    assert transition_edges["count"].sum() == 16

    # Start and end activity validation
    start_nodes = activity_nodes[
        activity_nodes["is_start_activity"]
    ]

    end_nodes = activity_nodes[
        activity_nodes["is_end_activity"]
    ]

    assert "Submitted" in start_nodes["activity"].values
    assert "Approved" in end_nodes["activity"].values


def test_process_flow_visualization():

    df = sample_df()

    activity_nodes, transition_edges, _ = (
        build_process_flow_metrics(df)
    )

    figure = create_process_flow_figure(
        activity_nodes,
        transition_edges,
    )

    assert figure is not None

    assert len(figure.data) > 0

    assert figure.data[0].type == "sankey"
    # ============================================================
# PROCESSPULSE - ENHANCEMENT TESTS
# ============================================================

from unittest.mock import Mock, patch

import pandas as pd
import pytest

from src.api_integration import call_api
from src.bottleneck_detection import (
    detect_bottlenecks,
    build_bottleneck_summary,
)
from src.genai_helper import generate_advanced_report
from src.process_mining import build_process_flow_metrics
from src.reporting import build_advanced_report, build_pdf_report
from src.trend_analysis import (
    build_historical_trends,
    calculate_trend_summary,
)


@pytest.fixture
def enhancement_event_log():
    """Create a reusable event log for enhancement tests."""

    records = []

    workflows = {
        "CASE001": ["Submitted", "Reviewed", "Approved"],
        "CASE002": ["Submitted", "Reviewed", "Rejected"],
        "CASE003": ["Submitted", "Reviewed", "Approved"],
        "CASE004": ["Submitted", "Approved"],
        "CASE005": ["Submitted", "Reviewed", "Approved"],
        "CASE006": ["Submitted", "Reviewed", "Approved"],
    }

    base_time = pd.Timestamp("2026-01-01 09:00:00")

    for case_index, (case_id, activities) in enumerate(
        workflows.items()
    ):
        for activity_index, activity in enumerate(activities):
            records.append({
                "case_id": case_id,
                "activity": activity,
                "timestamp": (
                    base_time
                    + pd.Timedelta(days=case_index)
                    + pd.Timedelta(hours=activity_index * 3)
                ),
                "user": f"user_{case_index + 1}",
            })

    return pd.DataFrame(records)


# ============================================================
# API INTEGRATION TESTS
# ============================================================

@patch("src.api_integration.requests.request")
def test_api_get_success(mock_request):

    mock_response = Mock()
    mock_response.ok = True
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "success",
        "records": 5,
    }

    mock_request.return_value = mock_response

    result = call_api(
        url="https://example.com/api/data",
        method="GET",
    )

    assert result["success"] is True
    assert result["status_code"] == 200
    assert result["data"]["status"] == "success"

    mock_request.assert_called_once()


@patch("src.api_integration.requests.request")
def test_api_post_success(mock_request):

    mock_response = Mock()
    mock_response.ok = True
    mock_response.status_code = 201
    mock_response.json.return_value = {
        "created": True,
    }

    mock_request.return_value = mock_response

    result = call_api(
        url="https://example.com/api/data",
        method="POST",
        payload={"name": "ProcessPulse"},
    )

    assert result["success"] is True
    assert result["status_code"] == 201

    request_kwargs = mock_request.call_args.kwargs

    assert request_kwargs["method"] == "POST"
    assert request_kwargs["json"] == {
        "name": "ProcessPulse"
    }


def test_api_empty_url():

    result = call_api("")

    assert result["success"] is False
    assert result["error"] == "API endpoint URL is required."


def test_api_unsupported_method():

    result = call_api(
        url="https://example.com",
        method="OPTIONS",
    )

    assert result["success"] is False
    assert "Unsupported HTTP method" in result["error"]


@patch("src.api_integration.requests.request")
def test_api_http_error(mock_request):

    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 404
    mock_response.json.return_value = {
        "error": "Not found"
    }

    mock_request.return_value = mock_response

    result = call_api(
        url="https://example.com/missing",
    )

    assert result["success"] is False
    assert result["status_code"] == 404


# ============================================================
# BOTTLENECK DETECTION TESTS
# ============================================================

def test_bottleneck_detection_returns_dataframe(
    enhancement_event_log,
):

    result = detect_bottlenecks(
        enhancement_event_log
    )

    assert isinstance(result, pd.DataFrame)


def test_bottleneck_detection_has_expected_columns(
    enhancement_event_log,
):

    result = detect_bottlenecks(
        enhancement_event_log
    )

    expected_columns = {
        "activity",
        "next_activity",
        "transition_count",
        "average_wait_hours",
        "median_wait_hours",
        "max_wait_hours",
        "bottleneck_score",
        "risk_level",
    }

    assert expected_columns.issubset(
        set(result.columns)
    )


def test_bottleneck_waiting_time_is_non_negative(
    enhancement_event_log,
):

    result = detect_bottlenecks(
        enhancement_event_log
    )

    if not result.empty:
        assert (
            result["average_wait_hours"] >= 0
        ).all()


def test_bottleneck_summary_returns_result(
    enhancement_event_log,
):

    result = detect_bottlenecks(
        enhancement_event_log
    )

    summary = build_bottleneck_summary(result)

    assert summary is not None


# ============================================================
# PROCESS FLOW TESTS
# ============================================================

def test_process_flow_metrics_returns_three_dataframes(
    enhancement_event_log,
):

    nodes, edges, paths = build_process_flow_metrics(
        enhancement_event_log
    )

    assert isinstance(nodes, pd.DataFrame)
    assert isinstance(edges, pd.DataFrame)
    assert isinstance(paths, pd.DataFrame)


def test_process_flow_node_columns(
    enhancement_event_log,
):

    nodes, edges, paths = build_process_flow_metrics(
        enhancement_event_log
    )

    expected_columns = {
        "activity",
        "event_count",
        "case_count",
        "is_start_activity",
        "is_end_activity",
    }

    assert expected_columns.issubset(
        set(nodes.columns)
    )


def test_process_flow_edge_columns(
    enhancement_event_log,
):

    nodes, edges, paths = build_process_flow_metrics(
        enhancement_event_log
    )

    expected_columns = {
        "from_activity",
        "to_activity",
        "count",
    }

    assert expected_columns.issubset(
        set(edges.columns)
    )


# ============================================================
# HISTORICAL TREND TESTS
# ============================================================

def test_historical_trends_returns_dataframe(
    enhancement_event_log,
):

    result = build_historical_trends(
        enhancement_event_log,
        frequency="D",
    )

    assert isinstance(result, pd.DataFrame)


def test_historical_trends_contains_period(
    enhancement_event_log,
):

    result = build_historical_trends(
        enhancement_event_log,
        frequency="D",
    )

    assert "period" in result.columns


def test_historical_trend_summary_returns_result(
    enhancement_event_log,
):

    trends = build_historical_trends(
        enhancement_event_log,
        frequency="D",
    )

    summary = calculate_trend_summary(trends)

    assert summary is not None


# ============================================================
# ADVANCED REPORT TESTS
# ============================================================

def test_advanced_report_contains_sections(
    enhancement_event_log,
):

    summary = {
        "total_cases": 6,
        "total_events": len(enhancement_event_log),
        "average_duration_hours": 6.0,
    }

    report = build_advanced_report(
        summary=summary,
        bottlenecks=detect_bottlenecks(
            enhancement_event_log
        ),
        trends=build_historical_trends(
            enhancement_event_log
        ),
    )

    assert "PROCESSPULSE" in report
    assert "EXECUTIVE SUMMARY" in report
    assert "BOTTLENECK ANALYSIS" in report
    assert "HISTORICAL TREND ANALYSIS" in report
    assert "ANOMALY ANALYSIS" in report


def test_pdf_report_returns_valid_pdf_bytes(
    enhancement_event_log,
):

    summary = {
        "total_cases": 6,
        "total_events": len(enhancement_event_log),
        "average_duration_hours": 6.0,
    }

    pdf_data = build_pdf_report(
        summary=summary,
        bottlenecks=detect_bottlenecks(
            enhancement_event_log
        ),
        trends=build_historical_trends(
            enhancement_event_log
        ),
    )

    assert isinstance(pdf_data, bytes)
    assert pdf_data.startswith(b"%PDF")
    assert len(pdf_data) > 100


# ============================================================
# ADVANCED GENAI FALLBACK TEST
# ============================================================

def test_advanced_genai_uses_local_fallback_without_key():

    summary = {
        "total_cases": 10,
        "total_events": 30,
        "average_duration_hours": 4.5,
        "average_activities_per_case": 3.0,
    }

    report, mode = generate_advanced_report(
        summary=summary,
        bottlenecks=pd.DataFrame(),
        trends=pd.DataFrame(),
        anomalies=pd.DataFrame(),
        api_key="",
    )

    assert isinstance(report, str)
    assert len(report) > 0
    assert mode == "Local Fallback"