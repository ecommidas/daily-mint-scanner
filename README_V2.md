# NFT Mint Radar V2 (test branch)

V2 test branch: `feature/project-discovery-v2`

## What is included in this V2 foundation
- Evidence-based contract classification: ERC-721, ERC-1155, NON_NFT heuristic, or UNKNOWN.
- Classification confidence and evidence shown in the dashboard.
- Telegram discovery messages label confirmed NFT interfaces separately from unverified contracts.
- Additive database migration; existing project, mint-stage, scan-run, and checkpoint rows are preserved.
- Mint Today uses the Asia/Ho_Chi_Minh local-day interval, sorted by mint time. A late-discovered stage remains in the daily list if its scheduled time is today.
- V2 limitations and confidence policy are documented in [V2_SCOPE.md](V2_SCOPE.md).

## Test on Windows without replacing V1
1. Back up your existing local database before testing:
   `copy data\nft_mint_radar.db data\nft_mint_radar.v1-backup.db`
2. Fetch the test branch in a separate folder:
   `git clone --branch feature/project-discovery-v2 https://github.com/ecommidas/daily-mint-scanner.git mint-radar-v2`
3. Enter the new folder and create the virtual environment:
   `py -3.12 -m venv .venv`
   `.venv\Scripts\Activate.ps1`
   `pip install -r requirements.txt`
4. Copy your existing `.env` into this new folder. Do not paste RPC keys into GitHub.
5. Start:
   `python app.py`

Use a separate working directory and preferably a copy of the SQLite database for the first test. V2 does not need to touch the V1 folder.

## Not yet complete
This branch is a first V2 implementation slice, not a complete global mint calendar:
- The chain scanner still detects top-level CREATE transactions only. Internal CREATE/CREATE2 needs trace support.
- Contract creation does not reveal off-chain launch announcements or mint schedules.
- No launchpad/project announcement adapters have been integrated yet. Mint Today will remain empty unless stages are populated from a trusted source.
- Supply/price and phase details are not inferred when no source provides them.
- The NON_NFT label is a heuristic based on a callable totalSupply getter, not a formal ERC-20 proof.

Do not merge this branch into `main` until local tests and source-adapter coverage are complete.


## Daily Mints interface update
The V2 dashboard now uses a daily mint-calendar layout inspired by NorthBound:
- Choose a mint date, network, and phase.
- Projects are shown as compact cards sorted by local mint time.
- Each card has project name, network, phase, status, time, price, supply, confidence, source, contract, and optional image/X/website/mint links.
- Missing values show TBA; the UI does not fabricate schedule data.
- Existing project discovery and scanner health are available in expandable sections.
- Project metadata columns (description, image URL, X URL, website URL, mint URL) are added through an additive migration.

The interface only displays records already stored in `mint_stages`. The current on-chain scanner does not populate off-chain mint announcements by itself, so the calendar will stay empty until trusted mint-source adapters are connected or stages are entered/imported.
