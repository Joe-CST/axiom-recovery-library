from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.landmarks import LandmarkCatalog
from aifeow.navigation import parse_route_request
from aifeow.service import Application


class LandmarkCatalogTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "landmarks.sqlite"
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        db.executescript('''
            CREATE TABLE places (id INTEGER PRIMARY KEY, state, name, name_key, category,
                latitude, longitude, county, locality, aliases, status, source, source_id);
            CREATE TABLE place_sources (source, source_id, place_id);
            CREATE TABLE jurisdictions (code, name);
            CREATE TABLE datasets (id, title);
            CREATE VIRTUAL TABLE place_search USING fts5(name, aliases, state, locality, county, category,
                content='places', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
            INSERT INTO jurisdictions VALUES ('PR','Puerto Rico'), ('MA','Massachusetts'), ('IL','Illinois');
            INSERT INTO datasets VALUES ('catalog-source','Catalog test records');
        ''')
        rows = [
            ('PR', 'Museo de Arte de Puerto Rico', 'museo de arte de puerto rico', 'Museum', 18.4484, -66.0665,
             'San Juan', 'San Juan', 'Art Museum of Puerto Rico', '', 'catalog-source', 'art-1'),
            ('PR', 'Museo de Arte de Puerto Rico', 'museo de arte de puerto rico', 'Museum', 18.4485, -66.0656,
             'San Juan', 'San Juan', '', '', 'catalog-source', 'art-2'),
            ('PR', 'Parque de las Palomas', 'parque de las palomas', 'Park', 18.4635, -66.1185,
             'San Juan', 'San Juan', '', '', 'catalog-source', 'park-1'),
            ('MA', 'Springfield', 'springfield', 'City', 42.1015, -72.5898,
             'Hampden', 'Springfield', '', '', 'catalog-source', 'ma-1'),
            ('IL', 'Springfield', 'springfield', 'City', 39.7817, -89.6501,
             'Sangamon', 'Springfield', '', '', 'catalog-source', 'il-1'),
        ]
        db.executemany("INSERT INTO places VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        db.executescript('''
            INSERT INTO place_sources SELECT source,source_id,id FROM places;
            INSERT INTO place_search(place_search) VALUES('rebuild');
        ''')
        db.commit()
        path.with_name("coverage.json").write_text('{"places":5}', encoding="utf-8")
        self.catalog = LandmarkCatalog(path)

    def test_search_and_map_id_use_the_same_coordinates(self):
        hits = self.catalog.search("Museo de Arte de Puerto Rico, San Juan, PR")
        self.assertEqual(len(hits), 1)
        self.assertEqual(self.catalog.get(hits[0].id), hits[0])
        self.assertEqual(self.catalog.summary()["count"], 5)
        self.assertEqual(self.catalog.search("Art Museum of Puerto Rico", exact=True)[0].id, hits[0].id)

    def test_routes_use_database_places_and_refuse_an_ambiguous_endpoint(self):
        route = parse_route_request("Walk from Museo de Arte de Puerto Rico, San Juan, PR to Parque de las Palomas, PR", self.catalog)
        self.assertEqual(route["origin"]["longitude"], -66.0665)
        self.assertEqual(route["destination"]["latitude"], 18.4635)
        self.assertIsNone(parse_route_request("Drive from Springfield to the White House", self.catalog))

    def test_chat_can_find_a_place_without_running_the_model(self):
        app = object.__new__(Application)
        app.landmarks = self.catalog
        app.llm = Mock()
        result = app.chat({"message": "Where is Parque de las Palomas, PR?"})
        self.assertIn("18.46350", result["answer"])
        self.assertEqual(result["places"][0]["id"], "catalog:catalog-source:park-1")
        self.assertEqual(len(app.chat({"message": "Where is Springfield?"})["places"]), 2)
        app.llm.chat.assert_not_called()

    def test_place_details_give_the_model_a_local_citation(self):
        app = object.__new__(Application)
        app.landmarks = self.catalog
        app.settings = Mock(max_context_chars=6500)
        app.index = Mock()
        app.index.search.return_value = []
        app.incidents = Mock()
        app.incidents.list.return_value = []
        app.kiwix = Mock()
        app.kiwix.search.return_value = []
        app.llm = Mock()
        app.llm.chat.return_value = "A park in San Juan [S1]."
        result = app.chat({"message": "Tell me about Parque de las Palomas, PR."})
        self.assertEqual(result["sources"][0]["url"], "/planner/?place=catalog%3Acatalog-source%3Apark-1")
        self.assertIn("Catalog test records", app.llm.chat.call_args.args[0][1]["content"])
