"""Additive migration for V2 classification columns; preserves existing rows."""
from sqlalchemy import inspect, text
from core.db import engine

def migrate_v2():
    inspector = inspect(engine)
    if "projects" not in inspector.get_table_names():
        return
    existing = {c["name"] for c in inspector.get_columns("projects")}
    additions = {
        "classification": "VARCHAR(20) NOT NULL DEFAULT 'UNKNOWN'",
        "classification_confidence": "VARCHAR(20) NOT NULL DEFAULT 'LOW'",
        "classification_evidence": "TEXT NOT NULL DEFAULT ''",
    }
    with engine.begin() as conn:
        for name, ddl in additions.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE projects ADD COLUMN {name} {ddl}"))
        conn.execute(text("UPDATE projects SET classification='ERC721' WHERE is_nft=1 AND classification='UNKNOWN'"))
