"""MintGo.fun radar collector.

Uses a real Chromium page and same-origin fetch because MintGo's realtime view
requires its browser session and client id. This module only reads public mint
calendar data; it never connects a wallet or submits transactions.
"""
from __future__ import annotations

import os
import time
from datetime import date, datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

PAGE_URL = "https://mintgo.fun/"
CHAINS = ("robinhood", "ethereum", "ink", "base", "bsc", "elysium")
CHAIN_MAP = {
    "robinhood": "robinhood", "rh": "robinhood",
    "ethereum": "ethereum", "eth": "ethereum",
    "ink": "ink", "base": "base", "bsc": "bnb", "bnb": "bnb",
    "elysium": "elysium", "ely": "elysium",
}
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

JS_COLLECT = r"""
async (opts) => {
  const { chains, maxPages } = opts;
  const out = { radar: {}, errors: [] };
  const cid = sessionStorage.getItem('mintgo-realtime-client-id');
  if (!cid) throw new Error('MintGo realtime client id was not initialized');
  const jget = async (url) => {
    const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
    const body = await r.text();
    if (!r.ok) throw new Error('HTTP ' + r.status + ': ' + body.slice(0, 180));
    return JSON.parse(body);
  };
  for (const chain of chains) {
    let cursor = null;
    const items = [];
    let meta = null;
    for (let p = 0; p < maxPages; p++) {
      const q = new URLSearchParams({ client: cid, chain, limit: '24' });
      if (cursor) q.set('cursor', cursor);
      let j;
      try {
        j = await jget('/api/view/radar?' + q.toString());
      } catch (e) {
        out.errors.push(chain + ' page ' + p + ': ' + String(e).slice(0, 180));
        break;
      }
      if (!meta) meta = {
        chainName: j.chainName || chain,
        fetchedAt: j.fetchedAt || null,
        updatedAt: j.updatedAt || null
      };
      const batch = j.items || [];
      items.push(...batch);
      const page = j.page || {};
      if (!page.hasMore || !page.nextCursor || batch.length === 0) break;
      cursor = page.nextCursor;
    }
    out.radar[chain] = { meta, items };
  }
  return out;
}
"""


def _first(item: dict, *keys: str, default=None):
    for key in keys:
        value = item.get(key)
        if value not in (None, ""):
            return value
    return default


def _to_datetime(value):
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)):
            # MintGo startAt/endAt are Unix milliseconds.
            stamp = float(value) / (1000 if value > 10_000_000_000 else 1)
            return datetime.fromtimestamp(stamp, tz=timezone.utc)
        text = str(value).strip()
        if text.isdigit():
            stamp = int(text)
            return datetime.fromtimestamp(stamp / (1000 if stamp > 10_000_000_000 else 1), tz=timezone.utc)
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def _link(value):
    if isinstance(value, dict):
        value = value.get("url") or value.get("href")
    if not isinstance(value, str):
        return ""
    value = value.strip()
    return value if value.startswith(("https://", "http://")) else ""


def _normalize(item: dict, chain_key: str, today: date, tz: ZoneInfo):
    name = str(_first(item, "displayName", "name", "projectName", "title", default="")).strip()
    if not name:
        return None
    start = _to_datetime(_first(item, "startAt", "mintStart", "start_at"))
    local_day = start.astimezone(tz).date() if start else today
    chain_raw = str(_first(item, "chain", "network", default=chain_key)).lower()
    chain = CHAIN_MAP.get(chain_raw, CHAIN_MAP.get(chain_key, "unknown"))
    price_eth = _first(item, "priceEth", "mintPriceEth")
    price = "TBA"
    if price_eth is not None:
        try:
            price = "FREE" if float(price_eth) == 0 else f"{price_eth} ETH"
        except (TypeError, ValueError):
            price = str(price_eth)
    supply = _first(item, "supply", "totalSupply", "maxSupply", "total_supply", default="")
    address = str(_first(item, "contractAddress", "contract_address", "address", default=""))
    x_url = _link(_first(item, "xUrl", "twitterUrl", "twitter", "twitter_url"))
    mint_url = _link(_first(item, "mintUrl", "mint_url", "claimUrl", "claim_url"))
    website_url = _link(_first(item, "websiteUrl", "website", "projectUrl", "project_url"))
    opensea_url = _link(_first(item, "openseaUrl", "openSeaUrl"))
    explorer_url = _link(_first(item, "explorerUrl"))
    if not mint_url:
        mint_url = opensea_url
    status = str(_first(item, "status", default="UPCOMING"))
    phase = str(_first(item, "firstStageLabel", "stageLabel", "phase", default="UNKNOWN"))
    if item.get("soldOut"):
        status = "SOLD_OUT"
    return {
        "name": name[:200],
        "chain": chain,
        "mint_date": local_day.isoformat(),
        "start_at": start.isoformat() if start else None,
        "phase": phase.upper(),
        "price": price,
        "supply": str(supply) if supply not in (None, "") else "",
        "address": address,
        "x_url": x_url,
        "mint_url": mint_url,
        "website_url": website_url,
        "image_url": _link(_first(item, "imageUrl", "image", "image_url")),
        "source": "MintGo",
        "source_url": PAGE_URL,
        "confidence": "HIGH" if start else "MEDIUM",
        "status": status,
        "mintgo_chain": chain_key,
        "mintgo_id": str(_first(item, "id", "projectId", "dropId", default="")),
        "max_per_wallet": _first(item, "maxPerWallet"),
        "end_at": (_to_datetime(_first(item, "endAt", "end_at")) or datetime.min.replace(tzinfo=timezone.utc)).isoformat()
            if _first(item, "endAt", "end_at") else None,
        "explorer_url": explorer_url,
    }


def fetch_mintgo(today: date):
    """Return normalized MintGo rows and source health for the selected Vietnam day."""
    from playwright.sync_api import sync_playwright

    tz = ZoneInfo(os.getenv("MINT_RADAR_TIMEZONE", "Asia/Ho_Chi_Minh"))
    max_pages = max(1, min(int(os.getenv("MINTGO_MAX_PAGES", "12")), 30))
    proxy = os.getenv("MINTGO_PROXY", "").strip()
    launch_args = ["--no-sandbox", "--disable-blink-features=AutomationControlled"]
    launch = {"headless": True, "args": launch_args}
    if proxy:
        launch["proxy"] = {"server": proxy}
    rows = []
    errors = []
    counts = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        context = browser.new_context(
            viewport={"width": 1600, "height": 1000},
            locale="en-US",
            timezone_id="Asia/Ho_Chi_Minh",
            user_agent=USER_AGENT,
        )
        page = context.new_page()
        try:
            page.goto(PAGE_URL, timeout=90_000, wait_until="domcontentloaded")
            page.wait_for_function(
                "() => !!sessionStorage.getItem('mintgo-realtime-client-id')",
                timeout=30_000,
            )
            page.wait_for_timeout(2500)
            payload = page.evaluate(JS_COLLECT, {"chains": list(CHAINS), "maxPages": max_pages})
            errors.extend(payload.get("errors") or [])
            for chain_key, block in (payload.get("radar") or {}).items():
                items = block.get("items") or []
                counts[chain_key] = len(items)
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    normalized = _normalize(item, chain_key, today, tz)
                    if normalized:
                        rows.append(normalized)
        finally:
            browser.close()
    checked_at = datetime.now(timezone.utc).isoformat()
    health = {
        "ok": bool(counts) and not (not rows and errors),
        "count": len(rows),
        "url": PAGE_URL,
        "checked_at": checked_at,
        "note": "; ".join(errors[:8]) if errors else "Fetched all configured MintGo radar chains.",
        "chains": counts,
        "collector": "Playwright Chromium",
    }
    if not counts:
        raise RuntimeError(health["note"] or "MintGo returned no chain data")
    return rows, health
