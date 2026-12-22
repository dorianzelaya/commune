"""Isolated routine API tests. Never use production database credentials."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = (
    "postgresql://prayer_test:prayer_test@127.0.0.1:55432/prayer_test"
    if os.environ.get("PRAYER_TEST_POSTGRES") == "1"
    else "sqlite:///" + temp.name + "/routine.db"
)
os.environ["JWT_SECRET"] = "test-only-routine-secret"
from fastapi import FastAPI
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal
from auth import create_access_token
from routers.daily_routine_routes import router
import models

class RoutineTest(unittest.TestCase):
    def test_routine(self):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            users = [models.User(first_name="Routine", email=f"routine-test-{i}@example.invalid", hashed_password="unused") for i in range(2)]
            db.add_all(users)
            db.commit()
            ids = [str(u.id) for u in users]
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        headers = [{"Authorization": "Bearer " + create_access_token({"sub": i})} for i in ids]
        today = datetime.now(timezone.utc).date()
        url = "/auth/daily-routine"
        params = {"day": today.isoformat()}
        custom = {"id": "custom-12345678-1234-4234-8234-123456789abc", "label": "Pray for family"}
        practices = [{"id": "rosary"}, custom, {"id": "scripture"}]
        def get(i=0, day=params):
            return client.get(url, headers=headers[i], params=day)
        def edit(revision, items, i=0, account=None):
            return client.put(url, headers=headers[i], params=params, json={"account_id": account or ids[i], "revision": revision, "practices": items})
        def mark(pid, done=True):
            return client.put(url+"/completion", headers=headers[0], params=params, json={"account_id": ids[0], "practice_id": pid, "completed": done})
        self.assertEqual(client.get(url, params=params).status_code, 401)
        self.assertEqual(get().json()["practices"], [])
        self.assertEqual(edit(0, practices).status_code, 200)
        self.assertEqual(edit(0, []).status_code, 409)
        self.assertEqual(edit(1, [], i=1, account=ids[0]).status_code, 403)
        self.assertEqual(edit(1, [{"id":"invalid"}]).status_code, 422)
        self.assertEqual(edit(1, [custom,custom]).status_code, 422)
        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertTrue(all(r.status_code == 200 for r in pool.map(mark, ["rosary", custom["id"], "rosary"])))
        self.assertEqual(set(get().json()["completed"]), {"rosary", custom["id"]})
        self.assertEqual(get(1).json()["completed"], [])
        self.assertEqual(get(day={"day":(today+timedelta(days=1)).isoformat()}).json()["completed"], [])
        self.assertEqual(mark("rosary", False).json()["completed"], [custom["id"]])
        self.assertEqual(edit(1, [{"id":"scripture"},{"id":"rosary"}]).status_code, 200)
        self.assertEqual(mark(custom["id"]).status_code, 409)
        with SessionLocal() as db:
            row = db.query(models.RoutineCompletion).filter_by(user_id=int(ids[0]), practice_id=custom["id"]).one()
            self.assertEqual(row.custom_label, "Pray for family")
            self.assertEqual(db.query(models.PrayerDay).filter_by(user_id=int(ids[0])).count(), 0)
        self.assertEqual(get().json()["revision"], 2)
        self.assertEqual(get().json()["schedule_version"], 1)
        self.assertTrue(all(p["schedule"] == {"frequency":"daily","days":[]} for p in get().json()["practices"]))
        for schedule in [{"frequency":"weekly","days":[]},{"frequency":"weekly","days":[7]},
                         {"frequency":"weekly","days":[1,1]},{"frequency":"weekly","days":["1"]},
                         {"frequency":"daily","days":[0]},{"frequency":"flexible","days":[0]}]:
            self.assertEqual(edit(2,[{"id":"rosary","schedule":schedule}]).status_code,422)
        off = (today.weekday()+1)%7
        weekly = {"frequency":"weekly","days":[off]}
        optional = {"frequency":"flexible","days":[]}
        self.assertEqual(edit(2,[{"id":"rosary","schedule":weekly},{"id":"scripture","schedule":optional}]).status_code,200)
        self.assertEqual(mark("rosary").status_code,409)
        self.assertEqual(mark("scripture").status_code,200)
        # A legacy client omitting schedules cannot overwrite them.
        self.assertEqual(edit(3,[{"id":"scripture"},{"id":"rosary"}]).status_code,200)
        self.assertEqual([p["schedule"] for p in get().json()["practices"]],[optional,weekly])
        self.assertEqual(edit(4,[{"id":"rosary","schedule":{"frequency":"weekly","days":[today.weekday()]}},{"id":"scripture","schedule":optional}]).status_code,200)
        self.assertEqual(mark("rosary").status_code,200)
        self.assertEqual(set(get().json()["completed"]),{"rosary","scripture",custom["id"]})
        self.assertEqual(get(day={"day":"9999-01-01"}).status_code, 422)

if __name__ == "__main__":
    unittest.main()
