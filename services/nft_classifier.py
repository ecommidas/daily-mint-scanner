"""Conservative on-chain contract classification for NFT Mint Radar V2."""
from web3 import Web3

ERC721_ID = "0x80ac58cd"
ERC1155_ID = "0xd9b67a26"

def _call_bool(w3, address, interface_id):
    try:
        data = "0x01ffc9a7" + interface_id[2:].lower().ljust(64, "0")
        raw = w3.eth.call({"to": address, "data": data})
        return len(raw) >= 32 and int.from_bytes(raw[-32:], "big") == 1
    except Exception:
        return False

def _call_string(w3, address, signature):
    selector = Web3.keccak(text=signature)[:4]
    try:
        raw = w3.eth.call({"to": address, "data": "0x" + selector.hex()})
        if not raw:
            return ""
        if len(raw) >= 64:
            offset = int.from_bytes(raw[:32], "big")
            if offset + 32 <= len(raw):
                size = int.from_bytes(raw[offset:offset+32], "big")
                if 0 < size <= 512 and offset + 32 + size <= len(raw):
                    return raw[offset+32:offset+32+size].decode("utf-8", "replace").strip("\x00")[:200]
        return raw[:32].rstrip(b"\x00").decode("utf-8", "replace")[:200]
    except Exception:
        return ""

def classify_contract(w3, address):
    is721 = _call_bool(w3, address, ERC721_ID)
    is1155 = _call_bool(w3, address, ERC1155_ID)
    name = _call_string(w3, address, "name()")
    symbol = _call_string(w3, address, "symbol()")
    if is721:
        kind, confidence, evidence = "ERC721", "HIGH", "ERC165 supportsInterface(0x80ac58cd)"
    elif is1155:
        kind, confidence, evidence = "ERC1155", "HIGH", "ERC165 supportsInterface(0xd9b67a26)"
    else:
        total_supply = False
        try:
            selector = Web3.keccak(text="totalSupply()")[:4]
            raw = w3.eth.call({"to": address, "data": "0x" + selector.hex()})
            total_supply = len(raw) >= 32
        except Exception:
            pass
        kind = "NON_NFT" if total_supply else "UNKNOWN"
        confidence = "MEDIUM" if total_supply else "LOW"
        evidence = "totalSupply() callable; no NFT interface" if total_supply else "No confirmed ERC721/ERC1155 interface"
    return {
        "name": name or ("Unknown NFT" if kind in ("ERC721", "ERC1155") else "Unknown Contract"),
        "symbol": symbol, "classification": kind, "confidence": confidence,
        "evidence": evidence, "is_nft": kind in ("ERC721", "ERC1155"),
    }
