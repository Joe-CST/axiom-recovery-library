from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import quote, unquote, urlparse

from . import __version__
from .config import Settings
from .incidents import Incident, IncidentStore
from .llm import HailoOllamaClient, ModelUnavailable
from .prompts import build_messages
from .retrieval import KiwixClient, KnowledgeIndex, SearchHit
from .routing import RoutingUnavailable, ValhallaClient


COORDINATE_PAIR = re.compile(
    r"(?P<lat>-?\d{1,2}(?:\.\d+)?)\s*,\s*(?P<lon>-?\d{1,3}(?:\.\d+)?)"
)


def parse_route_request(message: str) -> dict[str, Any] | None:
    lower = message.lower()
    if not any(word in lower for word in ("route", "directions", "drive", "walk", "bicycle", "bike")):
        return None
    matches = list(COORDINATE_PAIR.finditer(message))
    if len(matches) < 2:
        return None
    points = [
        {"latitude": float(match.group("lat")), "longitude": float(match.group("lon"))}
        for match in matches[:2]
    ]
    mode = "pedestrian" if "walk" in lower else "bicycle" if any(word in lower for word in ("bike", "bicycle")) else "auto"
    avoid_clause = lower[lower.find("avoid") :] if "avoid" in lower else ""
    return {
        "origin": points[0],
        "destination": points[1],
        "mode": mode,
        "avoid_highways": "highway" in avoid_clause or any(phrase in lower for phrase in ("no highway", "no highways")),
        "avoid_tolls": "toll" in avoid_clause or any(phrase in lower for phrase in ("no toll", "no tolls")),
        "avoid_ferries": any(word in avoid_clause for word in ("ferry", "ferries")) or any(phrase in lower for phrase in ("no ferry", "no ferries")),
    }


class Application:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.index = KnowledgeIndex(settings.index_path)
        self.incidents = IncidentStore(settings.index_path.with_name("incidents.sqlite3"))
        self.llm = HailoOllamaClient(settings.llm_url, settings.model)
        self.kiwix = KiwixClient(settings.kiwix_url)
        self.router = ValhallaClient(settings.router_url)

    def close(self) -> None:
        self.index.close()
        self.incidents.close()

    def status(self) -> dict[str, Any]:
        models = self.llm.models()
        return {
            "version": __version__,
            "model": self.settings.model,
            "model_ready": self.settings.model in models,
            "available_models": models,
            "router_ready": self.router.health(),
            "knowledge_chunks": self.index.count(),
            "incidents": len(self.incidents.list()),
            "offline": True,
        }

    def route(self, payload: dict[str, Any]) -> dict[str, Any]:
        active_incidents = self.incidents.list()
        return self.router.route(
            payload.get("origin", {}),
            payload.get("destination", {}),
            active_incidents,
            mode=str(payload.get("mode", "auto")),
            avoid_highways=bool(payload.get("avoid_highways", False)),
            avoid_tolls=bool(payload.get("avoid_tolls", False)),
            avoid_ferries=bool(payload.get("avoid_ferries", False)),
        )

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        question = str(payload.get("message", "")).strip()
        if not question:
            raise ValueError("message is required")
        route_request = payload.get("route_request")
        if route_request is None:
            route_request = parse_route_request(question)
        route: dict[str, Any] | None = None
        route_warnings: list[str] = []
        if isinstance(route_request, dict):
            try:
                route = self.route(route_request)
            except RoutingUnavailable as error:
                return {"answer": str(error), "sources": [], "route": None, "warnings": []}

        hits = self.index.search(question, limit=8)
        try:
            kiwix_hits = self.kiwix.search(question, limit=2)
        except (OSError, URLError, ValueError):
            kiwix_hits = []
        all_hits: list[SearchHit] = hits + kiwix_hits
        if route is None and not all_hits:
            return {
                "answer": "I couldn't find enough evidence in the installed library. Try a more specific question or open the library directly.",
                "sources": [], "route": None, "warnings": [],
            }
        route_context = None
        if route:
            route_context = {key: route[key] for key in ("summary", "warnings", "request")}
            route_context["maneuvers"] = route["maneuvers"][:12]
        messages, used_hits = build_messages(
            question=question,
            hits=all_hits,
            incidents=self.incidents.list(),
            route=route_context,
            history=payload.get("history") if isinstance(payload.get("history"), list) else None,
            max_context_chars=self.settings.max_context_chars,
        )
        answer = self.llm.chat(messages)
        return {
            "answer": answer,
            "sources": [
                {"id": f"S{index}", "title": hit.title, "source": hit.source,
                 "url": self.source_link(hit)}
                for index, hit in enumerate(used_hits, start=1)
            ],
            "route": route,
            "warnings": route["warnings"] if route else route_warnings,
        }

    @staticmethod
    def source_link(hit: SearchHit) -> str:
        parsed = urlparse(hit.source)
        if parsed.hostname in {"127.0.0.1", "localhost", "::1"} and parsed.path.startswith("/content/"):
            # Axiom exposes its original Kiwix viewer on port 8080.
            return parsed.path
        return "/manuals/" + quote(hit.source.replace("\\", "/"), safe="/")


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "AIFEOW/0.1"

    @property
    def app(self) -> Application:
        return self.server.app  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 1_000_000:
            raise ValueError("Request body must be between 1 byte and 1 MB")
        payload = json.loads(self.rfile.read(length))
        if not isinstance(payload, dict):
            raise ValueError("JSON body must be an object")
        return payload

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in {"/api/health", "/api/status"}:
            self._json(200, self.app.status())
            return
        if path == "/api/incidents":
            self._json(200, self.app.incidents.feature_collection())
            return
        self._json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            payload = self._read_json()
            if path == "/api/chat":
                self._json(200, self.app.chat(payload))
                return
            if path == "/api/route":
                self._json(200, self.app.route(payload))
                return
            if path == "/api/incidents":
                incident = self.app.incidents.save(Incident.from_payload(payload))
                self._json(201, incident.feature())
                return
            self._json(404, {"error": "Not found"})
        except (ValueError, KeyError, json.JSONDecodeError) as error:
            self._json(400, {"error": str(error)})
        except ModelUnavailable as error:
            self._json(503, {"error": str(error)})
        except RoutingUnavailable as error:
            self._json(503, {"error": str(error)})
        except Exception as error:  # keep malformed local data from killing the service
            self._json(500, {"error": f"Local service error: {error}"})

    def do_DELETE(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        prefix = "/api/incidents/"
        if not path.startswith(prefix):
            self._json(404, {"error": "Not found"})
            return
        incident_id = path[len(prefix) :]
        if not incident_id or "/" in incident_id:
            self._json(400, {"error": "Invalid incident id"})
            return
        deleted = self.app.incidents.delete(incident_id)
        self._json(200 if deleted else 404, {"deleted": deleted})


class ApiServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], app: Application) -> None:
        super().__init__(address, ApiHandler)
        self.app = app


def main() -> None:
    settings = Settings.from_env()
    app = Application(settings)
    server = ApiServer((settings.api_host, settings.api_port), app)
    print(f"AIFEOW API listening on http://{settings.api_host}:{settings.api_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        app.close()


if __name__ == "__main__":
    main()
