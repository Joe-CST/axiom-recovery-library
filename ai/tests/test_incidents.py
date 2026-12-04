from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.incidents import Incident, IncidentStore  # noqa: E402


class IncidentTests(unittest.TestCase):
    def test_boundary_is_closed_and_buffered(self) -> None:
        incident = Incident.from_payload(
            {
                "name": "Test",
                "kind": "radiological",
                "latitude": 28.5,
                "longitude": -81.3,
                "radius_km": 5,
                "uncertainty_km": 2,
            }
        )
        ring = incident.polygon(points=24)
        self.assertEqual(ring[0], ring[-1])
        self.assertEqual(len(ring), 25)
        self.assertEqual(incident.planning_radius_km, 7)

    def test_requires_user_radius(self) -> None:
        with self.assertRaises(KeyError):
            Incident.from_payload({"latitude": 1, "longitude": 2})

    def test_store_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = IncidentStore(Path(directory) / "incidents.sqlite3")
            try:
                incident = store.save(
                    Incident.from_payload(
                        {"name": "Flood", "kind": "flood", "latitude": 30, "longitude": -82, "radius_km": 3}
                    )
                )
                self.assertEqual(store.list()[0].id, incident.id)
                self.assertTrue(store.delete(incident.id))
                self.assertEqual(store.list(), [])
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()
