from __future__ import annotations

import json
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.error import URLError
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

from . import __version__
from .config import Settings
from .incidents import Incident, IncidentStore
from .landmarks import Landmark, LandmarkCatalog
from .llm import HailoOllamaClient, ModelUnavailable
from .navigation import PLACE_DETAIL, ROUTE_INTENT, parse_route_request, place_request, route_preferences
from .prompts import build_messages
from .retrieval import KiwixClient, KnowledgeIndex, SearchHit, retrieval_queries
from .routing import RoutingUnavailable, ValhallaClient


ROUTE_FOLLOWUP = re.compile(
    r"^\s*(?:(?:can (?:you|we)|please|try)\s+)?(?:avoid|no highways|without|"
    r"what about walking|what about cycling|instead drive|instead walk)\b", re.I
)
ROUTE_EXPLANATION = re.compile(r"\bexplain\s+(?:this|that|the|my)\s+route\b", re.I)


def reply(answer: str, **fields) -> dict:
    return {"answer": answer, "sources": [], "warnings": [], "route": None, **fields}


class Application:
    landmarks = LandmarkCatalog()

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.index = KnowledgeIndex(settings.index_path)
        self.incidents = IncidentStore(settings.index_path.with_name("incidents.sqlite3"))
        self.llm = HailoOllamaClient(settings.llm_url, settings.model)
        self.kiwix = KiwixClient(settings.kiwix_url)
        self.router = ValhallaClient(settings.router_url)
        self.landmarks = LandmarkCatalog(settings.landmark_path)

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
            "landmarks": self.landmarks.summary(),
            "incidents": len(self.incidents.list()),
            "offline": True,
        }

    def route(self, payload: dict[str, Any]) -> dict[str, Any]:
        active_incidents = self.incidents.list()
        route = self.router.route(
            payload.get("origin", {}),
            payload.get("destination", {}),
            active_incidents,
            mode=str(payload.get("mode", "auto")),
            avoid_highways=bool(payload.get("avoid_highways", False)),
            avoid_tolls=bool(payload.get("avoid_tolls", False)),
            avoid_ferries=bool(payload.get("avoid_ferries", False)),
        )
        for key in ("origin", "destination"):
            name = payload[key].get("name")
            route["request"][key] = {
                "latitude": float(payload[key]["latitude"]),
                "longitude": float(payload[key]["longitude"]),
                **({"name": name[:100]} if isinstance(name, str) else {}),
            }
        return route

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        question = str(payload.get("message", "")).strip()
        if not question:
            raise ValueError("message is required")
        if len(question) > 8_000:
            raise ValueError("message must be at most 8,000 characters")
        history = payload.get("history")
        history = [item for item in history if isinstance(item, dict)][-6:] if isinstance(history, list) else []
        explicit_route = payload.get("route_request")
        last_route = payload.get("last_route")
        has_previous_plan = isinstance(last_route, dict) and {"origin", "destination"} <= last_route.keys()
        if explicit_route is None and has_previous_plan and ROUTE_EXPLANATION.search(question):
            explicit_route = last_route
        route_request = explicit_route if isinstance(explicit_route, dict) else parse_route_request(question, self.landmarks)
        if not route_request and has_previous_plan and ROUTE_FOLLOWUP.search(question):
            route_request = route_preferences(question, last_route)
        route: dict[str, Any] | None = None
        if isinstance(route_request, dict):
            try:
                route = self.route(route_request)
            except RoutingUnavailable as error:
                return reply(str(error))
            if not isinstance(explicit_route, dict):
                origin = route["request"]["origin"].get("name", "your start")
                destination = route["request"]["destination"].get("name", "your destination")
                summary = route["summary"]
                first_steps = "\n".join(
                    f"{index}. {item['instruction']}"
                    for index, item in enumerate(route["maneuvers"][:6], 1) if item["instruction"]
                )
                return reply(
                    f"From {origin} to {destination}: {summary['length']:.1f} miles, "
                    f"about {round(summary['time'] / 60)} minutes.\n\n{first_steps}",
                    route=route, warnings=route["warnings"],
                )

        if route is None and (ROUTE_INTENT.search(question) or ROUTE_FOLLOWUP.search(question) or ROUTE_EXPLANATION.search(question)):
            return reply(
                "Give me a start and destination with city and state, or enter their latitude and longitude. "
                "If several places share a name, choose the correct one in the route planner."
            )

        selected_id = payload.get("landmark_id")
        selected = self.landmarks.get(selected_id[:180]) if isinstance(selected_id, str) and route is None else None
        is_lookup, places = (False, [])
        if route is None:
            is_lookup, places = (True, [selected]) if selected else place_request(question, self.landmarks)
        place = None
        if route is None and is_lookup:
            if not places:
                return reply("I couldn’t find that place. Try its full name with a city and state, or use coordinates on the map.")
            if len(places) > 1:
                return reply("Several places match that name. Add the city or state, or open a match on the map.",
                             places=[item.public() for item in places])
            place = places[0]
            if not selected and not PLACE_DETAIL.match(question):
                return self.landmark_reply(place)

        all_hits: list[SearchHit] = []
        if route is None:
            search_question = f"{place.name}, {place.region}" if place else question
            manual_query, archive_queries = retrieval_queries(search_question, history)
            hits = self.index.search(manual_query, limit=8)
            kiwix_hits = []
            for query in archive_queries:
                try:
                    kiwix_hits = self.kiwix.search(query, limit=3)
                except (OSError, URLError, ValueError):
                    break
                if kiwix_hits:
                    break
            # Include both sources of evidence within the model's context.
            all_hits = hits[:3] + kiwix_hits + hits[3:]
        if place:
            all_hits.insert(0, SearchHit(f"landmark:{place.id}", place.name, self.landmark_details(place)))
        if route is None and not all_hits:
            return reply("I couldn't find enough evidence in the installed library. Try a more specific question or open the library directly.")
        route_context = None
        if route:
            route_context = {key: route[key] for key in ("summary", "warnings", "request")}
            route_context["maneuvers"] = route["maneuvers"][:12]
        messages, used_hits = build_messages(
            question=question,
            hits=all_hits,
            incidents=self.incidents.list(),
            route=route_context,
            history=history,
            max_context_chars=self.settings.max_context_chars,
        )
        try:
            answer = self.llm.chat(messages)
        except ModelUnavailable:
            if place:
                return self.landmark_reply(place)
            raise
        return {
            "answer": answer,
            "sources": [
                {"id": f"S{index}", "title": hit.title, "source": hit.source,
                 "url": self.source_link(hit)}
                for index, hit in enumerate(used_hits, start=1)
            ],
            "route": route,
            "warnings": route["warnings"] if route else [],
            "places": [place.public()] if place else [],
        }

    @staticmethod
    def landmark_details(place: Landmark) -> str:
        text = f"{place.name} is in {place.region} ({place.latitude:.5f}, {place.longitude:.5f})."
        if place.category:
            text += f" It is listed as {place.category}."
        if place.status:
            text += f" The catalog marks it as {place.status}."
        if place.source:
            text += f" Coordinates from {place.source}."
        return text

    @classmethod
    def landmark_reply(cls, place: Landmark) -> dict:
        return reply(cls.landmark_details(place), places=[place.public()])

    @staticmethod
    def source_link(hit: SearchHit) -> str:
        if hit.source.startswith("landmark:"):
            return "/planner/?" + urlencode({"place": hit.source.removeprefix("landmark:")})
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
        parsed = urlparse(self.path)
        path = parsed.path
        if path in {"/api/health", "/api/status"}:
            self._json(200, self.app.status())
            return
        if path == "/api/incidents":
            self._json(200, self.app.incidents.feature_collection())
            return
        if path == "/api/landmarks":
            self._json(*self.app.landmarks.response(parse_qs(parsed.query), planner=True))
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
        except (ValueError, KeyError, TypeError) as error:
            self._json(400, {"error": str(error)})
        except ModelUnavailable as error:
            self._json(503, {"error": str(error)})
        except RoutingUnavailable as error:
            self._json(503, {"error": str(error)})
        except sqlite3.Error:
            self._json(503, {"error": "The local index could not finish the lookup. Try a more specific name."})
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
