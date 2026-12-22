import unittest
from sqlalchemy import create_engine, text, inspect
from saved_saints_migration import ensure_saved_saint_favorite

class MigrationTest(unittest.TestCase):
    def test_existing_rows(self):
        engine = create_engine("sqlite://")
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE saved_saints (record_id TEXT PRIMARY KEY, patron BOOLEAN NOT NULL)"))
            conn.execute(text("INSERT INTO saved_saints VALUES ('favorite', FALSE), ('patron', TRUE)"))
        ensure_saved_saint_favorite(engine)
        ensure_saved_saint_favorite(engine)
        with engine.connect() as conn:
            self.assertIn("favorite", {col["name"] for col in inspect(conn).get_columns("saved_saints")})
            self.assertEqual([tuple(row) for row in conn.execute(text("SELECT record_id, patron, favorite FROM saved_saints ORDER BY record_id"))], [("favorite",0,None),("patron",1,None)])
        engine.dispose()

if __name__ == "__main__":
    unittest.main()
