from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import DATABASE_URL
import os

os.makedirs("data", exist_ok=True)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase): pass

def init_db():
    from database.models import Chain, Project, MintStage, ScheduleHistory, ScanCheckpoint, ScanRun
    Base.metadata.create_all(bind=engine)
    from database.migrations import migrate_v2
    migrate_v2()
