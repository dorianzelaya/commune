"""Add independent favorite membership without rewriting existing selections."""
from sqlalchemy import inspect, text

def ensure_saved_saint_favorite(engine):
    with engine.begin() as conn:
        columns = {column["name"] for column in inspect(conn).get_columns("saved_saints")}
        if "favorite" in columns:
            return
        if conn.dialect.name == "postgresql":
            conn.execute(text("ALTER TABLE saved_saints ADD COLUMN IF NOT EXISTS favorite BOOLEAN"))
        elif conn.dialect.name == "sqlite":
            conn.execute(text("ALTER TABLE saved_saints ADD COLUMN favorite BOOLEAN"))
        else:
            raise RuntimeError("Unsupported saved saints database")
