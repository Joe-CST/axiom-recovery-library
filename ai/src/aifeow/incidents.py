from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import math
import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4


EARTH_RADIUS_KM = 6_371.0088
ALLOWED_TYPES = {"nuclear", "radiological", "chemical", "wildfire", "flood", "meteor", "other"}


@dataclass(frozen=True)
class Incident:
    id: str
    name: str
    kind: str
    latitude: float
    longitude: float
    radius_km: float
    uncertainty_km: float
    created_at: str
    note: str = ""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "Incident":
        latitude = float(payload["latitude"])
        longitude = float(payload["longitude"])
        radius_km = float(payload["radius_km"])
        uncertainty_km = float(payload.get("uncertainty_km", 0.0))
        kind = str(payload.get("kind", "other")).lower()
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Incident coordinates are outside valid latitude/longitude ranges")
        if not 0.1 <= radius_km <= 1_000:
            raise ValueError("radius_km must be between 0.1 and 1000")
        if not 0 <= uncertainty_km <= 1_000:
            raise ValueError("uncertainty_km must be between 0 and 1000")
        if kind not in ALLOWED_TYPES:
            raise ValueError(f"kind must be one of: {', '.join(sorted(ALLOWED_TYPES))}")
        name = str(payload.get("name") or f"{kind.title()} incident").strip()[:100]
        note = str(payload.get("note", "")).strip()[:1_000]
        return cls(
            id=str(payload.get("id") or uuid4()),
            name=name,
            kind=kind,
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            uncertainty_km=uncertainty_km,
            created_at=str(payload.get("created_at") or datetime.now(timezone.utc).isoformat()),
            note=note,
        )

    @property
    def planning_radius_km(self) -> float:
        return self.radius_km + self.uncertainty_km

    def polygon(self, points: int = 72) -> list[list[float]]:
        angular = self.planning_radius_km / EARTH_RADIUS_KM
        lat1 = math.radians(self.latitude)
        lon1 = math.radians(self.longitude)
        ring: list[list[float]] = []
        for step in range(points):
            bearing = 2 * math.pi * step / points
            lat2 = math.asin(
                math.sin(lat1) * math.cos(angular)
                + math.cos(lat1) * math.sin(angular) * math.cos(bearing)
            )
            lon2 = lon1 + math.atan2(
                math.sin(bearing) * math.sin(angular) * math.cos(lat1),
                math.cos(angular) - math.sin(lat1) * math.sin(lat2),
            )
            ring.append([math.degrees(lon2), math.degrees(lat2)])
        ring.append(ring[0])
        return ring

    def feature(self) -> dict[str, Any]:
        return {
            "type": "Feature",
            "properties": {
                **asdict(self),
                "planning_radius_km": self.planning_radius_km,
                "boundary_basis": "user supplied radius plus uncertainty buffer",
            },
            "geometry": {"type": "Polygon", "coordinates": [self.polygon()]},
        }


class IncidentStore:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def save(self, incident: Incident) -> Incident:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO incidents(id, payload, created_at) VALUES (?, ?, ?)",
                (incident.id, json.dumps(asdict(incident)), incident.created_at),
            )
        return incident

    def delete(self, incident_id: str) -> bool:
        with self.connection:
            cursor = self.connection.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
        return cursor.rowcount > 0

    def list(self) -> list[Incident]:
        rows = self.connection.execute(
            "SELECT payload FROM incidents ORDER BY created_at DESC"
        ).fetchall()
        return [Incident(**json.loads(row["payload"])) for row in rows]

    def feature_collection(self) -> dict[str, Any]:
        return {"type": "FeatureCollection", "features": [item.feature() for item in self.list()]}
