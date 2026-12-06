"""Generic REST API integration for ProcessPulse."""

import requests
from typing import Any, Optional


def call_api(
    url: str,
    method: str = "GET",
    headers: Optional[dict] = None,
    params: Optional[dict] = None,
    payload: Optional[dict] = None,
    timeout: int = 20,
) -> dict[str, Any]:
    """
    Send a configurable REST API request.

    Returns a dictionary containing status, response data and metadata.
    """

    if not url or not url.strip():
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": "API endpoint URL is required.",
        }

    method = method.upper().strip()

    if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": f"Unsupported HTTP method: {method}",
        }

    if not isinstance(timeout, int) or timeout < 1 or timeout > 120:
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": "Timeout must be between 1 and 120 seconds.",
        }

    try:
        response = requests.request(
            method=method,
            url=url.strip(),
            headers=headers or {},
            params=params or {},
            json=payload if method in {"POST", "PUT", "PATCH"} else None,
            timeout=timeout,
        )

        try:
            response_data = response.json()
        except ValueError:
            response_data = response.text

        return {
            "success": response.ok,
            "status_code": response.status_code,
            "data": response_data,
            "error": None if response.ok else (
                f"API returned HTTP {response.status_code}."
            ),
        }

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": "API request timed out.",
        }

    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": "Could not connect to the API endpoint.",
        }

    except requests.exceptions.RequestException as exc:
        return {
            "success": False,
            "status_code": None,
            "data": None,
            "error": f"API request failed: {type(exc).__name__}.",
        }