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
        def put(id, membership, selected=True, i=0, account=None):
            return client.put(url+"/celebration/"+id, headers=headers[i], json={"account_id":account or ids[i],"membership":membership,"selected":selected})
        def get(i=0):
            return client.get(url+"/celebration/joseph", headers=headers[i])
        with patch("routers.my_saints_routes.approved_directory",return_value=("release",directory)), patch("routers.my_saints_routes.feast_dates",return_value={"joseph":"2026-03-19"}):
            self.assertEqual(client.get(url).status_code,401)
            self.assertEqual(get().json()["preference"],"none")
            self.assertEqual(put("joseph","patron").status_code,200)
            self.assertEqual(put("joseph","patron").status_code,200)
            self.assertEqual(get(1).json()["preference"],"none")
            self.assertEqual(put("joseph","favorite",i=1,account=ids[0]).status_code,403)
            self.assertEqual(put("group","patron").status_code,422)
            self.assertEqual(put("missing","favorite").status_code,422)
            self.assertEqual(get().json()["preference"],"patron")
            self.assertEqual(put("joseph","favorite").json()["preference"],"both")
            self.assertEqual(put("joseph","favorite",False).json()["preference"],"patron")
            self.assertEqual(put("joseph","favorite").json()["preference"],"both")
            self.assertEqual(put("joseph","patron",False).json()["preference"],"favorite")
            self.assertEqual(put("joseph","patron").json()["preference"],"both")
            rows=client.get(url,headers=headers[0],params={"lang":"es"}).json()["items"]
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["name"],"José")
            self.assertEqual(rows[0]["feast_date"],"2026-03-19")
            self.assertEqual(rows[0]["preference"],"both")
            self.assertEqual(put("joseph","patron",False).json()["preference"],"favorite")
            self.assertEqual(put("joseph","favorite",False).status_code,200)
            self.assertEqual(get().json()["preference"],"none")
            self.assertEqual(client.get(url,headers=headers[0]).json()["items"],[])
            # Legacy rows retain only the category explicitly stored before migration.
            with SessionLocal() as db:
                db.add(models.SavedSaint(user_id=int(ids[0]),record_type="celebration",record_id="joseph",patron=False,favorite=None))
                db.commit()
            self.assertEqual(get().json()["preference"],"favorite")
            self.assertEqual(put("joseph","patron").json()["preference"],"both")
            self.assertEqual(put("joseph","favorite",False).json()["preference"],"patron")
            self.assertEqual(put("joseph","patron",False).json()["preference"],"none")
            with SessionLocal() as db:
                db.add(models.SavedSaint(user_id=int(ids[0]),record_type="celebration",record_id="joseph",patron=True,favorite=None))
                db.commit()
            self.assertEqual(get().json()["preference"],"patron")
            self.assertEqual(put("joseph","patron",False).json()["preference"],"none")

if __name__ == "__main__":
    unittest.main()
