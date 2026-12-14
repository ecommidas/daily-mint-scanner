from datetime import datetime, timezone
from sqlalchemy import select
from database.models import Project
from services.nft_classifier import classify_contract

def save_contract(session, chain, address, tx_hash, w3):
    address = w3.to_checksum_address(address)
    existing = session.scalar(select(Project).where(Project.chain==chain, Project.address==address))
    now = datetime.now(timezone.utc)
    if existing:
        existing.last_seen_at = now
        return False, existing
    try:
        info = classify_contract(w3, address)
    except Exception as exc:
        info = {"name":"Unknown Contract","symbol":"","classification":"UNKNOWN",
                "confidence":"LOW","evidence":f"classification_error: {str(exc)[:300]}","is_nft":False}
    p = Project(
        chain=chain, address=address, name=info["name"] or "Unknown Contract",
        symbol=info["symbol"], is_nft=info["is_nft"], classification=info["classification"],
        classification_confidence=info["confidence"], classification_evidence=info["evidence"],
        deploy_tx=tx_hash, first_seen_at=now, last_seen_at=now,
        status="DISCOVERED" if info["is_nft"] else "UNVERIFIED",
    )
    session.add(p)
    session.flush()
    return True, p
