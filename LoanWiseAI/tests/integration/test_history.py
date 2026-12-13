"""``/api/history``: predictions are recorded, listed and cleared, per visitor."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from loanwise.api.owner import COOKIE_NAME
from loanwise.storage.history_repository import HistoryRepository
from tests.helpers import ApiTestCase, FakeModel, good_form


class HistoryApiTests(ApiTestCase):
    model = FakeModel()

    def test_history_roundtrip_and_clear(self):
        self.client.post("/api/predict", json=good_form())
        self.client.post("/api/predict", json=good_form(credit_history="bad"))
        b = self.client.get("/api/history").get_json()
        self.assertTrue(b["ok"])
        self.assertEqual(len(b["items"]), 2)
        newest = b["items"][0]
        for key in ("id", "created_at", "inputs", "approved", "verdict", "confidence"):
            self.assertIn(key, newest)
        self.assertEqual(newest["inputs"]["credit_history"], "bad")
        self.assertFalse(newest["approved"])
        self.assertEqual(len(self.client.get("/api/history?limit=1").get_json()["items"]), 1)
        self.assertEqual(self.client.get("/api/history?limit=abc").status_code, 200)
        self.assertEqual(self.client.delete("/api/history").get_json(), {"ok": True})
        self.assertEqual(self.client.get("/api/history").get_json()["items"], [])

    def test_failed_validation_not_saved(self):
        self.client.post("/api/predict", json={"gender": "x"})
        self.assertEqual(self.client.get("/api/history").get_json()["items"], [])


class HistoryPrivacyTests(ApiTestCase):
    """One visitor must never see, export or delete another visitor's checks."""

    model = FakeModel()

    def setUp(self):
        super().setUp()
        self.other = self.app.test_client()

    def test_owner_cookie_is_issued_httponly(self):
        resp = self.client.get("/api/history")
        header = resp.headers.get("Set-Cookie", "")
        self.assertIn(f"{COOKIE_NAME}=", header)
        self.assertIn("HttpOnly", header)
        self.assertIn("SameSite=Lax", header)
        # Once the browser has the cookie, it is not re-issued.
        self.assertNotIn("Set-Cookie", self.client.get("/api/history").headers)

    def test_each_visitor_sees_only_their_own_checks(self):
        mine = self.client.post("/api/predict", json=good_form()).get_json()["id"]
        theirs = self.other.post("/api/predict", json=good_form(credit_history="bad")).get_json()["id"]

        my_ids = [i["id"] for i in self.client.get("/api/history").get_json()["items"]]
        their_ids = [i["id"] for i in self.other.get("/api/history").get_json()["items"]]
        self.assertEqual(my_ids, [mine])
        self.assertEqual(their_ids, [theirs])

    def test_cannot_download_someone_elses_report(self):
        theirs = self.other.post("/api/predict", json=good_form()).get_json()["id"]
        self.assertEqual(self.client.get(f"/api/history/{theirs}/pdf").status_code, 404)
        resp = self.client.post("/api/report/pdf", json={"id": theirs})
        self.assertEqual(resp.status_code, 400)

    def test_clear_only_removes_own_checks(self):
        self.client.post("/api/predict", json=good_form())
        self.other.post("/api/predict", json=good_form())
        self.client.delete("/api/history")
        self.assertEqual(self.client.get("/api/history").get_json()["items"], [])
        self.assertEqual(len(self.other.get("/api/history").get_json()["items"]), 1)

    def test_forged_cookie_is_replaced(self):
        self.client.set_cookie(COOKIE_NAME, "not-a-valid-token")
        resp = self.client.get("/api/history")
        self.assertIn(f"{COOKIE_NAME}=", resp.headers.get("Set-Cookie", ""))
        self.assertEqual(resp.get_json()["items"], [])

    def test_legacy_rows_without_owner_are_hidden(self):
        db = self.settings.database_path
        with sqlite3.connect(db) as conn:
            conn.execute(
                "INSERT INTO predictions (created_at, inputs, approved, verdict, confidence) "
                "VALUES ('2024-01-01T00:00:00+00:00', '{}', 1, 'Likely Approved', 0.9)"
            )
        self.assertEqual(self.client.get("/api/history").get_json()["items"], [])


class LegacyDatabaseMigrationTests(unittest.TestCase):
    def test_old_table_gets_owner_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.db"
            with sqlite3.connect(path) as conn:
                conn.execute(
                    "CREATE TABLE predictions (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, "
                    "inputs TEXT NOT NULL, approved INTEGER NOT NULL, verdict TEXT NOT NULL, "
                    "confidence REAL NOT NULL, result TEXT)"
                )
            repo = HistoryRepository(path)
            new_id = repo.add({}, approved=True, verdict="ok", confidence=0.9, owner_id="b" * 32)
            self.assertEqual([i["id"] for i in repo.list_recent(owner_id="b" * 32)], [new_id])


if __name__ == "__main__":
    unittest.main()
