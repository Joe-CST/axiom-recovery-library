from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.retrieval import SearchHit, retrieval_queries  # noqa: E402
from aifeow.service import Application, parse_route_request  # noqa: E402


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

    def test_routes_between_named_landmarks_offline(self) -> None:
        plan = parse_route_request("Can you walk from the Lincoln Memorial to the White House?")
        self.assertEqual(plan["origin"]["name"], "Lincoln Memorial")
        self.assertEqual(plan["destination"]["longitude"], -77.03667)
        self.assertEqual(plan["mode"], "pedestrian")

    def test_unknown_endpoint_does_not_guess_from_other_landmarks(self) -> None:
        self.assertIsNone(parse_route_request("Drive from the White House to my house near the Lincoln Memorial"))

    def test_landmark_lookup_does_not_need_the_model(self) -> None:
        app = object.__new__(Application)
        result = app.chat({"message": "Show the White House on the map"})
        self.assertEqual(result["places"][0]["id"], "white-house")
        self.assertIn("38.89778", result["answer"])

    def test_chat_recalculates_a_route_for_a_follow_up(self) -> None:
        app = object.__new__(Application)
        app.route = Mock(side_effect=lambda plan: {
            "request": plan, "summary": {"length": 1.2, "time": 240},
            "maneuvers": [{"instruction": "Turn left."}], "warnings": [],
        })
        initial = app.chat({"message": "Drive from the Lincoln Memorial to the White House"})
        result = app.chat({"message": "Avoid highways", "last_route": initial["route"]["request"]})
        self.assertIn("Turn left", result["answer"])
        self.assertTrue(app.route.call_args.args[0]["avoid_highways"])

    def test_knowledge_follow_up_reuses_the_topic(self) -> None:
        history = [{"role": "user", "content": "How do I boil and store drinking water?"}]
        manual, archives = retrieval_queries("How long can I keep it?", history)
        self.assertIn("drinking water", manual)
        self.assertIn("drinking water", archives[0])

    def test_manual_and_archive_evidence_reach_the_model(self) -> None:
        app = object.__new__(Application)
        app.settings = Mock(max_context_chars=6500)
        app.index = Mock()
        app.index.search.return_value = [SearchHit("water.pdf", "Water manual", "Local document evidence.")]
        app.kiwix = Mock()
        app.kiwix.search.return_value = [
            SearchHit("http://127.0.0.1:8080/content/wiki/Water", "Water", "Local archive evidence.")
        ]
        app.incidents = Mock()
        app.incidents.list.return_value = []
        app.llm = Mock()
        app.llm.chat.return_value = "Answer from [S1] and [S2]."
        result = app.chat({"message": "How do I treat drinking water?"})
        self.assertEqual([source["url"] for source in result["sources"]], ["/manuals/water.pdf", "/content/wiki/Water"])
        prompt = app.llm.chat.call_args.args[0][1]["content"]
        self.assertIn("Local document evidence", prompt)
        self.assertIn("Local archive evidence", prompt)

if __name__ == "__main__":
    unittest.main()
