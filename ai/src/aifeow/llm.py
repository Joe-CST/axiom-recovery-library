from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ModelUnavailable(RuntimeError):
    pass


class HailoOllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float = 180.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def models(self) -> list[str]:
        try:
            with urlopen(f"{self.base_url}/api/tags", timeout=3) as response:
                payload = json.load(response)
        except (OSError, URLError, ValueError):
            return []
        if isinstance(payload, list):
            return [str(item.get("name", item)) if isinstance(item, dict) else str(item) for item in payload]
        values = payload.get("models", []) if isinstance(payload, dict) else []
        return [str(item.get("name") or item.get("model", "")) if isinstance(item, dict) else str(item) for item in values]

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {"model": self.model, "messages": messages, "stream": False}
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "AIFEOW/0.1"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
        except HTTPError as error:
            detail = error.read(4096).decode("utf-8", errors="replace")
            raise ModelUnavailable(f"The local AI service rejected the request: {detail}") from error
        except (OSError, URLError, TimeoutError, ValueError) as error:
            raise ModelUnavailable("The Hailo local AI service is not available") from error
        content = result.get("message", {}).get("content")
        if not content:
            content = result.get("response")
        if not isinstance(content, str) or not content.strip():
            raise ModelUnavailable("The local AI returned an empty answer")
        return content.strip()
