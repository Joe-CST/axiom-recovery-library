from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .incidents import Incident


class RoutingUnavailable(RuntimeError):
    pass


def _coordinate(value: dict[str, Any], label: str) -> dict[str, float]:
    try:
        latitude = float(value["latitude"])
        longitude = float(value["longitude"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{label} requires numeric latitude and longitude") from error
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError(f"{label} is outside valid latitude/longitude ranges")
    return {"lat": latitude, "lon": longitude}


def decode_polyline6(value: str) -> list[list[float]]:
    coordinates: list[list[float]] = []
    index = 0
    latitude = 0
    longitude = 0
    while index < len(value):
        shifts = []
        for _axis in range(2):
            result = 0
            shift = 0
            while True:
                if index >= len(value):
                    raise ValueError("Invalid encoded route shape")
                byte = ord(value[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            shifts.append(~(result >> 1) if result & 1 else result >> 1)
        latitude += shifts[0]
        longitude += shifts[1]
        coordinates.append([longitude / 1_000_000, latitude / 1_000_000])
    return coordinates


def route_intersects_ring(points: list[list[float]], ring: list[list[float]]) -> bool:
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def overlaps(a, b, c, d):
        return all(
            max(min(a[i], b[i]), min(c[i], d[i])) <= min(max(a[i], b[i]), max(c[i], d[i]))
            for i in (0, 1)
        )

    edges = list(zip(ring, ring[1:]))
    for a, b in zip(points, points[1:]):
        if any(overlaps(a, b, c, d) and turn(a, b, c) * turn(a, b, d) <= 0
               and turn(c, d, a) * turn(c, d, b) <= 0 for c, d in edges):
            return True
    x, y = points[0]
    return sum(
        x <= (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]
        for a, b in edges if (a[1] > y) != (b[1] > y)
    ) % 2 == 1


class ValhallaClient:
    def __init__(self, base_url: str, timeout: float = 45.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def health(self) -> bool:
        try:
            request = Request(f"{self.base_url}/status", headers={"User-Agent": "AIFEOW/0.1"})
            with urlopen(request, timeout=2) as response:
                return 200 <= response.status < 300
        except (OSError, URLError):
            return False

    def route(
        self,
        origin: dict[str, Any],
        destination: dict[str, Any],
        incidents: list[Incident],
        *,
        mode: str = "auto",
        avoid_highways: bool = False,
        avoid_tolls: bool = False,
        avoid_ferries: bool = False,
    ) -> dict[str, Any]:
        allowed_modes = {"auto", "bicycle", "pedestrian"}
        if mode not in allowed_modes:
            raise ValueError(f"mode must be one of: {', '.join(sorted(allowed_modes))}")
        locations = [_coordinate(origin, "origin"), _coordinate(destination, "destination")]
        for location in locations:
            location["search_cutoff"] = 500
            location["search_filter"] = {
                "exclude_toll": bool(avoid_tolls),
                "exclude_ferry": bool(avoid_ferries),
            }
        rings = [incident.polygon() for incident in incidents]
        if any(not -180 <= x <= 180 for ring in rings for x, _ in ring):
            raise RoutingUnavailable("An exclusion zone crosses the date line. No route can be verified with that boundary.")
        payload: dict[str, Any] = {
            "locations": locations,
            "costing": mode,
            "units": "miles",
            "language": "en-US",
            "directions_type": "instructions",
            "exclude_polygons": rings,
        }
        if mode == "auto":
            payload["costing_options"] = {
                "auto": {
                    "use_highways": 0.0 if avoid_highways else 0.5,
                    "use_tolls": 0.0 if avoid_tolls else 0.5,
                    "use_ferry": 0.0 if avoid_ferries else 0.5,
                }
            }

        request = Request(
            f"{self.base_url}/route",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "AIFEOW/0.1"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
        except HTTPError as error:
            detail = error.read(4096).decode("utf-8", errors="replace")
            raise RoutingUnavailable(f"Routing service rejected the request: {detail}") from error
        except (OSError, URLError, TimeoutError) as error:
            raise RoutingUnavailable("The offline routing engine is not available") from error

        trip = result.get("trip", {})
        legs = trip.get("legs", [])
        coordinates: list[list[float]] = []
        maneuvers: list[dict[str, Any]] = []
        for leg in legs:
            shape = leg.get("shape")
            if shape:
                decoded = decode_polyline6(shape)
                if coordinates and decoded and coordinates[-1] == decoded[0]:
                    decoded = decoded[1:]
                coordinates.extend(decoded)
            maneuvers.extend(leg.get("maneuvers", []))

        if len(coordinates) < 2:
            raise RoutingUnavailable("The offline routing engine returned no road route.")
        if rings and any(abs(a[0] - b[0]) > 180 for a, b in zip(coordinates, coordinates[1:])):
            raise RoutingUnavailable("No route can be verified across the date line with an active exclusion zone.")
        route_points = [[locations[0]["lon"], locations[0]["lat"]], *coordinates,
                        [locations[-1]["lon"], locations[-1]["lat"]]]
        if any(route_intersects_ring(route_points, ring) for ring in rings):
            raise RoutingUnavailable("The calculated route intersects an entered exclusion zone. No candidate route is available.")
        summary = trip.get("summary", {})
        warnings = [
            "This is a planning aid based on stored map data and user-entered hazard boundaries. Conditions may differ on the ground."
        ]
        if avoid_highways and summary.get("has_highway"):
            warnings.append("The route still uses at least one highway segment because the router could not fully avoid highways.")
        if avoid_ferries and summary.get("has_ferry"):
            warnings.append("The route includes a ferry segment.")
        if avoid_tolls and summary.get("has_toll"):
            warnings.append("The route includes a toll segment.")
        return {
            "summary": summary,
            "maneuvers": [
                {
                    "instruction": item.get("instruction", ""),
                    "length": item.get("length", 0),
                    "time": item.get("time", 0),
                    "highway": bool(item.get("highway", False)),
                }
                for item in maneuvers
            ],
            "geometry": {"type": "LineString", "coordinates": coordinates},
            "incidents_avoided": [incident.id for incident in incidents],
            "warnings": warnings,
            "request": {
                "mode": mode,
                "avoid_highways": avoid_highways,
                "avoid_tolls": avoid_tolls,
                "avoid_ferries": avoid_ferries,
            },
        }
