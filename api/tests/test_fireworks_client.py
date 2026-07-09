import json
import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.fireworks_client import FireworksClient, FireworksResponse


def _mock_response(status_code: int, body: dict) -> MagicMock:
    mock = MagicMock(spec=httpx.Response)
    mock.status_code = status_code
    mock.json.return_value = body
    if status_code >= 400:
        mock.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=mock
        )
    else:
        mock.raise_for_status.return_value = None
    return mock


VALID_BODY = {
    "choices": [{"message": {"content": '{"decision":"ALERT","confidence":0.95,"justification":"fall detected","summary":"Emergency"}'}}]
}


@pytest.mark.asyncio
async def test_chat_success():
    client = FireworksClient(api_key="test-key", model="test-model")
    mock_resp = _mock_response(200, VALID_BODY)

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp):
        result = await client.chat([{"role": "user", "content": "test"}])

    assert result.success is True
    assert "ALERT" in result.content
    assert result.error is None


@pytest.mark.asyncio
async def test_chat_timeout():
    client = FireworksClient(api_key="test-key", model="test-model", timeout=1.0)

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, side_effect=httpx.TimeoutException("timeout")):
        result = await client.chat([{"role": "user", "content": "test"}])

    assert result.success is False
    assert result.error == "timeout"
    assert result.content == ""


@pytest.mark.asyncio
async def test_chat_http_error():
    client = FireworksClient(api_key="bad-key", model="test-model")
    mock_resp = _mock_response(401, {"error": "unauthorized"})

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp):
        result = await client.chat([{"role": "user", "content": "test"}])

    assert result.success is False
    assert "http_error:401" in result.error


@pytest.mark.asyncio
async def test_chat_uses_model_from_env(monkeypatch):
    monkeypatch.setenv("FIREWORKS_MODEL", "accounts/fireworks/models/custom-model")
    client = FireworksClient(api_key="test-key")
    assert client.model == "accounts/fireworks/models/custom-model"


@pytest.mark.asyncio
async def test_chat_response_format_passed():
    client = FireworksClient(api_key="test-key", model="test-model")
    mock_resp = _mock_response(200, VALID_BODY)
    captured = {}

    async def capture_post(url, **kwargs):
        captured["json"] = kwargs.get("json", {})
        return mock_resp

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, side_effect=capture_post):
        await client.chat(
            [{"role": "user", "content": "test"}],
            response_format={"type": "json_object"},
        )

    assert captured["json"].get("response_format") == {"type": "json_object"}
