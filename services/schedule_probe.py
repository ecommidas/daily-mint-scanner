"""
Conservative on-chain probe. Many projects do NOT expose standard sale getters.
This module deliberately labels results LOW confidence and never invents a date.
"""
from datetime import datetime, timezone
from web3 import Web3

# Common public getter signatures; only uint256-returning calls are decoded.
CANDIDATE_TIMESTAMPS = [
    "publicSaleStartTime()", "presaleStartTime()", "whitelistSaleStartTime()",
    "saleStart()", "mintStart()", "startTime()"
]
def probe_timestamps(w3, address):
    found=[]
    for signature in CANDIDATE_TIMESTAMPS:
        selector=Web3.keccak(text=signature)[:4]
        try:
            raw=w3.eth.call({"to":address,"data":"0x"+selector.hex()})
            if len(raw)>=32:
                value=int.from_bytes(raw[-32:],"big")
                # Reject implausible unix values and likely non-timestamp integers.
                if 1_600_000_000 <= value <= 2_200_000_000:
                    found.append({"getter":signature,"timestamp":value,
                                  "utc":datetime.fromtimestamp(value,timezone.utc).isoformat(),
                                  "confidence":"LOW"})
        except Exception: pass
    return found
