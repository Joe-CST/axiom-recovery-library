"""Offline map pins sourced from Wikidata P625 (CC0). See docs/AI-EDITION.md."""

from contextlib import closing
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sqlite3
from time import monotonic
import unicodedata


LANDMARK_DATA = Path("/srv/prepper-library/landmarks/landmarks.sqlite")


def normalize_name(value: str) -> str:
    plain = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return " ".join(re.findall(r"[^\W_]+", plain)).removeprefix("the ")


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    region: str
    latitude: float
    longitude: float
    wikidata: str
    aliases: tuple[str, ...] = ()
    category: str = ""
    source: str = ""
    status: str = ""

    def public(self) -> dict:
        result = asdict(self)
        result.pop("aliases")
        return result

    def point(self) -> dict:
        return {"latitude": self.latitude, "longitude": self.longitude, "name": self.name}


LANDMARKS = (
    Landmark("white-house", "White House", "Washington, D.C.", 38.89778, -77.03667, "Q35525"),
    Landmark("lincoln-memorial", "Lincoln Memorial", "Washington, D.C.", 38.88928, -77.05014, "Q213559"),
    Landmark("washington-monument", "Washington Monument", "Washington, D.C.", 38.88947, -77.03524, "Q178114"),
    Landmark("us-capitol", "United States Capitol", "Washington, D.C.", 38.88972, -77.00917, "Q54109",
             ("US Capitol", "U.S. Capitol", "Capitol Building", "US Capitol Building")),
    Landmark("statue-of-liberty", "Statue of Liberty", "New York Harbor", 40.68921, -74.04443, "Q9202"),
    Landmark("empire-state-building", "Empire State Building", "New York", 40.74833, -73.98556, "Q9188"),
    Landmark("golden-gate-bridge", "Golden Gate Bridge", "California", 37.81972, -122.47861, "Q44440"),
    Landmark("space-needle", "Space Needle", "Seattle", 47.62028, -122.34917, "Q5317"),
    Landmark("mount-rushmore", "Mount Rushmore", "South Dakota", 43.87889, -103.45917, "Q83497", ("Mt Rushmore",)),
    Landmark("independence-hall", "Independence Hall", "Philadelphia", 39.94889, -75.15000, "Q390028"),
    Landmark("gateway-arch", "Gateway Arch", "St. Louis", 38.62461, -90.18497, "Q2027162", ("St Louis Arch",)),
    Landmark("hoover-dam", "Hoover Dam", "Nevada / Arizona", 36.01583, -114.73778, "Q172822"),
    Landmark("niagara-falls", "Niagara Falls (waterfalls)", "Ontario / New York", 43.08000, -79.07111, "Q34221",
             ("Niagara Falls", "Cataratas del Niagara")),
    Landmark("cn-tower", "CN Tower", "Toronto", 43.64275, -79.38715, "Q134883"),
    Landmark("parliament-hill", "Parliament Hill", "Ottawa", 45.42472, -75.69944, "Q1589289",
             ("Parliament Hill Ottawa", "Canadian Parliament")),
    Landmark("chateau-frontenac", "Château Frontenac", "Québec City", 46.81182, -71.20538, "Q745964"),
    Landmark("el-morro", "Castillo San Felipe del Morro", "San Juan, Puerto Rico", 18.47111, -66.12444, "Q550502",
             ("El Morro", "Castillo del Morro", "El Morro San Juan")),
    Landmark("chichen-itza", "Chichén Itzá", "Yucatán, Mexico", 20.68306, -88.56861, "Q5859"),
    Landmark("washington-dc", "Washington, D.C.", "District of Columbia", 38.89500, -77.03667, "Q61",
             ("Washington DC", "District of Columbia")),
    Landmark("new-york-city", "New York City", "New York", 40.71278, -74.00611, "Q60", ("NYC",)),
    Landmark("san-francisco", "San Francisco", "California", 37.77500, -122.41944, "Q62"),
    Landmark("toronto", "Toronto", "Ontario", 43.67028, -79.38667, "Q172"),
    Landmark("montreal", "Montréal", "Québec", 45.50334, -73.58684, "Q340"),
    Landmark("mexico-city", "Mexico City", "Mexico", 19.35377, -99.13589, "Q1489", ("Ciudad de Mexico", "CDMX")),
    Landmark("san-juan", "San Juan", "Puerto Rico", 18.46528, -66.11667, "Q41211", ("San Juan Puerto Rico",)),
)

BY_ID = {place.id: place for place in LANDMARKS}
BY_NAME = {
    normalize_name(name): place
    for place in LANDMARKS
    for name in (place.name, *place.aliases)
}


def find_landmarks(query: str, limit: int = 12) -> list[Landmark]:
    key = normalize_name(query)
    if not key:
        return list(LANDMARKS) if not query.strip() else []
    exact = BY_NAME.get(key)
    matches = [exact] if exact else []
    for name, place in BY_NAME.items():
        if key in name and place not in matches:
            matches.append(place)
    return matches[:limit]


def _phrase(value: str) -> str:
    return '"' + value + '"'


class LandmarkCatalog:
    """Search the optional coordinates database while preserving built-in map pins."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path

    def summary(self) -> dict:
        if self.path is None or not self.path.is_file():
            return {"catalog_ready": False, "count": len(LANDMARKS)}
        try:
            counts = json.loads(self.path.with_name("coverage.json").read_text(encoding="utf-8"))
            count = int(counts["places"])
        except (OSError, ValueError, TypeError, KeyError):
            count = None
        return {"catalog_ready": True, "count": count}

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA cache_size=-4096")
        deadline = monotonic() + 8
        db.set_progress_handler(lambda: int(monotonic() > deadline), 2000)
        return db

    @staticmethod
    def _place(data: sqlite3.Row) -> Landmark:
        region = ", ".join(dict.fromkeys(filter(None, (data["locality"] or data["county"], data["state_name"]))))
        return Landmark(
            f"catalog:{data['source']}:{data['source_id']}", data["name"], region,
            data["latitude"], data["longitude"], "", tuple(filter(None, data["aliases"].split("|"))),
            data["category"], data["source_title"], data["status"],
        )

    def get(self, landmark_id: str) -> Landmark | None:
        if landmark_id in BY_ID:
            return BY_ID[landmark_id]
        parts = landmark_id.split(":", 2)
        if len(parts) != 3 or parts[0] != "catalog" or self.path is None or not self.path.is_file():
            return None
        with closing(self._connect()) as db:
            item = db.execute('''
                SELECT p.*, j.name AS state_name, d.title AS source_title
                FROM place_sources s JOIN places p ON p.id=s.place_id
                JOIN jurisdictions j ON j.code=p.state JOIN datasets d ON d.id=p.source
                WHERE s.source=? AND s.source_id=?
            ''', parts[1:]).fetchone()
        return self._place(item) if item else None

    def search(self, query: str, limit: int = 12, *, exact: bool = False) -> list[Landmark]:
        query = query.strip()[:180]
        key = normalize_name(query)
        curated = BY_NAME.get(key)
        if exact and curated:
            return [curated]
        built_in = find_landmarks(query, limit) if not exact else []
        if not key or self.path is None or not self.path.is_file():
            return built_in
        with closing(self._connect()) as db:
            state_names = dict(db.execute("SELECT code, name FROM jurisdictions"))
            jurisdictions = {normalize_name(name): code for code, name in state_names.items()}
            jurisdictions.update({code.lower(): code for code in state_names})
            jurisdictions.update({"washington dc": "DC", "d c": "DC"})
            parts = [normalize_name(part) for part in re.split(r"\s*,\s*", query) if normalize_name(part)]
            if len(parts) == 1 and " in " in parts[0]:
                parts = parts[0].rsplit(" in ", 1)
            state = jurisdictions.get(parts[-1]) if len(parts) > 1 else None
            if state:
                parts.pop()
            name, *areas = parts
            if len(name) < 2:
                return built_in
            known = BY_NAME.get(name)
            if known and state and normalize_name(state_names[state]) in normalize_name(known.region):
                if all(area in normalize_name(known.region) for area in areas):
                    if exact:
                        return [known]
                    built_in = [known]
            place_name = f"{{name aliases}} : {_phrase(name)}"
            region = (f" AND state : {_phrase(state)}" if state else "") + "".join(
                f" AND {{county locality}} : {_phrase(area)}" for area in areas
            )

            def matches(expression: str) -> list[Landmark]:
                records = db.execute('''
                    SELECT p.*, j.name AS state_name, d.title AS source_title
                    FROM (SELECT rowid FROM place_search WHERE place_search MATCH ? LIMIT 250) found
                    JOIN places p ON p.id=found.rowid JOIN jurisdictions j ON j.code=p.state
                    JOIN datasets d ON d.id=p.source
                    ORDER BY (p.name_key<>?), (p.status IN ('closed', 'permanently closed', 'legacy 2021', 'historical')),
                             (p.source='overture'), p.name_key
                ''', (expression + region, name))
                result = []
                for record in records:
                    place = self._place(record)
                    if exact and all(normalize_name(value) != name for value in (place.name, *place.aliases)):
                        continue
                    if any(normalize_name(item.name) == normalize_name(place.name)
                           and abs(item.latitude-place.latitude) < 0.0012
                           and abs(item.longitude-place.longitude) < 0.0012 for item in result + built_in):
                        continue
                    result.append(place)
                    if len(result) == limit:
                        break
                return result

            results = matches(place_name)
            if not results and not exact and len(name) >= 3:
                results = matches(place_name + "*")
        return (built_in + results)[:limit]

    def resolve(self, query: str) -> Landmark | None:
        places = self.search(query, limit=2, exact=True)
        return places[0] if len(places) == 1 else None

    def response(self, args: dict[str, list[str]], *, planner: bool = False) -> tuple[int, dict]:
        try:
            if args.get("meta") == ["1"]:
                return 200, {**self.summary(), "planner": planner}
            if landmark_id := args.get("id", [""])[0][:180]:
                place = self.get(landmark_id)
                return (200 if place else 404), {"places": [place.public()] if place else []}
            return 200, {"places": [place.public() for place in self.search(args.get("q", [""])[0])]}
        except sqlite3.Error:
            return 503, {"error": "Landmark lookup could not finish. Try a place name with its city and state."}
