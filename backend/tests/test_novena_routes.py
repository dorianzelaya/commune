"""Run separately against isolated SQLite or dedicated PostgreSQL; never production."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = (
    "postgresql://prayer_test:prayer_test@127.0.0.1:55432/prayer_test"
    if os.environ.get("PRAYER_TEST_POSTGRES") == "1"
    else "sqlite:///" + temp.name + "/novena.db")
os.environ["JWT_SECRET"] = "test-only-novena-secret"

from fastapi import FastAPI
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal
from auth import create_access_token
from models import User, PrayerDay
from novena_models import NovenaRun
from routers.novena_routes import make_router

class NovenaTest(unittest.TestCase):
    def test_account_sync(self):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            users = [User(first_name="Test", email=f"novena-{uuid4()}@example.invalid", hashed_password="unused") for _ in range(2)]
            db.add_all(users)
            db.commit()
            ids = [str(u.id) for u in users]
        app = FastAPI()
        app.include_router(make_router({("fixture","v1"),("other","v1")}))
        client = TestClient(app)
        closed = FastAPI()
        closed.include_router(make_router())
        closed_client = TestClient(closed)
        headers = [{"Authorization":"Bearer "+create_access_token({"sub":i})} for i in ids]
        url = "/auth/novenas"
        today = datetime.now(timezone.utc).date()
        d = today.isoformat()
        yesterday = (today-timedelta(days=1)).isoformat()
        tomorrow = (today+timedelta(days=1)).isoformat()
        rid = str(uuid4())
        start = {"account_id":ids[0],"id":rid,"catalog_id":"fixture","catalog_revision":"v1","date":d}
        def post(p=start, i=0):
            return client.post(url, headers=headers[i], json=p)
        def complete(run=rid, day=1, rev=0, dt=d, i=0, **extra):
            return client.put(url+"/"+run+"/completion", headers=headers[i], json={
                "account_id":ids[i],"date":dt,"day":day,"revision":rev,**extra})
        def listing(i=0):
            return client.get(url,headers=headers[i]).json()
        self.assertEqual(client.get(url).status_code,401)
        self.assertEqual(closed_client.post(url,headers=headers[0],json=start).status_code,409)
        self.assertEqual(post({**start,"catalog_revision":"unknown"}).status_code,409)
        self.assertEqual(post({**start,"date":"9999-01-01"}).status_code,422)
        self.assertEqual(post(start,i=1).status_code,403)
        self.assertEqual(post().status_code,200)
        self.assertEqual(post().json()["id"],rid)
        self.assertEqual(post({**start,"id":str(uuid4())}).status_code,409)
        self.assertEqual(listing(1)["active"],[])
        self.assertEqual(complete(i=1).status_code,404)
        self.assertEqual(complete(day=2).status_code,409)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:complete(),range(2)))
        self.assertTrue(all(r.status_code==200 for r in results))
        self.assertTrue(all(r.json()["completedDates"]==[d] for r in results))
        self.assertEqual(complete(day=2,rev=1).status_code,409)
        self.assertEqual(complete(day=2,dt=tomorrow).status_code,409)
        self.assertEqual(complete(day=2,dt=tomorrow,rev=1).status_code,200)
        self.assertEqual(listing()["active"][0]["completedDates"],[d,tomorrow])
        restart_url=url+"/"+rid+"/restart"
        new_id=str(uuid4())
        restart={"account_id":ids[0],"revision":2,"id":new_id,"date":tomorrow}
        self.assertEqual(client.post(restart_url,headers=headers[0],json={**restart,"date":d}).status_code,409)
        result=client.post(restart_url,headers=headers[0],json=restart)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()["previous"]["status"],"abandoned")
        self.assertEqual(result.json()["next"]["completedDates"],[])
        self.assertEqual(client.post(restart_url,headers=headers[0],json=restart).status_code,200)
        self.assertEqual(listing()["active"][0]["id"],new_id)
        gap_id=str(uuid4())
        self.assertEqual(post({**start,"id":gap_id,"catalog_id":"other","date":yesterday}).status_code,200)
        self.assertEqual(complete(run=gap_id).status_code,409)
        self.assertEqual(complete(run=gap_id,continue_after_gap=True).status_code,200)
        with SessionLocal() as db:
            self.assertEqual(db.query(PrayerDay).filter_by(user_id=int(ids[0])).count(),2)
            self.assertEqual(db.query(PrayerDay).filter_by(user_id=int(ids[1])).count(),0)
            # Seed a valid eight-day run to test the ninth without changing clocks.
            row=db.get(NovenaRun,(int(ids[0]),new_id))
            row.start_date=(today-timedelta(days=8)).isoformat()
            row.completed_dates=[(today-timedelta(days=n)).isoformat() for n in range(8,0,-1)]
            row.revision=8
            db.commit()
        ninth=complete(run=new_id,day=9,rev=8)
        self.assertEqual(ninth.status_code,200)
        self.assertEqual(ninth.json()["status"],"completed")
        self.assertEqual(complete(run=new_id,day=9,rev=8).status_code,200)
        self.assertEqual(client.put(url+"/"+new_id+"/abandon",headers=headers[0],json={"account_id":ids[0],"revision":9}).status_code,409)
        self.assertEqual(client.put(url+"/"+gap_id+"/abandon",headers=headers[0],json={"account_id":ids[0],"revision":1}).status_code,200)
        self.assertEqual(listing()["active"],[])

if __name__=="__main__":
    unittest.main()
