"""HTTP client with retries and exponential backoff for public statistical APIs."""

from __future__ import annotations

import json
import random
import time
from typing import Any

import httpx

USER_AGENT = "eu-data-platform/0.2 (+https://europaposten.dk; research reuse)"
# 599 is ENTSO-E's uu-gateway-router connectTimeout ("Unable to access service
# within time limit.") and is treated as a transient gateway failure.
RETRY_STATUSES = {429, 500, 502, 503, 504, 599}


class HttpError(RuntimeError):
    pass


def _sleep(attempt: int, base: float = 0.8, cap: float = 16.0) -> None:
    delay = min(cap, base * (2**attempt))
    time.sleep(delay + random.uniform(0, 0.25))


def _status_from_error(exc: HttpError) -> int | None:
    text = str(exc)
    marker = " -> "
    if marker not in text:
        return None
    tail = text.split(marker, 1)[1]
    code = tail.split(":", 1)[0].strip()
    return int(code) if code.isdigit() else None


def request(
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 45.0,
    retries: int = 5,
    accept: str = "application/json",
) -> tuple[httpx.Response, dict[str, str], int]:
    merged = {"User-Agent": USER_AGENT, "Accept": accept}
    if headers:
        merged.update(headers)
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.request(method, url, json=json_body, headers=merged)
            if response.status_code in RETRY_STATUSES and attempt < retries - 1:
                _sleep(attempt)
                continue
            if response.status_code >= 400:
                raise HttpError(f"{method} {url} -> {response.status_code}: {response.text[:300]}")
            return response, dict(response.headers), response.status_code
        except (httpx.HTTPError, HttpError) as exc:
            last_error = exc
            status = _status_from_error(exc) if isinstance(exc, HttpError) else None
            retryable = isinstance(exc, httpx.HTTPError) or status in RETRY_STATUSES
            if retryable and attempt < retries - 1:
                _sleep(attempt)
                continue
            raise
    raise HttpError(str(last_error))


def request_json(
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 45.0,
    retries: int = 5,
    accept: str = "application/json",
) -> tuple[Any, dict[str, str], int]:
    response, headers_out, status = request(
        method,
        url,
        json_body=json_body,
        headers=headers,
        timeout=timeout,
        retries=retries,
        accept=accept,
    )
    if status == 204 or not response.content:
        return None, headers_out, status
    try:
        return response.json(), headers_out, status
    except json.JSONDecodeError as exc:
        content_type = response.headers.get("content-type", "")
        snippet = response.text[:180].replace("\n", " ")
        raise HttpError(
            f"{method} {url} returned non-JSON ({content_type}): {snippet}"
        ) from exc


def request_text(
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 45.0,
    retries: int = 5,
    accept: str = "text/plain, text/csv, application/xml, text/xml, */*",
) -> tuple[str, dict[str, str], int]:
    response, headers_out, status = request(
        method,
        url,
        json_body=json_body,
        headers=headers,
        timeout=timeout,
        retries=retries,
        accept=accept,
    )
    return response.text.lstrip("\ufeff"), headers_out, status


def request_bytes(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 60.0,
    retries: int = 5,
) -> tuple[bytes, dict[str, str], int]:
    response, headers_out, status = request(
        method,
        url,
        headers=headers,
        timeout=timeout,
        retries=retries,
        accept="*/*",
    )
    return response.content, headers_out, status
