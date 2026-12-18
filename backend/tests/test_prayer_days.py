"""Isolated integration tests. Never use the production DATABASE_URL."""
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

temp = tempfile.TemporaryDirectory()
# Only a disposable local CI database or fresh temporary SQLite file.
os.environ["DATABASE_URL"] = (
    "postgresql://prayer_test:prayer_test@127.0.0.1:55432/prayer_test"
    if os.environ.get("PRAYER_TEST_POSTGRES") == "1"
    else "sqlite:///" + temp.name + "/test.db"
)
os.environ["JWT_SECRET"] = "test-only-prayer-days-secret"
from fastapi import FastAPI
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal
from auth import create_access_token
import models
from routers.prayer_days_routes import router

class PrayerDaysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            users = [models.User(first_name="Test",email=f"prayer-test-{i}@example.invalid",hashed_password="unused") for i in range(2)]
            db.add_all(users)
            db.commit()
            cls.ids = [str(u.id) for u in users]
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def headers(self, i):
        return {"Authorization": "Bearer " + create_access_token({"sub": self.ids[i]})}

    def test_history(self):
        url = "/auth/prayer-days"
        headers = self.headers(0)
        d1, d2 = [(date.today() - timedelta(days=i)).isoformat() for i in (2, 1)]
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get(url,headers=headers).json()["dates"], [])
        def add(day):
            return self.client.post(url,headers=headers,json={"account_id":self.ids[0],"dates":[day]})
        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertTrue(all(r.status_code == 200 for r in pool.map(add,[d1,d2,d1])))
        self.assertEqual(self.client.get(url,headers=headers).json()["dates"], [d1,d2])
        self.assertEqual(self.client.get(url,headers=self.headers(1)).json()["dates"], [])
        self.assertEqual(self.client.post(url,headers=self.headers(1),json={"account_id":self.ids[0],"dates":[d1]}).status_code,403)
        self.assertEqual(add("2026-02-30").status_code,422)
        self.assertEqual(add("9999-01-01").status_code,422)
        self.assertEqual(self.client.get(url,headers=headers).json()["dates"], [d1,d2])

if __name__ == "__main__":
    unittest.main()
