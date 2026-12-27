from __future__ import annotations

import httpx
import pytest

from eu_data_platform.http import HttpError, request

GATEWAY_TIMEOUT_BODY = (
    '{"uuAppErrorMap":{"uu-gateway-router/connectTimeout":'
    '{"message":"Unable to access service within time limit."}}}'
)


class _FakeResponse:
    def __init__(self, status_code: int, text: str) -> None:
        self.status_code = status_code
        self.text = text
        self.headers = {"content-type": "application/xml"}
        self.content = text.encode("utf-8")


class _FakeClient:
    def __init__(self, responses: list[_FakeResponse], calls: list[str]) -> None:
        self._responses = responses
        self._calls = calls

    def __enter__(self) -> _FakeClient:
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def request(self, method: str, url: str, json=None, headers=None) -> _FakeResponse:
        self._calls.append(f"{method} {url}")
        if not self._responses:
            raise AssertionError("HTTP client made more attempts than the test prepared")
        return self._responses.pop(0)


def test_http_599_retries_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    sleeps: list[int] = []
    responses = [
        _FakeResponse(599, GATEWAY_TIMEOUT_BODY),
        _FakeResponse(200, "<GL_MarketDocument />"),
    ]

    def fake_client(*args, **kwargs):
        return _FakeClient(responses, calls)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setattr(
        "eu_data_platform.http._sleep",
        lambda attempt, **kwargs: sleeps.append(attempt),
    )

    response, _, status = request(
        "GET",
        "https://web-api.tp.entsoe.eu/api?documentType=A85",
        retries=3,
        accept="application/xml",
    )
    assert status == 200
    assert response.text == "<GL_MarketDocument />"
    assert len(calls) == 2
    assert sleeps == [0]


def test_http_599_raises_after_retries_exhausted(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    responses = [
        _FakeResponse(599, GATEWAY_TIMEOUT_BODY),
        _FakeResponse(599, GATEWAY_TIMEOUT_BODY),
        _FakeResponse(599, GATEWAY_TIMEOUT_BODY),
    ]

    def fake_client(*args, **kwargs):
        return _FakeClient(responses, calls)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setattr("eu_data_platform.http._sleep", lambda attempt, **kwargs: None)

    with pytest.raises(HttpError, match="-> 599:"):
        request(
            "GET",
            "https://web-api.tp.entsoe.eu/api?documentType=A65",
            retries=3,
            accept="application/xml",
        )
    assert len(calls) == 3
