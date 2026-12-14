"""Additive SQLite-compatible V2 migrations. Existing project and schedule rows are preserved."""
from sqlalchemy import inspect, text
from core.db import engine

def migrate_v2():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "projects" not in tables:
        return
    existing = {c["name"] for c in inspector.get_columns("projects")}
    additions = {
        "classification": "VARCHAR(20) NOT NULL DEFAULT 'UNKNOWN'",
        "classification_confidence": "VARCHAR(20) NOT NULL DEFAULT 'LOW'",
        "classification_evidence": "TEXT NOT NULL DEFAULT ''",
        "description": "TEXT NOT NULL DEFAULT ''",
        "image_url": "TEXT NOT NULL DEFAULT ''",
        "x_url": "TEXT NOT NULL DEFAULT ''",
        "website_url": "TEXT NOT NULL DEFAULT ''",
        "mint_url": "TEXT NOT NULL DEFAULT ''",
    }
    with engine.begin() as conn:
        for name, ddl in additions.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE projects ADD COLUMN {name} {ddl}"))
