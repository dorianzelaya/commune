"""Isolated My Saints tests; mock the approved publication, never production."""
import os
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + temp.name + "/saints.db"
os.environ["JWT_SECRET"] = "test-only-my-saints-secret"
from fastapi import FastAPI
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal
from auth import create_access_token
from routers.my_saints_routes import router
import models

class SavedSaintTest(unittest.TestCase):
    def test_preferences(self):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            users = [models.User(first_name="Test", email=f"my-saints-{i}@example.invalid", hashed_password="unused") for i in range(2)]
            db.add_all(users)
            db.commit()
            ids = [str(u.id) for u in users]
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        headers = [{"Authorization": "Bearer " + create_access_token({"sub": i})} for i in ids]
        url = "/auth/my-saints"
        record = SimpleNamespace(kind="individual_saint", subjects=[], artwork=None,
                                 text=SimpleNamespace(at=lambda lang: SimpleNamespace(name="Joseph" if lang=="en" else "José")))
        directory = SimpleNamespace(celebrations={"joseph":record,"group":SimpleNamespace(kind="saint_group")}, identities={})
        def put(id, value, i=0, account=None):
            return client.put(url+"/celebration/"+id, headers=headers[i], json={"account_id":account or ids[i],"preference":value})
        def get(i=0):
            return client.get(url+"/celebration/joseph", headers=headers[i])
        with patch("routers.my_saints_routes.approved_directory",return_value=("release",directory)), patch("routers.my_saints_routes.feast_dates",return_value={"joseph":"2026-03-19"}):
            self.assertEqual(client.get(url).status_code,401)
            self.assertEqual(get().json()["preference"],"none")
            self.assertEqual(put("joseph","patron").status_code,200)
            self.assertEqual(put("joseph","patron").status_code,200)
            self.assertEqual(get(1).json()["preference"],"none")
            self.assertEqual(put("joseph","favorite",1,ids[0]).status_code,403)
            self.assertEqual(put("group","patron").status_code,422)
            self.assertEqual(put("missing","favorite").status_code,422)
            self.assertEqual(put("joseph","favorite").json()["preference"],"favorite")
            rows=client.get(url,headers=headers[0],params={"lang":"es"}).json()["items"]
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["name"],"José")
            self.assertEqual(rows[0]["feast_date"],"2026-03-19")
            self.assertEqual(put("joseph","none").status_code,200)
            self.assertEqual(get().json()["preference"],"none")
            self.assertEqual(client.get(url,headers=headers[0]).json()["items"],[])

if __name__ == "__main__":
    unittest.main()
