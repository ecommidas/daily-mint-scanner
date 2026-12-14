import streamlit as st
import pandas as pd
from datetime import datetime, timezone, time as dtime
from zoneinfo import ZoneInfo
from sqlalchemy import select
from core.db import init_db, SessionLocal
from database.models import Project, MintStage, ScanCheckpoint, ScanRun
from config import TIMEZONE, CHAINS

def run_dashboard():
    st.set_page_config(page_title="NFT Mint Radar",layout="wide")
    init_db()
    st.title("NFT Mint Radar — V1")
    st.caption("On-chain contract discovery across configured EVM networks. Discovery does not equal a confirmed mint schedule.")
    with SessionLocal() as s:
        projects=s.scalars(select(Project).order_by(Project.first_seen_at.desc())).all()
        checkpoints=s.scalars(select(ScanCheckpoint)).all()
        runs=s.scalars(select(ScanRun).order_by(ScanRun.started_at.desc()).limit(20)).all()
        tz=ZoneInfo(TIMEZONE)
        today=datetime.now(tz).date()
        stages=s.scalars(select(MintStage)).all()
        today_stages=[x for x in stages if x.start_at and x.start_at.replace(tzinfo=timezone.utc).astimezone(tz).date()==today]
        a,b,c=st.columns(3)
        a.metric("Projects discovered",len(projects))
        b.metric("Mint stages scheduled today",len(today_stages))
        c.metric("Chains configured",sum(bool(v["rpc"]) for v in CHAINS.values()))
        st.subheader("Projects discovered")
        if projects:
            rows=[]
            for p in projects:
                rows.append({"Project":p.name,"Symbol":p.symbol,"Network":p.chain.upper(),
                 "Contract":p.address,"NFT interface": "Yes" if p.is_nft else "Unverified",
                 "First detected":p.first_seen_at,"Status":p.status})
            st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        else: st.info("No projects discovered yet. Add RPC URLs to .env and start the worker.")
        st.subheader("Mint schedules today (GMT+7)")
        if today_stages:
            rows=[]
            for x in today_stages:
                p=x.project
                rows.append({"Project":p.name,"Network":p.chain.upper(),"Contract":p.address,
                 "Mint time":x.start_at.replace(tzinfo=timezone.utc).astimezone(tz).strftime("%H:%M:%S"),
                 "Phase":x.phase,"Price":x.price or "Unknown","Supply":x.supply or "Unknown",
                 "Confidence":x.confidence,"Source":x.source})
            st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        else: st.info("No mint schedules have been confirmed/entered for today. V1's chain scanner cannot infer every project's off-chain announcement.")
        st.subheader("Chain scanner health")
        st.dataframe(pd.DataFrame([{"Network":x.chain.upper(),"Last block":x.last_block,
          "Last success":x.last_success_at,"Last error":x.last_error} for x in checkpoints]),use_container_width=True,hide_index=True)
        with st.expander("Recent scan runs"):
            st.dataframe(pd.DataFrame([{"Network":r.chain,"From":r.from_block,"To":r.to_block,
              "Found":r.found,"Error":r.error,"Started":r.started_at} for r in runs]),use_container_width=True,hide_index=True)

if __name__=="__main__": run_dashboard()
