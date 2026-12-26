"""Disposable database lifecycle test, run directly in its own process.

Tests real application startup without editing release files or contacting production.
The parent ignores DATABASE_URL and allocates a temporary SQLite file or a fresh
schema in the fixed loopback CI PostgreSQL service.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema

PG = "postgresql://prayer_test:prayer_test@127.0.0.1:55432/prayer_test"
PHASES = ("seed", "enable", "reenable", "disable", "cascade")
DAY = "2026-12-25"
RUNS = {101: "00000000-0000-4000-8000-000000000101",
        102: "00000000-0000-4000-8000-000000000102"}


def child(phase):
    # Refuse direct use of a production URL, even if invoked manually.
    url = make_url(os.environ["DATABASE_URL"])
    if os.environ.get("NOVENA_LIFECYCLE_TEST") != "1" or phase not in PHASES:
        raise RuntimeError("Lifecycle worker must be launched by the test parent")
    if url.get_backend_name() == "sqlite":
        root = Path(tempfile.gettempdir()).resolve()
        path = Path(url.database or "").resolve()
        assert path.is_relative_to(root) and path.parent.name.startswith("commune-novena-")
        assert path.name == "lifecycle.db"
    else:
        assert url.set(query={}) == make_url(PG)
        assert re.fullmatch(r"-c search_path=novena_lifecycle_[a-f0-9]{32}", url.query.get("options", ""))
        with create_engine(url).connect() as conn:
            assert conn.scalar(text("select current_schema()")) == url.query["options"].split("=")[1]

    import novena_release
    assert novena_release.NOVENA_RELEASE_AUTHORIZED is True
    assert novena_release.APPROVED_NOVENA_EDITIONS == (("st-joseph-seven-sorrows-joys-raccolta", "raccolta-1910-en-1860-es-v1"), ("holy-spirit-veni-creator", "caswall-1849-gonzalez-1796-v1"), ("sacred-heart-offering", "raccolta-1857-en-1860-es-v1"))
    editions = novena_release.APPROVED_NOVENA_EDITIONS

    def edition_runs(uid):
        return [(RUNS[uid] if i == 0 else f'00000000-0000-4000-8000-{uid:08d}{i:04d}', cid, rev)
                for i, (cid, rev) in enumerate(editions)]
    enabled = phase in ("enable", "reenable")
    # Exercise actual authorized edition on startup; simulate closed gate
    # in isolated subprocesses only, without modifying checked-in files.
    if not enabled:
        novena_release.NOVENA_RELEASE_AUTHORIZED = False
        novena_release.APPROVED_NOVENA_EDITIONS = ()
    assert novena_release.novenas_enabled() == enabled
    from main import app
    from database import engine, SessionLocal
    from models import User, UserState, JournalEntry, PrayerDay, DailyRoutine, PrayerIntention, SavedSaint
    from fastapi.testclient import TestClient
    from auth import create_access_token

    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/auth/novenas").status_code == (401 if enabled else 404)
        has_table = inspect(engine).has_table("novena_runs")
        assert has_table == (phase != "seed")
        if phase == "seed":
            assert "novena_models" not in sys.modules
            with SessionLocal() as db:
                for uid in RUNS:
                    db.add(User(id=uid, first_name="TEST", email=f"fixture-{uid}@example.invalid", hashed_password="TEST"))
                db.flush()
                for uid in RUNS:
                    db.add_all([
                        UserState(user_id=uid, data={"language": "es", "theme_mode": "violet"}),
                        JournalEntry(user_id=uid, date=DAY, text="TEST JOURNAL"),
                        PrayerDay(user_id=uid, date=DAY),
                        DailyRoutine(user_id=uid, revision=3, practices=[]),
                        PrayerIntention(user_id=uid, id=RUNS[uid], text="TEST INTENTION", answered=False, revision=2),
                        SavedSaint(user_id=uid, record_type="identity", record_id="TEST", patron=False, favorite=True),
                    ])
                db.commit()
            return

        def check_existing(ids):
            with SessionLocal() as db:
                assert set(db.scalars(select(User.id))) == set(ids)
                for uid in ids:
                    assert db.get(User, uid).first_name == "TEST"
                    assert db.get(UserState, uid).data == {"language": "es", "theme_mode": "violet"}
                    assert db.query(JournalEntry).filter_by(user_id=uid).one().text == "TEST JOURNAL"
                    assert db.get(PrayerDay, (uid, DAY)) is not None
                    assert db.get(DailyRoutine, uid).revision == 3
                    assert db.get(PrayerIntention, (uid, RUNS[uid])).text == "TEST INTENTION"
                    assert db.get(SavedSaint, (uid, "identity", "TEST")).favorite is True

        check_existing(RUNS)
        if phase == "enable":
            from datetime import datetime, timezone
            today = datetime.now(timezone.utc).date().isoformat()
            for uid in RUNS:
                headers = {"Authorization": "Bearer " + create_access_token({"sub": str(uid)})}
                for rid, catalog_id, catalog_revision in edition_runs(uid):
                    response = client.post("/auth/novenas", headers=headers, json={
                        "account_id": str(uid), "id": rid, "catalog_id": catalog_id,
                        "catalog_revision": catalog_revision, "date": today})
                    assert response.status_code == 200, response.text
                    response = client.put(f"/auth/novenas/{rid}/completion", headers=headers, json={
                        "account_id": str(uid), "date": today, "day": 1, "revision": 0})
                    assert response.status_code == 200, response.text
            # Completion may add a distinct prayer-day entry; existing records still intact.
            check_existing(RUNS)
        elif phase == "reenable":
            for uid in RUNS:
                headers = {"Authorization": "Bearer " + create_access_token({"sub": str(uid)})}
                response = client.get("/auth/novenas", headers=headers)
                assert response.status_code == 200, response.text
                rows = response.json()["active"]
                assert {(r["id"],r["catalogId"],r["catalogRevision"]) for r in rows} == set(edition_runs(uid))
                assert all(len(r["completedDates"]) == 1 and r["revision"] == 1 for r in rows)
        else:
            assert "novena_models" not in sys.modules
            with engine.connect() as conn:
                rows = conn.execute(text("SELECT user_id, id, revision FROM novena_runs")).all()
                assert set(rows) == {(uid, rid, 1) for uid in RUNS for rid, _, _ in edition_runs(uid)}
            if phase == "cascade":
                # A database-level test, not a product account-deletion endpoint.
                # SQLite requires explicit FK enforcement per connection.
                with engine.connect() as conn:
                    if engine.dialect.name == "sqlite":
                        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
                        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
                        conn.commit()
                    with conn.begin():
                        conn.execute(text("DELETE FROM users WHERE id=:uid"), {"uid": 101})
                        rows = conn.execute(text("SELECT user_id, id, revision FROM novena_runs")).all()
                        assert set(rows) == {(102, rid, 1) for rid, _, _ in edition_runs(102)}
                check_existing([102])
    engine.dispose()


def execute(url):
    env = {**os.environ, "DATABASE_URL": url, "JWT_SECRET": "test-only-novena-lifecycle-secret",
           "NOVENA_LIFECYCLE_TEST": "1", "SAINTS_FEASTS_ENABLED": "0"}
    for phase in PHASES:
        subprocess.run([sys.executable, __file__, phase], env=env, check=True, timeout=60)
        print("Novena lifecycle passed:", phase, flush=True)


def main():
    if os.environ.get("PRAYER_TEST_POSTGRES") == "1":
        schema = "novena_lifecycle_" + uuid4().hex
        admin = create_engine(PG)
        with admin.begin() as conn:
            conn.execute(CreateSchema(schema))
        try:
            url = make_url(PG).set(query={"options": "-c search_path=" + schema})
            execute(url.render_as_string(hide_password=False))
        finally:
            with admin.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))
            admin.dispose()
    else:
        with tempfile.TemporaryDirectory(prefix="commune-novena-") as directory:
            execute("sqlite:///" + str(Path(directory) / "lifecycle.db"))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        child(sys.argv[1])
    else:
        main()
