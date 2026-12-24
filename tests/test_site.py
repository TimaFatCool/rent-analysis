import unittest
from unittest.mock import patch

import requests
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import initialize, get_session
from app.main import app, currency

OFFER = dict(
    district="Южный", rooms=1, area_m2=41, metro_min=29,
    renovation="стандартный", rent_rub=31000
)


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False}
        )
        initialize(cls.engine)

        def test_db():
            with Session(cls.engine) as db:
                yield db

        app.dependency_overrides[get_session] = test_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        app.dependency_overrides.clear()
        cls.engine.dispose()

    def estimate(self, **changes):
        return self.client.post("/api/estimate", json=OFFER | changes).json()

    def test_example(self):
        data = self.estimate()
        self.assertEqual(data["estimate"], 24500)
        self.assertEqual(data["count"], 40)
        self.assertEqual(data["difference"], 6500)
        self.assertEqual(data["percent"], 26.5)
        self.assertTrue(data["warning"])

    def test_exact_threshold(self):
        self.assertFalse(self.estimate(rent_rub=28175)["warning"])
        self.assertTrue(self.estimate(rent_rub=28176)["warning"])

    def test_lower_price(self):
        self.assertLess(self.estimate(rent_rub=22000)["difference"], 0)

    def test_no_matches(self):
        self.assertIsNone(self.estimate(area_m2=200)["estimate"])

    def test_invalid_price(self):
        result = self.client.post("/api/estimate", json=OFFER | {"rent_rub": -1})
        self.assertEqual(result.status_code, 422)

    def test_districts(self):
        rows = self.client.post("/api/districts", json=OFFER).json()
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["estimate"], 24500)

    def test_history(self):
        saved = self.client.post("/api/history", json=OFFER)
        self.assertEqual(saved.status_code, 201)
        key = saved.json()["id"]
        records = self.client.get("/api/history").json()
        self.assertEqual(records[0]["id"], key)
        self.client.delete(f"/api/history/{key}")
        self.assertEqual(self.client.get("/api/history").json(), [])

    def test_offline(self):
        with patch.object(currency, "rates", side_effect=requests.Timeout):
            self.assertEqual(self.client.get("/api/rates").status_code, 503)
            self.assertEqual(self.estimate()["estimate"], 24500)
