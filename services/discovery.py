from datetime import datetime, timezone
from sqlalchemy import select
from database.models import Project

ERC721_ABI = [
 {"type":"function","name":"name","stateMutability":"view","inputs":[],"outputs":[{"type":"string"}]},
 {"type":"function","name":"symbol","stateMutability":"view","inputs":[],"outputs":[{"type":"string"}]},
 {"type":"function","name":"totalSupply","stateMutability":"view","inputs":[],"outputs":[{"type":"uint256"}]},
 {"type":"function","name":"supportsInterface","stateMutability":"view","inputs":[{"type":"bytes4","name":"interfaceId"}],"outputs":[{"type":"bool"}]},
]
def safe_call(contract, fn, default=""):
    try: return getattr(contract.functions, fn)().call()
    except Exception: return default

def inspect_contract(w3, address):
    c = w3.eth.contract(address=address, abi=ERC721_ABI)
    name = safe_call(c,"name","Unknown NFT")
    symbol = safe_call(c,"symbol","")
    is721 = False
    try: is721 = c.functions.supportsInterface(bytes.fromhex("80ac58cd")).call()
    except Exception: pass
    is1155 = False
    try: is1155 = c.functions.supportsInterface(bytes.fromhex("d9b67a26")).call()
    except Exception: pass
    return str(name)[:200], str(symbol)[:40], bool(is721 or is1155)

def save_contract(session, chain, address, tx_hash, w3):
    address = w3.to_checksum_address(address)
    existing = session.scalar(select(Project).where(Project.chain==chain, Project.address==address))
    now = datetime.now(timezone.utc)
    if existing:
        existing.last_seen_at = now
        return False, existing
    try: name, symbol, is_nft = inspect_contract(w3,address)
    except Exception: name,symbol,is_nft="Unknown NFT","",False
    p=Project(chain=chain,address=address,name=name,symbol=symbol,is_nft=is_nft,
              deploy_tx=tx_hash,first_seen_at=now,last_seen_at=now)
    session.add(p); session.flush()
    return True,p
