"""Best-effort public mint-calendar adapters.

All source timestamps are normalized to UTC. Unknown dates/times are never guessed.
The adapters preserve provenance and report parser failures instead of inventing listings.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, date, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from config import TIMEZONE

from services.mintgo_source import fetch_mintgo


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "external_mints.json"
SOURCES = {
    "northbound": "https://northbound.cc/mints-{date}",
    "alphabot": "https://www.alphabot.app/calendar",
    "tessera": "https://tesserapp.org/daily-mints",
}
CHAIN_ALIASES = {
    "ethereum": "ethereum", "eth": "ethereum", "base": "base",
    "bnb": "bnb", "bnb chain": "bnb", "bsc": "bnb",
    "robinhood": "robinhood", "robinhood chain": "robinhood",
    "hyperevm": "hyperevm", "hyper evm": "hyperevm", "elysium": "elysium",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MintRadar/2.0; +https://github.com/ecommidas/daily-mint-scanner)"}


def _text(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()


def _chain(text):
    low = text.lower()
    for alias, slug in CHAIN_ALIASES.items():
        if alias in low:
            return slug
    return "unknown"


def _parse_price(text):
    m = re.search(r"(Free|0(?:\.0+)?\s*[A-Z]{2,8}|[0-9]+(?:\.[0-9]+)?\s*[A-Z]{2,8})", text, re.I)
    return m.group(1).strip() if m else ""


def _parse_supply(text):
    m = re.search(r"([0-9][0-9,]*)\s*(?:supply|items|nfts)", text, re.I)
    return m.group(1).replace(",", "") if m else ""


def _parse_time(text, day, source_tz):
    m = re.search(r"(?<![0-9])([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?\s*(CET|CEST|UTC|GMT)?", text, re.I)
    if not m:
        return None
    hh, mm, ss, zone = m.groups()
    zone = (zone or "").upper()
    if zone == "UTC" or zone == "GMT":
        tz = timezone.utc
    elif zone == "CEST":
        tz = ZoneInfo("Europe/Paris")
    elif zone == "CET":
        tz = ZoneInfo("Europe/Paris")
    else:
        tz = source_tz
    return datetime.combine(day, time(int(hh), int(mm), int(ss or 0), tzinfo=tz)).astimezone(timezone.utc)


def _day_from_heading(text, fallback):
    m = re.search(r"(?:Mints? for|Daily Mints?)[^A-Za-z]*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)?[,]?\s*([A-Za-z]{3,9})\s+(\d{1,2})", text, re.I)
    if not m:
        return fallback
    try:
        return date(fallback.year, datetime.strptime(m.group(1), "%b").month, int(m.group(2)))
    except ValueError:
        try:
            return date(fallback.year, datetime.strptime(m.group(1), "%B").month, int(m.group(2)))
        except ValueError:
            return fallback


def _record(name, source, url, body, day, source_tz):
    body = re.sub(r"\s+", " ", body).strip()
    start = _parse_time(body, day, source_tz)
    chain = _chain(body)
    return {
        "name": name[:200], "chain": chain, "mint_date": day.isoformat(), "start_at": start.isoformat() if start else None,
        "phase": "UNKNOWN", "price": _parse_price(body), "supply": _parse_supply(body),
        "address": "", "x_url": "", "mint_url": "", "website_url": "", "image_url": "",
        "source": source, "source_url": url, "confidence": "MEDIUM" if start else "LOW",
        "status": "UPCOMING" if start else "SCHEDULE TBA",
    }


def _extract_tessera(soup, url, today):
    text = _text(soup)
    day = _day_from_heading(text, today)
    rows, seen = [], set()
    # Tessera publishes each drop as a repeated card; use DOM nodes containing both a
    # chain and supply phrase, then walk upward to a compact card-sized ancestor.
    for node in soup.find_all(string=re.compile(r"supply", re.I)):
        parent = node.parent
        for _ in range(5):
            if not parent:
                break
            body = _text(parent)
            if len(body) > 35 and len(body) < 1400 and re.search(r"\b(?:Robinhood|Ethereum|Base|BNB|HyperEVM)\b", body, re.I):
                def valid_name(value):
                    value = re.sub(r"\s+", " ", value or "").strip()
                    if not value or len(value) > 90:
                        return False
                    if re.search(r"\b(?:supply|upcoming|mint|robinhood|ethereum|base|bnb|hyperevm|elysium|free|price|wl|presale|public)\b", value, re.I):
                        return False
                    if re.fullmatch(r"[0-2]?\d:[0-5]\d(?::[0-5]\d)?", value):
                        return False
                    if re.fullmatch(r"[0-9,.]+\s*(?:ETH|BNB|USD|USDC)?", value, re.I):
                        return False
                    return True

                name_node = parent.find(["h2", "h3", "h4"])
                name = _text(name_node) if name_node and valid_name(_text(name_node)) else ""
                if not name:
                    candidates = parent.find_all(["strong", "b"])
                    name = next((_text(x) for x in candidates if valid_name(_text(x))), "")
                if not name:
                    lines = [x.strip() for x in parent.get_text("\n", strip=True).splitlines() if x.strip()]
                    name = next((x for x in lines if valid_name(x)), "")
                key = (name.lower(), body[:120])
                if name and key not in seen:
                    seen.add(key)
                    record = _record(name, "Tessera", url, body, day, ZoneInfo("Europe/Paris"))
                    for link in parent.find_all("a", href=True):
                        href = urljoin(url, link.get("href", ""))
                        low_href = href.lower()
                        if any(domain in low_href for domain in ("twitter.com", "x.com")):
                            record["x_url"] = href
                        elif any(key in low_href for key in ("mint", "launch", "claim")) and not record["mint_url"]:
                            record["mint_url"] = href
                        elif any(domain in low_href for domain in ("etherscan.io", "basescan.org", "bscscan.com", "explorer")):
                            if not record["address"]:
                                record["address"] = link.get_text(" ", strip=True) or href
                        elif not record["website_url"] and href.startswith(("http://", "https://")):
                            record["website_url"] = href
                    image = parent.find("img", src=True)
                    if image:
                        record["image_url"] = urljoin(url, image.get("src", ""))
                    rows.append(record)
                break
            parent = parent.parent
    return rows


def _extract_generic(soup, source, url, today):
    # Read JSON-LD / hydration payloads first. This also supports sites that server-render
    # project objects while progressively enhancing the calendar in JavaScript.
    rows = []
    for script in soup.find_all("script"):
        raw = script.string or script.get_text()
        if not raw or not any(k in raw.lower() for k in ("mint", "supply", "project")):
            continue
        try:
            payload = json.loads(raw)
        except Exception:
            continue
        stack = [payload]
        while stack:
            obj = stack.pop()
            if isinstance(obj, dict):
                name = obj.get("name") or obj.get("projectName") or obj.get("title")
                if isinstance(name, str) and len(name) < 200:
                    blob = json.dumps(obj, ensure_ascii=False)
                    rec = _record(name, source, url, blob, today, timezone.utc)
                    rec["price"] = str(obj.get("price") or rec["price"] or "")
                    rec["supply"] = str(obj.get("supply") or obj.get("totalSupply") or rec["supply"] or "")
                    rec["address"] = str(obj.get("contractAddress") or obj.get("contract_address") or obj.get("address") or "")
                    socials = obj.get("socials", {})
                    rec["x_url"] = str(obj.get("twitterUrl") or obj.get("twitter") or obj.get("xUrl") or (socials.get("twitter", "") if isinstance(socials, dict) else ""))
                    rec["mint_url"] = str(obj.get("mintUrl") or obj.get("mint_url") or obj.get("claimUrl") or "")
                    rec["website_url"] = str(obj.get("website") or obj.get("websiteUrl") or "")
                    rec["image_url"] = str(obj.get("image") or obj.get("imageUrl") or obj.get("image_url") or "")
                    chain_value = str(obj.get("chain") or obj.get("network") or "")
                    rec["chain"] = _chain(chain_value) if chain_value else rec["chain"]
                    for field in ("startAt", "mintDate", "startDate", "mintStart"):
                        value = obj.get(field)
                        if value:
                            try:
                                dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                                rec["start_at"] = (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt).astimezone(timezone.utc).isoformat()
                                rec["confidence"] = "MEDIUM"
                            except ValueError:
                                pass
                    rows.append(rec)
                stack.extend(obj.values())
            elif isinstance(obj, list):
                stack.extend(obj)
    return rows


def fetch_source(source, url, today):
    response = httpx.get(url, headers=HEADERS, timeout=25, follow_redirects=True)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    if source == "Tessera":
        rows = _extract_tessera(soup, str(response.url), today)
    else:
        rows = _extract_generic(soup, source, str(response.url), today)
    return rows, None


def sync_external_mints():
    now_local = datetime.now(ZoneInfo(TIMEZONE))
    today = now_local.date()
    urls = {
        "Northbound": SOURCES["northbound"].format(date=today.isoformat()),
        "Alphabot": SOURCES["alphabot"],
        "Tessera": SOURCES["tessera"],
    }
    # Primary discovery source is MintGo, followed by Northbound, Alphabot, Tessera.
    source_priority = {"MintGo": 0, "Northbound": 1, "Alphabot": 2, "Tessera": 3}
    all_rows, health = [], {}
    try:
        mintgo_rows, mintgo_health = fetch_mintgo(today)
        for row in mintgo_rows:
            row["source_priority"] = source_priority["MintGo"]
        all_rows.extend(mintgo_rows)
        health["MintGo"] = mintgo_health
    except Exception as exc:
        previous = load_external_mints()
        cached_mintgo = [dict(row) for row in previous.get("mints", []) if row.get("source") == "MintGo"]
        for row in cached_mintgo:
            row["source_priority"] = source_priority["MintGo"]
            row["stale"] = True
        all_rows.extend(cached_mintgo)
        health["MintGo"] = {
            "ok": False, "count": 0, "url": "https://mintgo.fun/",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "note": (str(exc)[:300] + f"; retained {len(cached_mintgo)} cached MintGo listings")[:500],
            "cached_count": len(cached_mintgo),
        }
    for source, url in urls.items():
        try:
            rows, _ = fetch_source(source, url, today)
            for row in rows:
                row["source_priority"] = source_priority[source]
            all_rows.extend(rows)
            note = "" if rows else "Page fetched, but no supported listing structure was detected; this source may render data client-side."
            health[source] = {"ok": True, "count": len(rows), "url": url, "checked_at": datetime.now(timezone.utc).isoformat(), "note": note}
        except Exception as exc:
            health[source] = {"ok": False, "count": 0, "url": url, "checked_at": datetime.now(timezone.utc).isoformat(), "note": str(exc)[:500]}
    # Merge by project + network so a fallback can fill fields missing from MintGo,
    # including a missing mint time. MintGo remains the primary record.
    merged = {}
    all_rows.sort(key=lambda row: row.get("source_priority", 99))
    merge_fields = ("price", "supply", "address", "x_url", "mint_url", "website_url", "image_url", "phase")
    for row in all_rows:
        key = "|".join([row["name"].strip().lower(), row["chain"]])
        if key not in merged:
            merged[key] = dict(
                row,
                sources=[{"name": row["source"], "url": row["source_url"]}],
                reported_times=[row.get("start_at")] if row.get("start_at") else [],
            )
            continue
        current = merged[key]
        current["sources"].append({"name": row["source"], "url": row["source_url"]})
        if row.get("start_at") and row["start_at"] not in current["reported_times"]:
            current["reported_times"].append(row["start_at"])
        if not current.get("start_at") and row.get("start_at"):
            current["start_at"] = row["start_at"]
            current["mint_date"] = row.get("mint_date") or current.get("mint_date")
        for field in merge_fields:
            current_value = current.get(field)
            missing = current_value in (None, "", "TBA") or (
                field == "phase" and str(current_value).upper() in ("UNKNOWN", "TBA")
            )
            if missing and row.get(field) not in (None, "", "TBA", "UNKNOWN"):
                current[field] = row[field]
        current["fallback_sources"] = [source["name"] for source in current["sources"][1:]]

    # Different non-empty times across providers are not silently reconciled.
    for row in merged.values():
        instants = sorted(set(row.get("reported_times") or []))
        if len(instants) > 1:
            row["schedule_conflict"] = True
            row["reported_times"] = instants
            row["start_at"] = None
            row["status"] = "SCHEDULE CONFLICT"
            row["confidence"] = "LOW"
        else:
            row["reported_times"] = instants
    final_rows = sorted(
        merged.values(),
        key=lambda row: (
            row.get("source_priority", 99),
            row.get("start_at") or "9999-12-31T23:59:59+00:00",
            row.get("name", "").lower(),
        ),
    )
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({"updated_at": datetime.now(timezone.utc).isoformat(), "health": health, "mints": final_rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    return health, final_rows


def load_external_mints():
    if not CACHE.exists():
        return {"updated_at": None, "health": {}, "mints": []}
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {"updated_at": None, "health": {}, "mints": []}
