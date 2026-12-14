from datetime import datetime, timezone
from sqlalchemy import select
from core.db import SessionLocal
from database.models import Chain, ScanCheckpoint, ScanRun
from connectors.rpc import ChainRPC
from services.discovery import save_contract
from services.telegram import send_message
from config import CHAINS, SCAN_BLOCK_BATCH, MAX_BLOCKS_PER_RUN

def scan_chain(slug,cfg):
    rpc=ChainRPC(slug,cfg); w3=rpc.connect()
    with SessionLocal() as s:
        cp=s.get(ScanCheckpoint,slug)
        if not cp:
            cp=ScanCheckpoint(chain=slug,last_block=max(0,w3.eth.block_number-1))
            s.add(cp); s.commit()
        latest=w3.eth.block_number
        start=cp.last_block+1
        if start>latest: return
        end=min(latest,start+MAX_BLOCKS_PER_RUN-1)
        run=ScanRun(chain=slug,from_block=start,to_block=end); s.add(run); s.commit()
        found=0
        try:
            for batch_start in range(start,end+1,SCAN_BLOCK_BATCH):
                batch_end=min(end,batch_start+SCAN_BLOCK_BATCH-1)
                for bn in range(batch_start,batch_end+1):
                    block=rpc.get_block(bn)
                    for tx in block.transactions:
                        # Top-level CREATE only. Internal CREATE/CREATE2 requires trace API.
                        if tx.get("to") is None:
                            receipt=w3.eth.get_transaction_receipt(tx["hash"])
                            addr=receipt.get("contractAddress")
                            if addr:
                                is_new,p=save_contract(s,slug,addr,tx["hash"].hex(),w3)
                                if is_new:
                                    found+=1
                                    send_message(
                                      f"🆕 NFT Mint Radar | {cfg['name']}\\n"
                                      f"{p.name} ({p.symbol})\\nContract: {p.address}\\n"
                                      f"Deploy TX: {tx['hash'].hex()}\\n"
                                      f"NFT interface: {'Yes' if p.is_nft else 'Unknown/No'}\\n"
                                      f"Mint schedule: Not confirmed by this scanner."
                                    )
                s.commit()
                cp.last_block=batch_end; cp.last_success_at=datetime.now(timezone.utc); cp.last_error=""
                s.commit()
            run.found=found; run.finished_at=datetime.now(timezone.utc); s.commit()
        except Exception as e:
            s.rollback()
            cp=s.get(ScanCheckpoint,slug); cp.last_error=str(e)[:2000]
            run=s.get(ScanRun,run.id); run.error=str(e)[:2000]; run.finished_at=datetime.now(timezone.utc)
            s.commit()
            raise

def run_once():
    for slug,cfg in CHAINS.items():
        if not cfg["rpc"]: continue
        try: scan_chain(slug,cfg)
        except Exception as e: print(f"[{slug}] ERROR: {e}")

