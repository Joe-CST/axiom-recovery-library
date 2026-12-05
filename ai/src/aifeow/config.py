from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    api_host: str = "127.0.0.1"
    api_port: int = 8090
    index_path: Path = Path("/srv/aifeow/index/knowledge.sqlite3")
    content_root: Path = Path("/srv/aifeow/library")
    web_root: Path = Path("/usr/share/aifeow-web")
    llm_url: str = "http://127.0.0.1:8000"
    model: str = "qwen2:1.5b"
    kiwix_url: str = "http://127.0.0.1:8080"
    router_url: str = "http://127.0.0.1:8002"
    max_context_chars: int = 18_000
    landmark_path: Path = Path("/srv/aifeow/landmarks/landmarks.sqlite")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            api_host=os.getenv("AIFEOW_API_HOST", cls.api_host),
            api_port=int(os.getenv("AIFEOW_API_PORT", str(cls.api_port))),
            index_path=Path(os.getenv("AIFEOW_INDEX", str(cls.index_path))),
            content_root=Path(os.getenv("AIFEOW_CONTENT_ROOT", str(cls.content_root))),
            web_root=Path(os.getenv("AIFEOW_WEB_ROOT", str(cls.web_root))),
            llm_url=os.getenv("AIFEOW_LLM_URL", cls.llm_url).rstrip("/"),
            model=os.getenv("AIFEOW_MODEL", cls.model),
            kiwix_url=os.getenv("AIFEOW_KIWIX_URL", cls.kiwix_url).rstrip("/"),
            router_url=os.getenv("AIFEOW_ROUTER_URL", cls.router_url).rstrip("/"),
            max_context_chars=int(
                os.getenv("AIFEOW_MAX_CONTEXT_CHARS", str(cls.max_context_chars))
            ),
            landmark_path=Path(os.getenv("AIFEOW_LANDMARKS", str(cls.landmark_path))),
        )
