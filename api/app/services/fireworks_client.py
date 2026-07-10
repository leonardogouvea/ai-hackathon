import os
from dataclasses import dataclass

import httpx

FIREWORKS_API_URL = "https://api.fireworks.ai/inference/v1/chat/completions"
DEFAULT_MODEL = "accounts/fireworks/models/gemma-3-27b-it"  # verified against fireworks.ai/models
DEFAULT_TIMEOUT = 10.0


@dataclass
class FireworksResponse:
    content: str
    model: str
    success: bool
    error: str | None = None


class FireworksClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
    ):
        self.api_key = api_key or os.getenv("FIREWORKS_API_KEY", "")
        self.model = model or os.getenv("FIREWORKS_MODEL", DEFAULT_MODEL)
        self.timeout = timeout

    async def chat(
        self,
        messages: list[dict],
        response_format: dict | None = None,
    ) -> FireworksResponse:
        payload: dict = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.2,
        }
        if response_format:
            payload["response_format"] = response_format

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    FIREWORKS_API_URL,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return FireworksResponse(content=content, model=self.model, success=True)

        except httpx.TimeoutException:
            return FireworksResponse(
                content="", model=self.model, success=False, error="timeout"
            )
        except httpx.HTTPStatusError as exc:
            return FireworksResponse(
                content="",
                model=self.model,
                success=False,
                error=f"http_error:{exc.response.status_code}",
            )
        except Exception as exc:
            return FireworksResponse(
                content="", model=self.model, success=False, error=str(exc)
            )
