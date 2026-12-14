from web3 import Web3
from web3.exceptions import Web3Exception

class ChainRPC:
    def __init__(self, slug, cfg):
        self.slug, self.cfg = slug, cfg
        self.w3 = Web3(Web3.HTTPProvider(cfg["rpc"], request_kwargs={"timeout":25})) if cfg["rpc"] else None

    def connect(self):
        if not self.w3: raise RuntimeError(f"Missing RPC URL for {self.slug}")
        if not self.w3.is_connected(): raise RuntimeError(f"RPC connection failed: {self.slug}")
        actual = self.w3.eth.chain_id
        if actual != self.cfg["chain_id"]:
            raise RuntimeError(f"{self.slug}: configured chain_id={self.cfg['chain_id']} but RPC reports {actual}")
        return self.w3

    def get_block(self, number):
        return self.w3.eth.get_block(number, full_transactions=True)

    def supports_trace(self):
        return False  # provider-specific trace APIs must be added explicitly
