import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.incidents import Incident  # noqa: E402
from aifeow.routing import RoutingUnavailable, ValhallaClient, decode_polyline6  # noqa: E402


def encode_polyline6(points: list[tuple[float, float]]) -> str:
    output: list[str] = []
    previous_lat = 0
    previous_lon = 0
    for latitude, longitude in points:
        lat = round(latitude * 1_000_000)
        lon = round(longitude * 1_000_000)
        for delta in (lat - previous_lat, lon - previous_lon):
            value = ~(delta << 1) if delta < 0 else delta << 1
            while value >= 0x20:
                output.append(chr((0x20 | (value & 0x1F)) + 63))
                value >>= 5
            output.append(chr(value + 63))
        previous_lat, previous_lon = lat, lon
    return "".join(output)


class FakeResponse:
    status = 200

    def __init__(self, payload: dict) -> None:
        self.body = json.dumps(payload).encode()

    def __enter__(self):
        from io import BytesIO

        self.stream = BytesIO(self.body)
        return self.stream

    def __exit__(self, *args):
        return False


class RoutingTests(unittest.TestCase):
    def test_polyline6_round_trip(self) -> None:
        points = [(28.5, -81.3), (28.501234, -81.298765)]
        decoded = decode_polyline6(encode_polyline6(points))
        self.assertEqual(decoded[0], [-81.3, 28.5])
        self.assertEqual(decoded[1], [-81.298765, 28.501234])

    @patch("aifeow.routing.urlopen")
    def test_route_passes_exclusion_polygon_and_highway_preference(self, mocked_urlopen) -> None:
        shape = encode_polyline6([(28.5, -81.3), (28.6, -81.2)])
        mocked_urlopen.return_value = FakeResponse(
            {"trip": {"summary": {"length": 10, "time": 900, "has_highway": True}, "legs": [{"shape": shape, "maneuvers": []}]}}
        )
        incident = Incident.from_payload(
            {"name": "Test", "kind": "other", "latitude": 28.55, "longitude": -81.10, "radius_km": 2}
        )
        result = ValhallaClient("http://127.0.0.1:8002").route(
            {"latitude": 28.5, "longitude": -81.3},
            {"latitude": 28.6, "longitude": -81.2},
            [incident],
            avoid_highways=True,
        )
        request = mocked_urlopen.call_args.args[0]
        sent = json.loads(request.data)
        self.assertEqual(sent["costing_options"]["auto"]["use_highways"], 0.0)
        self.assertEqual(len(sent["exclude_polygons"]), 1)
        self.assertTrue(any("still uses" in warning for warning in result["warnings"]))

    @patch("aifeow.routing.urlopen")
    def test_rejects_returned_route_crossing_incident(self, mocked_urlopen) -> None:
        shape = encode_polyline6([(28.5, -81.3), (28.6, -81.2)])
        mocked_urlopen.return_value = FakeResponse(
            {"trip": {"summary": {"length": 10, "time": 900}, "legs": [{"shape": shape}]}}
        )
        incident = Incident.from_payload(
            {"latitude": 28.55, "longitude": -81.25, "radius_km": 2}
        )
        with self.assertRaisesRegex(RoutingUnavailable, "intersects"):
            ValhallaClient("http://127.0.0.1:8002").route(
                {"latitude": 28.5, "longitude": -81.3},
                {"latitude": 28.6, "longitude": -81.2},
                [incident],
            )


if __name__ == "__main__":
    unittest.main()
