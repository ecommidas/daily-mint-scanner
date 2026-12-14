import os
from dotenv import load_dotenv
load_dotenv()

APP_NAME = "NFT Mint Radar"
TIMEZONE = os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/nft_mint_radar.db")
SCAN_INTERVAL_MINUTES = int(os.getenv("SCAN_INTERVAL_MINUTES", "30"))
SCAN_BLOCK_BATCH = int(os.getenv("SCAN_BLOCK_BATCH", "500"))
MAX_BLOCKS_PER_RUN = int(os.getenv("MAX_BLOCKS_PER_RUN", "3000"))
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
CHAINS = {
    "ethereum": {"name":"Ethereum", "chain_id":1, "rpc":os.getenv("ETHEREUM_RPC_URL",""), "explorer":"https://etherscan.io"},
    "bnb": {"name":"BNB Chain", "chain_id":56, "rpc":os.getenv("BNB_RPC_URL",""), "explorer":"https://bscscan.com"},
    "robinhood": {"name":"Robinhood Chain", "chain_id":4663, "rpc":os.getenv("ROBINHOOD_RPC_URL",""), "explorer":"https://explorer robinhood"},
    "hyperevm": {"name":"HyperEVM", "chain_id":999, "rpc":os.getenv("HYPEREVM_RPC_URL",""), "explorer":"https://hyperevmscan.io"},
    "elysium": {
        "name": "Elysium",
        "chain_id": int(os.getenv("ELYSIUM_CHAIN_ID", "99901")),
        "rpc": os.getenv("ELYSIUM_RPC_URL", ""),
        "explorer": ""
        },
    "base": {"name":"Base", "chain_id":8453, "rpc":os.getenv("BASE_RPC_URL",""), "explorer":"https://basescan.org"},
}
