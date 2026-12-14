import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select
from core.db import SessionLocal
from database.models import Project, MintStage, ScanCheckpoint, ScanRun
from config import TIMEZONE, CHAINS

def as_utc(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

def run_dashboard():
    st.set_page_config(page_title="NFT Mint Radar V2", layout="wide")
    st.title("NFT Mint Radar — V2")
    st.caption("Contract discovery and NFT classification are separate from a confirmed mint schedule.")
    tz = ZoneInfo(TIMEZONE)
    today = datetime.now(tz).date()
    start_local = datetime.combine(today, datetime.min.time(), tzinfo=tz)
    end_local = datetime.combine(today.fromordinal(today.toordinal()+1), datetime.min.time(), tzinfo=tz)
    start_utc, end_utc = start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)

    with SessionLocal() as s:
        projects = s.scalars(select(Project).order_by(Project.first_seen_at.desc())).all()
        checkpoints = s.scalars(select(ScanCheckpoint)).all()
        runs = s.scalars(select(ScanRun).order_by(ScanRun.started_at.desc()).limit(20)).all()
        stages = s.scalars(select(MintStage)).all()
        today_stages = [x for x in stages if x.start_at and start_utc <= as_utc(x.start_at) < end_utc]

        confirmed = sum(1 for p in projects if p.is_nft)
        unverified = sum(1 for p in projects if not p.is_nft)
        a,b,c,d = st.columns(4)
        a.metric("Contracts discovered", len(projects))
        b.metric("NFT interfaces confirmed", confirmed)
        c.metric("Unverified / other", unverified)
        d.metric("Mint stages today", len(today_stages))

        st.subheader("Mint Today — GMT+7")
        if today_stages:
            rows=[]
            for stage in sorted(today_stages, key=lambda x: as_utc(x.start_at)):
                p=stage.project
                rows.append({
                    "Mint time": as_utc(stage.start_at).astimezone(tz).strftime("%H:%M:%S"),
                    "Project": p.name, "Network": p.chain.upper(), "Contract": p.address,
                    "Phase": stage.phase, "Price": stage.price or "Unknown",
                    "Supply": stage.supply or "Unknown", "Status": stage.status,
                    "Confidence": stage.confidence, "Source": stage.source or "Unknown",
                })
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info("No mint schedule records fall within today's Vietnam-time window. Contract deployment alone does not reveal an off-chain mint date.")

        st.subheader("Project discovery")
        if projects:
            rows=[]
            for p in projects:
                rows.append({
                    "Project":p.name, "Symbol":p.symbol, "Network":p.chain.upper(),
                    "Contract":p.address, "Type":p.classification,
                    "Confidence":p.classification_confidence,
                    "Evidence":p.classification_evidence,
                    "First detected":p.first_seen_at, "Status":p.status,
                })
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info("No contracts discovered. Configure RPC URLs in .env.")

        st.subheader("Network scanner health")
        st.dataframe(pd.DataFrame([{
            "Network":x.chain.upper(), "Last block":x.last_block,
            "Last success":x.last_success_at, "Last error":x.last_error
        } for x in checkpoints]), width="stretch", hide_index=True)
        with st.expander("Recent scan runs"):
            st.dataframe(pd.DataFrame([{
                "Network":r.chain, "From":r.from_block, "To":r.to_block,
                "Found":r.found, "Error":r.error, "Started":r.started_at
            } for r in runs]), width="stretch", hide_index=True)

if __name__ == "__main__":
    run_dashboard()
