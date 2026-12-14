# NFT Mint Radar V2 — scope and operating rules

## What V2 changes
- Separates confirmed ERC-721, confirmed ERC-1155, likely fungible/non-NFT, and unknown contracts.
- Does not call every deployed contract an NFT project.
- Preserves all V1 records and adds classification evidence to project records.
- Keeps the six configured networks and the existing 30-minute scan cadence.
- Keeps mint schedule confidence/provenance visible; unknown values remain blank/Unknown.
- Uses Asia/Ho_Chi_Minh for the daily view. A schedule belongs to today when its start time is in the local interval [00:00, next 00:00), including projects discovered after their scheduled time.

## Important coverage limits
The existing scanner sees top-level contract creations only. It does not discover internal CREATE/CREATE2 deployments unless a provider-specific trace API is available. RPC endpoints also cannot reveal off-chain launch announcements by themselves. V2 must not claim complete NFT launch or mint-calendar coverage until dedicated launchpad/project-source adapters are implemented and tested.

## Classification policy
- ERC721 / ERC1155: confirmed only when ERC-165 responds positively to the corresponding interface ID.
- NON_NFT: a common totalSupply() getter exists and neither NFT interface is confirmed. This is a heuristic, not proof of ERC-20.
- UNKNOWN: insufficient evidence. Do not display as a confirmed NFT.
- Metadata such as name/symbol is supporting information, not proof of NFT status.

## Test branch safety
V2 is developed on feature/project-discovery-v2. Do not merge into main until local migration, scanner, dashboard, and six-chain smoke tests pass. Back up data/nft_mint_radar.db before testing.
