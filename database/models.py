from sqlalchemy import String, Integer, Boolean, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from core.db import Base

def utcnow(): return datetime.now(timezone.utc)

class Chain(Base):
    __tablename__="chains"
    id: Mapped[str]=mapped_column(String(32), primary_key=True)
    name: Mapped[str]=mapped_column(String(80))
    chain_id: Mapped[int]=mapped_column(Integer)
    enabled: Mapped[bool]=mapped_column(Boolean, default=True)

class Project(Base):
    __tablename__="projects"
    id: Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    chain: Mapped[str]=mapped_column(String(32), index=True)
    address: Mapped[str]=mapped_column(String(42))
    name: Mapped[str]=mapped_column(String(200), default="Unknown NFT")
    symbol: Mapped[str]=mapped_column(String(40), default="")
    first_seen_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    deploy_tx: Mapped[str]=mapped_column(String(66), default="")
    is_nft: Mapped[bool]=mapped_column(Boolean, default=False)
    status: Mapped[str]=mapped_column(String(30), default="DISCOVERED")
    source: Mapped[str]=mapped_column(String(80), default="contract_creation")
    classification: Mapped[str]=mapped_column(String(20), default="UNKNOWN")
    classification_confidence: Mapped[str]=mapped_column(String(20), default="LOW")
    classification_evidence: Mapped[str]=mapped_column(Text, default="")
    description: Mapped[str]=mapped_column(Text, default="")
    image_url: Mapped[str]=mapped_column(Text, default="")
    x_url: Mapped[str]=mapped_column(Text, default="")
    website_url: Mapped[str]=mapped_column(Text, default="")
    mint_url: Mapped[str]=mapped_column(Text, default="")
    __table_args__=(UniqueConstraint("chain","address",name="uq_project_chain_address"),)

class MintStage(Base):
    __tablename__="mint_stages"
    id: Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), index=True)
    phase: Mapped[str]=mapped_column(String(30), default="UNKNOWN")
    start_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    end_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    price: Mapped[str]=mapped_column(String(80), default="")
    supply: Mapped[str]=mapped_column(String(80), default="")
    status: Mapped[str]=mapped_column(String(30), default="UNKNOWN")
    confidence: Mapped[str]=mapped_column(String(20), default="LOW")
    source: Mapped[str]=mapped_column(String(300), default="")
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    project = relationship("Project")

class ScheduleHistory(Base):
    __tablename__="schedule_history"
    id: Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    stage_id: Mapped[int]=mapped_column(Integer, index=True)
    old_start: Mapped[str]=mapped_column(Text, default="")
    new_start: Mapped[str]=mapped_column(Text, default="")
    changed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    source: Mapped[str]=mapped_column(String(300), default="")

class ScanCheckpoint(Base):
    __tablename__="scan_checkpoints"
    chain: Mapped[str]=mapped_column(String(32), primary_key=True)
    last_block: Mapped[int]=mapped_column(Integer, default=0)
    last_success_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str]=mapped_column(Text, default="")

class ScanRun(Base):
    __tablename__="scan_runs"
    id: Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    chain: Mapped[str]=mapped_column(String(32))
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    from_block: Mapped[int]=mapped_column(Integer, default=0)
    to_block: Mapped[int]=mapped_column(Integer, default=0)
    found: Mapped[int]=mapped_column(Integer, default=0)
    error: Mapped[str]=mapped_column(Text, default="")
