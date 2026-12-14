import html
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
from types import SimpleNamespace

from services.mint_sources import load_external_mints, sync_external_mints

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from sqlalchemy import select

from core.db import SessionLocal
from database.models import Project, MintStage, ScanCheckpoint, ScanRun
from config import TIMEZONE, CHAINS


def as_utc(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def safe_url(value):
    if not value:
        return ""
    parsed = urlparse(value.strip())
    return value.strip() if parsed.scheme in ("http", "https") and parsed.netloc else ""


def esc(value):
    return html.escape(str(value or ""))


def project_card(stage, tz, now):
    project = stage.project
    start = as_utc(stage.start_at)
    local_start = start.astimezone(tz) if start else None
    status = (stage.status or "UNKNOWN").upper()
    confidence = (stage.confidence or "LOW").upper()
    status_labels = {
        "UPCOMING": "UPCOMING", "LIVE": "LIVE NOW", "MINTING": "LIVE NOW",
        "WL_LIVE": "WL LIVE", "PRESALE_LIVE": "PRESALE LIVE",
        "PUBLIC_LIVE": "PUBLIC LIVE", "CANCELLED": "CANCELLED",
        "SOLD_OUT": "SOLD OUT", "STALE": "STALE", "UNKNOWN": "SCHEDULE TBA",
    }
    label = status_labels.get(status, status.replace("_", " "))
    if start and start <= now and status not in ("CANCELLED", "SOLD_OUT", "ENDED"):
        label = "LIVE / STARTED"
    phase = (stage.phase or "TBA").replace("_", " ").title()
    price = stage.price.strip() if stage.price else "TBA"
    supply = stage.supply.strip() if stage.supply else "TBA"
    chain_name = CHAINS.get(project.chain, {}).get("name", project.chain.upper())
    mint_url = safe_url(project.mint_url)
    x_url = safe_url(project.x_url)
    website_url = safe_url(project.website_url)
    image_url = safe_url(project.image_url)
    time_text = local_start.strftime("%H:%M:%S") if local_start else "Time TBA"
    date_text = local_start.strftime("%A, %d %b %Y") if local_start else "Date TBA"
    target_ms = int(start.timestamp() * 1000) if start else 0
    description = esc(project.description)
    address = esc(project.address)
    links = []
    if mint_url:
        links.append(f'<a class="mint-link" href="{esc(mint_url)}" target="_blank" rel="noopener">MINT ↗</a>')
    if x_url:
        links.append(f'<a href="{esc(x_url)}" target="_blank" rel="noopener">X ↗</a>')
    if website_url:
        links.append(f'<a href="{esc(website_url)}" target="_blank" rel="noopener">Website ↗</a>')
    links_html = " ".join(links) if links else '<span class="muted">Links TBA</span>'
    image_html = (
        f'<img class="project-image" src="{esc(image_url)}" alt="" loading="lazy">'
        if image_url else '<div class="project-image placeholder">NFT</div>'
    )
    confidence_class = "high" if confidence in ("HIGH", "CONFIRMED") else "low"
    countdown_html = (
        f'<div class="countdown" data-target="{target_ms}"><span class="countdown-value">--d --h --m --s</span><small>TIME UNTIL MINT</small></div>'
        if start else '<div class="countdown no-time"><span class="countdown-value">TBA</span><small>COUNTDOWN UNAVAILABLE</small></div>'
    )
    card_html = f"""
    <style>
      *{{box-sizing:border-box}} body{{margin:0;font-family:Arial,sans-serif;color:var(--text-color,#f5f5f5);background:transparent}}
      .mint-card{{border:1px solid rgba(128,128,128,.28);border-radius:16px;padding:16px;margin:3px 0 15px;background:var(--secondary-background-color,#20242b);min-height:350px}}
      .card-top{{display:flex;gap:13px;align-items:flex-start}}
      .project-image{{width:72px;height:72px;object-fit:cover;border-radius:12px;flex-shrink:0;background:rgba(128,128,128,.13)}}
      .placeholder{{display:flex;align-items:center;justify-content:center;font-weight:800;opacity:.45}}
      .project-heading{{min-width:0;flex:1}}
      .project-title{{font-size:17px;font-weight:750;line-height:1.25;overflow-wrap:anywhere}}
      .project-subtitle{{font-size:12px;opacity:.68;margin-top:5px}}
      .status-row{{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}}
      .status-pill,.confidence-pill{{font-size:10px;font-weight:750;padding:4px 7px;border-radius:6px;background:rgba(128,128,128,.16)}}
      .confidence-pill.high{{background:rgba(22,163,74,.13);color:#16a34a}}
      .confidence-pill.low{{background:rgba(217,119,6,.13);color:#d97706}}
      .mint-time{{text-align:right;white-space:nowrap}} .mint-time strong{{display:block;font-size:22px;letter-spacing:-.5px}}
      .mint-time span{{font-size:10px;opacity:.65}}
      .countdown{{margin:15px 0 12px;padding:12px 14px;border-radius:11px;background:rgba(22,163,74,.09);border:1px solid rgba(22,163,74,.2);text-align:center}}
      .countdown-value{{display:block;font-size:25px;font-weight:800;letter-spacing:1px;font-variant-numeric:tabular-nums;color:#22c55e}}
      .countdown small{{display:block;font-size:9px;letter-spacing:1.5px;opacity:.65;margin-top:4px;font-weight:700}}
      .countdown.live{{background:rgba(22,163,74,.15)}} .countdown.live .countdown-value{{color:#22c55e}}
      .countdown.no-time .countdown-value{{color:inherit}}
      .card-description{{font-size:12px;opacity:.78;margin:10px 0;min-height:28px;line-height:1.45}}
      .project-stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:10px 0;border-top:1px solid rgba(128,128,128,.18);border-bottom:1px solid rgba(128,128,128,.18)}}
      .project-stats span{{display:block;font-size:9px;letter-spacing:.7px;opacity:.6}}
      .project-stats strong{{display:block;font-size:12px;margin-top:4px;overflow-wrap:anywhere}}
      .card-bottom{{display:flex;justify-content:space-between;gap:10px;align-items:center;margin-top:11px}}
      .contract{{font-family:monospace;font-size:10px;opacity:.65;overflow:hidden;text-overflow:ellipsis}}
      .project-links{{display:flex;gap:10px;white-space:nowrap;font-size:11px;font-weight:700}}
      .project-links a{{text-decoration:none;color:inherit}} .project-links .mint-link{{color:#16a34a}}
      .muted{{opacity:.55}} .source-line{{font-size:9px;opacity:.48;margin-top:9px}}
      @media(max-width:560px){{.project-stats{{grid-template-columns:repeat(2,minmax(0,1fr))}}.mint-time strong{{font-size:18px}}.project-image{{width:56px;height:56px}}.countdown-value{{font-size:21px}}}}
    </style>
    <div class="mint-card">
      <div class="card-top">
        {image_html}
        <div class="project-heading">
          <div class="project-title">{esc(project.name or "Unknown project")}</div>
          <div class="project-subtitle">{esc(chain_name)} · {esc(phase)}</div>
          <div class="status-row"><span class="status-pill">{esc(label)}</span>
          <span class="confidence-pill {confidence_class}">{esc(confidence)} confidence</span></div>
        </div>
        <div class="mint-time"><strong>{esc(time_text)}</strong><span>{esc(date_text)} · GMT+7</span></div>
      </div>
      {countdown_html}
      <div class="card-description">{description if description else '<span class="muted">No project description yet.</span>'}</div>
      <div class="project-stats">
        <div><span>PRICE</span><strong>{esc(price)}</strong></div>
        <div><span>SUPPLY</span><strong>{esc(supply)}</strong></div>
        <div><span>PHASE</span><strong>{esc(phase)}</strong></div>
        <div><span>NETWORK</span><strong>{esc(chain_name)}</strong></div>
      </div>
      <div class="card-bottom">
        <span class="contract" title="{address}">{address[:10] + "…" + address[-6:] if len(address) > 20 else address}</span>
        <div class="project-links">{links_html}</div>
      </div>
      <div class="source-line">Source: {esc(stage.source or "Not provided")} · {esc(confidence)} · NFT type: {esc(project.classification or "UNKNOWN")}</div>
    </div>
    <script>
      (() => {{
        const node = document.querySelector('.countdown[data-target]');
        if (!node) return;
        const target = Number(node.dataset.target);
        const value = node.querySelector('.countdown-value');
        const pad = n => String(n).padStart(2, '0');
        const tick = () => {{
          const diff = target - Date.now();
          if (diff <= 0) {{
            const elapsed = Math.abs(diff);
            const days = Math.floor(elapsed / 86400000);
            const hours = Math.floor((elapsed % 86400000) / 3600000);
            const mins = Math.floor((elapsed % 3600000) / 60000);
            const secs = Math.floor((elapsed % 60000) / 1000);
            value.textContent = 'LIVE NOW · +' + days + 'd ' + pad(hours) + ':' + pad(mins) + ':' + pad(secs);
            node.querySelector('small').textContent = 'MINT HAS STARTED';
            node.classList.add('live');
            return;
          }}
          const days = Math.floor(diff / 86400000);
          const hours = Math.floor((diff % 86400000) / 3600000);
          const mins = Math.floor((diff % 3600000) / 60000);
          const secs = Math.floor((diff % 60000) / 1000);
          value.textContent = days + 'd ' + pad(hours) + ':' + pad(mins) + ':' + pad(secs);
        }};
        tick();
        setInterval(tick, 1000);
      }})();
    </script>
    """
    components.html(card_html, height=390, scrolling=False)

def run_dashboard():
    st.set_page_config(page_title="NFT Mint Radar", page_icon="🛰️", layout="wide")
    st.markdown(
        """
        <style>
        .block-container{max-width:1440px;padding-top:1.8rem;padding-bottom:3rem}
        .hero{padding:8px 0 18px;border-bottom:1px solid rgba(128,128,128,.22);margin-bottom:18px}
        .hero-kicker{font-size:11px;letter-spacing:2px;font-weight:700;opacity:.65}
        .hero-title{font-size:34px;font-weight:800;letter-spacing:-1px;margin:5px 0}
        .hero-sub{font-size:14px;opacity:.68}
        
        </style>
        <div class="hero">
          <div class="hero-kicker">MULTI-CHAIN NFT MINT CALENDAR</div>
          <div class="hero-title">Mint Calendar</div>
          <div class="hero-sub">Upcoming NFT drops, mint times, prices and project links — all in one place.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tz = ZoneInfo(TIMEZONE)
    now = datetime.now(timezone.utc)
    today = now.astimezone(tz).date()

    with SessionLocal() as s:
        projects = s.scalars(select(Project).order_by(Project.first_seen_at.desc())).all()
        stages = s.scalars(select(MintStage)).all()
        external_data = load_external_mints()
        external_stages = []
        for item in external_data.get("mints", []):
            try:
                start_at = datetime.fromisoformat(item["start_at"]) if item.get("start_at") else None
            except (TypeError, ValueError):
                start_at = None
            source_names = ", ".join(x.get("name", "") for x in item.get("sources", [])) or item.get("source", "External")
            external_project = SimpleNamespace(
                name=item.get("name", "Unknown project"), chain=item.get("chain", "unknown"),
                address="", description="", image_url="", x_url="",
                website_url=item.get("source_url", ""), mint_url="",
                classification="EXTERNAL LISTING",
                description=("Schedule conflict. Reported times: " + ", ".join(item.get("reported_times", []))) if item.get("schedule_conflict") else "",
            )
            external_stages.append(SimpleNamespace(
                project=external_project, project_id="external:" + item.get("name", "") + ":" + item.get("chain", ""),
                start_at=start_at, mint_date=item.get("mint_date"), phase=item.get("phase", "UNKNOWN"), price=item.get("price", ""),
                supply=item.get("supply", ""), status=item.get("status", "UNKNOWN"),
                confidence=item.get("confidence", "LOW"), source=source_names,
            ))
        checkpoints = s.scalars(select(ScanCheckpoint)).all()
        runs = s.scalars(select(ScanRun).order_by(ScanRun.started_at.desc()).limit(20)).all()

        date_col, chain_col, phase_col = st.columns([1.1, 1, 1])
        selected_date = date_col.date_input("Mint date", value=today, format="DD/MM/YYYY")
        chains = ["All networks"] + sorted({x.project.chain for x in list(stages) + external_stages if x.project})
        selected_chain = chain_col.selectbox("Network", chains)
        phases = ["All phases"] + sorted({(x.phase or "UNKNOWN").upper() for x in list(stages) + external_stages})
        selected_phase = phase_col.selectbox("Mint phase", phases)

        selected_stages = []
        for stage in list(stages) + external_stages:
            start = as_utc(stage.start_at)
            if start:
                if start.astimezone(tz).date() != selected_date:
                    continue
            elif getattr(stage, "mint_date", None) != selected_date.isoformat():
                continue
            if selected_chain != "All networks" and stage.project.chain != selected_chain:
                continue
            if selected_phase != "All phases" and (stage.phase or "UNKNOWN").upper() != selected_phase:
                continue
            selected_stages.append(stage)
        selected_stages.sort(key=lambda x: as_utc(x.start_at) or datetime.max.replace(tzinfo=timezone.utc))

        confirmed = sum(1 for p in projects if p.is_nft)
        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Projects listed", len({x.project_id for x in selected_stages}))
        k2.metric("Mint phases", len(selected_stages))
        k3.metric("NFT interfaces confirmed", confirmed)
        k4.metric("Networks monitored", sum(bool(v.get("rpc")) for v in CHAINS.values()))

        st.markdown(f"### {selected_date.strftime('%A, %d %B %Y')}")
        st.caption(f"Times shown in {TIMEZONE} (GMT+7). Cards combine on-chain records and external calendars, sorted by the nearest mint first.")
        if st.button("Refresh external sources now"):
            with st.spinner("Fetching Northbound, Alphabot and Tessera calendars..."):
                sync_external_mints()
            st.rerun()
        source_health = external_data.get("health", {})
        health_cols = st.columns(3)
        for col, source_name in zip(health_cols, ["Northbound", "Alphabot", "Tessera"]):
            item = source_health.get(source_name, {})
            label = f"{source_name}: {item.get('count', 0)} listings" if item.get("ok") else f"{source_name}: unavailable"
            col.caption(label)
            if item.get("note"):
                col.caption(item["note"])
        if external_data.get("updated_at"):
            st.caption(f"External calendars last refreshed: {external_data['updated_at']} (UTC).")
        if selected_stages:
            for index in range(0, len(selected_stages), 2):
                cols = st.columns(2)
                for col, stage in zip(cols, selected_stages[index:index+2]):
                    with col:
                        project_card(stage, tz, now)
        else:
            st.info("No mint schedule has been recorded for this date yet. Projects with unknown dates are not assigned an invented mint time.")

        with st.expander("Project database and discovery evidence"):
            if projects:
                rows = [{
                    "Project": p.name, "Network": p.chain.upper(), "Contract": p.address,
                    "NFT type": p.classification, "Confidence": p.classification_confidence,
                    "First detected": p.first_seen_at, "Status": p.status,
                } for p in projects]
                st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
            else:
                st.info("No contracts discovered yet.")

        with st.expander("Scanner health"):
            st.dataframe(pd.DataFrame([{
                "Network": x.chain.upper(), "Last block": x.last_block,
                "Last success": x.last_success_at, "Last error": x.last_error
            } for x in checkpoints]), width="stretch", hide_index=True)
            st.dataframe(pd.DataFrame([{
                "Network": r.chain, "From": r.from_block, "To": r.to_block,
                "Found": r.found, "Error": r.error, "Started": r.started_at
            } for r in runs]), width="stretch", hide_index=True)


if __name__ == "__main__":
    run_dashboard()
