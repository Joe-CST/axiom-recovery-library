"""Resolve chat navigation with known coordinates and explicit travel preferences."""

import re

from .landmarks import Landmark, LandmarkCatalog


COORDINATE_PAIR = re.compile(r"(?<![\w.])([+-]?\d{1,2}(?:\.\d+)?)\s*,\s*([+-]?\d{1,3}(?:\.\d+)?)(?![\w.])")
ROUTE_INTENT = re.compile(
    r"\b(?:route|directions|drive|walk|bike|bicycle|cycle|navigate|driving|walking|cycling)"
    r"\s+(?:me\s+)?(?:from|to|between)\b|"
    r"^\s*(?:can you\s+)?(?:route|drive|walk|bike)\s+[+-]?\d|"
    r"\b(?:how (?:do|can) (?:i|we) (?:get|go)|take me|get me) (?:from|to)\b", re.I
)
PLACE_INTENT = re.compile(
    r"^\s*(?:(?:can|could) you\s+)?(?:where (?:is|are)|show(?: me)?|find|locate|pin|(?:the )?coordinates (?:for|of))\s+",
    re.I,
)
PLACE_DETAIL = re.compile(r"^\s*(?:tell me about|what is)\s+", re.I)
PREFERENCE = re.compile(r"\b(?:avoid(?:ing)?|without|no)\b", re.I)
END_TAIL = re.compile(
    r"\s+(?:(?:and |but )?(?:avoid(?:ing)?|without|prefer)\b|by (?:car|bike|bicycle)\b|on foot\b|please\s*[?.!]*$)",
    re.I,
)


def point(value: str, catalog: LandmarkCatalog | None = None) -> dict | None:
    match = COORDINATE_PAIR.fullmatch(value.strip().strip("()[]?.!"))
    if match:
        latitude, longitude = map(float, match.groups())
        if -90 <= latitude <= 90 and -180 <= longitude <= 180:
            return {"latitude": latitude, "longitude": longitude}
    place = (catalog or LandmarkCatalog()).resolve(value)
    return place.point() if place else None


def place_request(message: str, catalog: LandmarkCatalog | None = None) -> tuple[bool, list[Landmark]]:
    catalog = catalog or LandmarkCatalog()
    match = PLACE_INTENT.match(message) or PLACE_DETAIL.match(message)
    if match:
        label = re.sub(r"\s+(?:on (?:the )?map|please)\s*[?.!]*$", "", message[match.end():], flags=re.I)
        places = catalog.search(label, exact=True)
        # General questions such as "Find instructions for raising chickens"
        # belong to the library. An explicit map lookup gets a map response.
        explicit_map = re.search(r"\b(?:on the map|locate|pin|coordinates (?:for|of))\b", message, re.I)
        return bool(places or explicit_map), places
    # Bare landmark names are useful; full unrelated questions go to the library.
    places = catalog.search(message, exact=True) if len(message.split()) <= 6 and "?" not in message else []
    return bool(places), places


def parse_route_request(message: str, catalog: LandmarkCatalog | None = None) -> dict | None:
    if not ROUTE_INTENT.search(message):
        return None
    endpoints = re.search(r"\bfrom\s+(.+?)\s+to\s+(.+)", message, re.I)
    reversed_order = False
    if not endpoints:
        endpoints = re.search(r"\bto\s+(.+?)\s+from\s+(.+)", message, re.I)
        reversed_order = endpoints is not None
    if endpoints:
        first, second = endpoints.groups()
        second = END_TAIL.split(second, maxsplit=1)[0]
        start, end = (second, first) if reversed_order else (first, second)
        origin, destination = point(start, catalog), point(end, catalog)
    else:
        pairs = [match.group() for match in COORDINATE_PAIR.finditer(message)]
        if len(pairs) != 2:
            return None
        origin, destination = map(point, pairs)
    if origin is None or destination is None:
        return None
    return route_preferences(message, {"origin": origin, "destination": destination})


def route_preferences(message: str, plan: dict) -> dict:
    lower = message.lower()
    if re.search(r"\b(?:walk(?:ing)?|on foot)\b", lower):
        mode = "pedestrian"
    elif re.search(r"\b(?:bike|bicycle|cycl(?:e|ing)|biking)\b", lower):
        mode = "bicycle"
    elif re.search(r"\b(?:drive|driving|by car)\b", lower):
        mode = "auto"
    else:
        mode = plan.get("mode", "auto")
    match = PREFERENCE.search(lower)
    clause = lower[match.end():] if match else ""
    return {
        "origin": plan["origin"], "destination": plan["destination"], "mode": mode,
        "avoid_highways": "highway" in clause or bool(plan.get("avoid_highways")),
        "avoid_tolls": "toll" in clause or bool(plan.get("avoid_tolls")),
        "avoid_ferries": bool(re.search(r"\bferr(?:y|ies)\b", clause)) or bool(plan.get("avoid_ferries")),
    }
