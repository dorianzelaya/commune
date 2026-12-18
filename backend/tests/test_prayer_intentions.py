"""Use only a disposable local test database."""
import os
import tempfile
import unittest
from uuid import uuid4
temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = (
    "postgresql://prayer_test:prayer_test@127.0.0.1:55432/prayer_test"
    if os.environ.get("PRAYER_TEST_POSTGRES") == "1"
    else "sqlite:///" + temp.name + "/intentions.db"
)
os.environ["JWT_SECRET"] = "test-only-intentions-secret"
from fastapi import FastAPI
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal
from auth import create_access_token
from routers.prayer_intentions_routes import router
import models

class IntentionsTest(unittest.TestCase):
    def test_lifecycle_and_isolation(self):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            users = [models.User(first_name="Test", email=f"intentions-{i}@example.invalid", hashed_password="unused") for i in range(2)]
            db.add_all(users)
            db.commit()
            ids = [str(u.id) for u in users]
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        h = [{"Authorization": "Bearer " + create_access_token({"sub": uid})} for uid in ids]
        url = "/auth/prayer-intentions"
        key = str(uuid4())
        self.assertEqual(client.get(url).status_code, 401)
        self.assertEqual(client.get(url, headers=h[0]).json()["intentions"], [])
        self.assertEqual(client.post(url, headers=h[0], json={"id":key,"text":"   "}).status_code,422)
        payload = {"id":key,"text":" For my family "}
        for _ in range(2):
            r = client.post(url, headers=h[0], json=payload)
            self.assertEqual(r.status_code,201)
            self.assertEqual(r.json()["text"],"For my family")
        r = client.get(url, headers=h[0])
        self.assertEqual(len(r.json()["intentions"]),1)
        self.assertEqual(r.headers["Cache-Control"],"private, no-store")
        self.assertEqual(client.get(url,headers=h[1]).json()["intentions"],[])
        edit = {"text":"For my family","answered":True,"revision":0}
        self.assertEqual(client.put(url+"/"+key,headers=h[1],json=edit).status_code,404)
        self.assertEqual(client.delete(url+"/"+key,headers=h[1],params={"revision":0}).status_code,404)
        r = client.put(url+"/"+key,headers=h[0],json=edit)
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.json()["answered"])
        self.assertEqual(r.json()["revision"],1)
        self.assertEqual(client.put(url+"/"+key,headers=h[0],json=edit).status_code,409)
        self.assertEqual(client.delete(url+"/"+key,headers=h[0],params={"revision":0}).status_code,409)
        edit.update(answered=False,revision=1,text="For my parents")
        self.assertEqual(client.put(url+"/"+key,headers=h[0],json=edit).json()["text"],"For my parents")
        self.assertEqual(client.delete(url+"/"+key,headers=h[0],params={"revision":2}).status_code,204)
        self.assertEqual(client.get(url,headers=h[0]).json()["intentions"],[])
        with SessionLocal() as db:
            self.assertEqual(db.query(models.PrayerDay).filter_by(user_id=int(ids[0])).count(),0)

if __name__ == "__main__":
    unittest.main()
