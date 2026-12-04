"""Offline map pins sourced from Wikidata P625 (CC0). See docs/AI-EDITION.md."""

from dataclasses import asdict, dataclass
import re
import unicodedata


def normalize_name(value: str) -> str:
    plain = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", plain)).removeprefix("the ")


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    region: str
    latitude: float
    longitude: float
    wikidata: str
    aliases: tuple[str, ...] = ()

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
