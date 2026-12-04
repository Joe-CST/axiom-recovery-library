from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.service import parse_route_request  # noqa: E402


class ServiceTests(unittest.TestCase):
    def test_parses_coordinate_route(self) -> None:
        result = parse_route_request(
            "Drive from 28.54,-81.38 to 28.30,-81.40 and avoid highways and tolls"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["origin"], {"latitude": 28.54, "longitude": -81.38})
        self.assertTrue(result["avoid_highways"])
        self.assertTrue(result["avoid_tolls"])

    def test_ignores_unrelated_coordinates(self) -> None:
        self.assertIsNone(parse_route_request("Incident readings at 28.54,-81.38"))


if __name__ == "__main__":
    unittest.main()
