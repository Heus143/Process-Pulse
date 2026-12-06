
"""Gemini-powered insights and advanced reports for ProcessPulse."""

import os
import time
from typing import Optional

import requests


GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent"
)

DEFAULT_MODEL = os.getenv(
    "PROCESSPULSE_GEMINI_MODEL",
    "gemini-3.8-flash",
)

REQUEST_TIMEOUT = 90
MAX_RETRIES = 2

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def _local_insights(summary: dict) -> str:
    """Generate rule-based insights without an external AI service."""

    summary = summary or {}

    total_cases = summary.get("total_cases", 0)
    total_events = summary.get("total_events", 0)
    avg_duration = summary.get("average_duration_hours", 0)

    avg_activities = summary.get("average_activities_per_case")

    if avg_activities is None:
        try:
            avg_activities = (
                float(total_events) / float(total_cases)
                if float(total_cases) > 0
                else 0.0
            )
        except (TypeError, ValueError, ZeroDivisionError):
            avg_activities = 0.0

    try:
        avg_duration = float(avg_duration or 0)
    except (TypeError, ValueError):
        avg_duration = 0.0

    try:
        avg_activities = float(avg_activities or 0)
    except (TypeError, ValueError):
        avg_activities = 0.0

    return (
        "PROCESSPULSE - LOCAL PROCESS INSIGHTS\n\n"
        "Local fallback\n\n"
        "Process snapshot\n"
        "----------------\n"
        f"- Total cases analyzed: {total_cases}\n"
        f"- Total events analyzed: {total_events}\n"
        f"- Average case duration: {avg_duration:.2f} hours\n"
        f"- Average activities per case: {avg_activities:.2f}\n\n"
        "Recommendations\n"
        "----------------\n"
        "- Review cases with unusually long completion times.\n"
        "- Monitor frequently repeated activities.\n"
        "- Investigate transitions with high waiting times.\n"
        "- Compare historical trends to identify process changes.\n\n"
        "These are rule-based observations, not AI-generated conclusions."
    )



def _call_gemini(
    prompt: str,
    api_key: str,
    model: Optional[str] = None,
    timeout: int = 120,
) -> str:
    """Send a prompt to Gemini with timeout and retry handling."""

    selected_model = model or DEFAULT_MODEL
    url = GEMINI_API_URL.format(model=selected_model)

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}],
            }
        ],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 4096,
        },
    }

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=(10, timeout),
            )

            if (
                response.status_code in RETRYABLE_STATUS_CODES
                and attempt < MAX_RETRIES
            ):
                time.sleep(2 ** attempt)
                continue

            response.raise_for_status()

            result = response.json()
            candidates = result.get("candidates", [])

            if not candidates:
                raise ValueError(
                    "Gemini returned no response candidates."
                )

            parts = (
                candidates[0]
                .get("content", {})
                .get("parts", [])
            )

            generated_text = "\n".join(
                part.get("text", "")
                for part in parts
                if part.get("text")
            ).strip()

            if not generated_text:
                raise ValueError(
                    "Gemini returned an empty response."
                )

            return generated_text

        except requests.exceptions.Timeout:
            if attempt >= MAX_RETRIES:
                raise
            time.sleep(2 ** attempt)

        except requests.exceptions.RequestException:
            if attempt >= MAX_RETRIES:
                raise
            time.sleep(2 ** attempt)

    raise requests.exceptions.RequestException(
        "Gemini request failed after retries."
    )


def _generate_with_fallback(
    prompt: str,
    summary: dict,
    api_key: str,
) -> tuple[str, str]:
    """Generate Gemini content or safely return local insights."""

    try:
        result = _call_gemini(prompt, api_key)
        return result, "Gemini GenAI"

    except requests.exceptions.Timeout:
        return (
            _local_insights(summary),
            "Gemini request timed out - Local Fallback",
        )

    except requests.exceptions.HTTPError as exc:
        status = (
            exc.response.status_code
            if exc.response is not None
            else "Unknown"
        )
        return (
            _local_insights(summary),
            f"Gemini API HTTP {status} - Local Fallback",
        )

    except requests.exceptions.RequestException:
        return (
            _local_insights(summary),
            "Gemini API request failed - Local Fallback",
        )

    except (ValueError, KeyError, TypeError):
        return (
            _local_insights(summary),
            "Gemini response parsing failed - Local Fallback",
        )


def generate_insights(
    summary: dict,
    api_key: Optional[str] = None,
) -> tuple[str, str]:
    """Generate quick process insights using Gemini or local fallback."""

    key = api_key or os.getenv("GEMINI_API_KEY", "")

    if not key:
        return _local_insights(summary), "Local Fallback"

    prompt = f"""
You are a business process analytics assistant.

Analyze the following aggregated process metrics.

METRICS:
{summary}

Provide:
1. Executive Overview
2. Important Observations
3. Potential Process Risks
4. Actionable Recommendations

Requirements:
- Use only the supplied metrics.
- Do not invent business facts.
- Explain important performance patterns.
- Distinguish observations from possible explanations.
- Keep recommendations practical and business-oriented.
"""

    return _generate_with_fallback(prompt, summary, key)


def generate_advanced_report(
    summary: dict,
    bottlenecks=None,
    trends=None,
    anomalies=None,
    api_key: Optional[str] = None,
) -> tuple[str, str]:
    """Generate an advanced process intelligence report."""

    key = api_key or os.getenv("GEMINI_API_KEY", "")
    summary = summary or {}

    bottleneck_data = (
        bottlenecks.to_dict(orient="records")
        if hasattr(bottlenecks, "to_dict")
        else bottlenecks or []
    )

    trend_data = (
        trends.to_dict(orient="records")
        if hasattr(trends, "to_dict")
        else trends or []
    )

    anomaly_data = (
        anomalies.to_dict(orient="records")
        if hasattr(anomalies, "to_dict")
        else anomalies or []
    )

    if not key:
        return (
            _local_insights(summary)
            + "\n\nAdvanced report sections:\n"
            + f"- Bottleneck records analyzed: {len(bottleneck_data)}\n"
            + f"- Historical trend records: {len(trend_data)}\n"
            + f"- Anomaly records: {len(anomaly_data)}\n"
            + "- Configure a Gemini API key for detailed AI analysis.",
            "Local Fallback",
        )

    prompt = f"""
You are an enterprise process intelligence analyst.

Prepare a structured business-oriented process intelligence report.

EXECUTIVE METRICS:
{summary}

BOTTLENECK ANALYSIS:
{bottleneck_data}

HISTORICAL TRENDS:
{trend_data}

ANOMALY RESULTS:
{anomaly_data}

Include these sections:

1. Executive Summary
2. Process Performance
3. Bottleneck Analysis
4. Historical Trend Observations
5. Anomaly Findings
6. Operational Risks
7. Prioritized Recommendations
8. Limitations and Assumptions

Requirements:
- Use only the supplied information.
- Do not invent business facts, causes, values or trends.
- Distinguish observed results from possible explanations.
- Prioritize recommendations by operational impact.
- Use clear professional business language.
- Keep each section concise and prioritize the most important findings.
- Limit the report to approximately 1200 words.
- Complete all 8 sections.
- Never stop a section midway through a sentence.
"""

    return _generate_with_fallback(prompt, summary, key)
