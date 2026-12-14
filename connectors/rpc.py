
from web3 import Web3
from web3.exceptions import Web3Exception
from web3.middleware import ExtraDataToPOAMiddleware



class ChainRPC:
    def __init__(self, slug, cfg):
        self.slug = slug.lower()
        self.cfg = cfg

        self.w3 = None

        if cfg.get("rpc"):
            self.w3 = Web3(
                Web3.HTTPProvider(
                    cfg["rpc"],
                    request_kwargs={"timeout": 25}
                )
            )

            # BNB Chain uses PoA-style extraData.
            # Robinhood and other chains are left unchanged for now.
            if self.slug == "bnb":
                self.w3.middleware_onion.inject(
                    ExtraDataToPOAMiddleware,
                    layer=0
                )

    def connect(self):
        if self.w3 is None:
            raise RuntimeError(
                f"Missing RPC URL for {self.slug}"
            )

        if not self.w3.is_connected():
            raise RuntimeError(
                f"RPC connection failed: {self.slug}"
            )

        actual = self.w3.eth.chain_id
        expected = int(self.cfg["chain_id"])

        if actual != expected:
            raise RuntimeError(
                f"{self.slug}: configured chain_id={expected} "
                f"but RPC reports {actual}"
            )

        return self.w3

    def get_block(self, number):
        if self.w3 is None:
            raise RuntimeError(f"RPC not initialized: {self.slug}")

        return self.w3.eth.get_block(
            number,
            full_transactions=True
        )

    def supports_trace(self):
        # Provider-specific trace APIs must be added explicitly.
        return False
