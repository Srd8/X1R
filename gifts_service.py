"""Getgems & TON Gift Fetcher and Custom NFT Studio Service."""

from dataclasses import dataclass, asdict
from typing import Any, Dict, List
import json
import time
import urllib.parse
import urllib.request

SOURCE_ADDRESSES: List[str] = [
    "EQBfQA3gHs5It6jeb6Wo82q_Djei1w1SWb02Vlne-Kc5MSn6",
    "EQA2lHcvZWW_bN_2NMKrkEUv9xz6fx8wTE5upa8u1neZb6hJ",
    "EQC4XEulxb05Le5gF6esMtDWT5XZ6tlzlMBQGNsqffxpdC5U",
    "EQAoJw7BpOcBD3y9voMuEQ-qhS3K4gtM-6EePLxkzk8iSifX",
    "EQA4i58iuS9DUYRtUZ97sZo5mnkbiYUBpWXQOe3dEUCcP1W8",
    "EQATuUGdvrjLvTWE5ppVFOVCqU2dlCLUnKTsu0n1JYm9la10",
    "EQAZjuUJmbP-V4Ryowjexh7bIcdNrrojr0WKSpdggB0zbst5",
    "EQA72Uevr_MHvzYwSCHJUK-uC6kd-w8kbxzhJ49WIiG-o6CD",
    "EQAHWCcCPemUaTE5FCrsMkD07LdYIlitIJqi-IYNHldKEhCH",
    "EQDeX0F1GDugNjtxkFRihu9ZyFFumBv2jYF5Al1thx2ADDQs",
    "EQAlROpjm1k1mW30r61qRx3lYHsZkTKXVSiaHEIhOlnYA4oy",
    "EQDIruSTyxvq60gUH8j2kkj3qzoBrBaJy9WkKbeNNRasWe4j",
    "EQBayCY2wZwrVBExNfLL8v9K0mHNmrQTntZldgpYiRwB_QKK",
    "EQBV5XozKA0e06Z5y6eL7pWrUUpEolbPhNdcNS0K4ZDk1jCs",
    "EQBw2tO5UaJ4c_YXt3I8y5KD0k37staZxedV2O5HmryiK0dN",
    "EQCrGA9slCoksgD-NyRDjtHySKN0Ts8k6hdueJkUkZZdD4_K",
    "EQAtgbhSHOqTxjuRLLOAab6T66FPcQWTNd_DT3VgCG1-tHJw",
    "EQD9z87hRZAV7C2MV1gk39-bSg5Yfs2EdMr9HfK81IuB2Rlc",
    "EQAOYYJib8K6-91TjeOYRbWEtbtRJHXKoWltnULwdaqd7mR5",
    "EQCMBgeRNOjZo6A_GpF4G66VTA8V4vpSitIZzJP3Qz4ZO5YM",
    "EQADvJxMxCHA7fRlYjoceBORf7RwKs0rzjVaKepQACMnZzG7",
    "EQCYsQv0DjZsTX0Tkk-6fGT72cJuOzqfvra-8fUlxtMf2gPT",
    "EQAl7z15dToc3k4Znk77i9laWPU3HvNXkwhn76fgHcUi9YSa"
]
GRAM_PER_TON: int = 100
ADMIN_ID: str = "5220076610"
SUPABASE_URL: str = "https://isujdshthulemghpvodm.supabase.co"
SUPABASE_KEY: str = "Sb_publishable_3ZcnodfZ907WcVzdT7tC0g_j2rUfzMA"

QUALITY_PRICES_TON: Dict[str, float] = {
    "Standard": 1.5,
    "Rare": 3.5,
    "Epic": 7.0,
    "Mythic": 15.0,
}


@dataclass
class GiftItem:
    id: str
    title: str
    collection_name: str
    price_ton: float
    price_gram: int
    image: str | None = None
    emoji: str = "💎"
    url: str = "https://getgems.io/"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def build_custom_nft_gift(title: str, quality: str = "Standard", image_url: str | None = None) -> GiftItem:
    """Create a custom NFT gift item with TON and GRAM pricing."""
    normalized_quality = quality if quality in QUALITY_PRICES_TON else "Standard"
    price_ton = QUALITY_PRICES_TON[normalized_quality]
    price_gram = max(10, round(price_ton * GRAM_PER_TON))
    gift_id = f"nft_{int(time.time() * 1000)}"
    clean_title = (title or "").strip() or f"NFT Gift ({normalized_quality})"
    return GiftItem(
        id=gift_id,
        title=clean_title,
        collection_name=f"{normalized_quality} NFT",
        price_ton=price_ton,
        price_gram=price_gram,
        image=image_url,
        emoji="💎",
        url=f"https://getgems.io/nft/{urllib.parse.quote(gift_id)}",
    )


def roll_lucky_gram(balance: float, bet: float) -> Dict[str, Any]:
    """Execute the GRAM Lucky Roll mini-game logic."""
    clean_bet = max(1.0, float(bet))
    if balance < clean_bet:
        return {"ok": False, "error": "Insufficient GRAM balance", "balance": round(balance, 2)}
    roll = int(time.time() * 1000) % 100 + 1
    if roll >= 50:
        win = round(clean_bet * 0.8, 2)
        new_bal = round(balance + win, 2)
        return {"ok": True, "won": True, "roll": roll, "delta": win, "balance": new_bal}
    new_bal = round(max(0.0, balance - clean_bet), 2)
    return {"ok": True, "won": False, "roll": roll, "delta": -clean_bet, "balance": new_bal}


def _http_json(url: str, payload: Dict[str, Any] | None = None, timeout: int = 12) -> Dict[str, Any]:
    headers = {"Content-Type": "application/json", "User-Agent": "GetgemsStudio/2.0"}
    if payload is not None:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
    else:
        req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_gifts_from_address(address: str) -> List[GiftItem]:
    """Fetch NFT gifts from Getgems GraphQL and TonAPI for a single address."""
    found: List[GiftItem] = []

    try:
        gg = _http_json(
            "https://api.getgems.io/graphql",
            payload={
                "query": """
                query ($owner: String!, $first: Int) {
                  alphaNftItems(ownerAddress: $owner, first: $first) {
                    items {
                      address
                      index
                      name
                      image { url }
                      collection { name }
                      sale { ... on NftSaleFixPrice { fullPrice } }
                    }
                  }
                }
                """,
                "variables": {"owner": address, "first": 200},
            },
        )
        items = (((gg or {}).get("data") or {}).get("alphaNftItems") or {}).get("items") or []
        for idx, it in enumerate(items):
            nft_addr = it.get("address") or f"{address}_{idx}"
            sale = it.get("sale") or {}
            raw_nano = float(sale.get("fullPrice") or 2500000000)
            real_ton = max(0.1, round(raw_nano / 1e9, 2))
            col_name = ((it.get("collection") or {}).get("name")) or "Getgems Gift"
            title = it.get("name") or f"{col_name} #{it.get('index') if it.get('index') is not None else idx + 1}"
            img = (it.get("image") or {}).get("url")
            found.append(
                GiftItem(
                    id=nft_addr,
                    title=title,
                    collection_name=col_name,
                    price_ton=real_ton,
                    price_gram=max(10, round(real_ton * GRAM_PER_TON)),
                    image=img,
                    emoji="💎",
                    url=f"https://getgems.io/nft/{urllib.parse.quote(nft_addr)}",
                )
            )
    except Exception:
        pass

    try:
        ton = _http_json(f"https://tonapi.io/v2/accounts/{urllib.parse.quote(address)}/nfts?limit=200")
        for idx, nft in enumerate(ton.get("nft_items") or []):
            nft_addr = nft.get("address") or f"{address}_nft_{idx}"
            if any(x.id == nft_addr for x in found):
                continue
            meta = nft.get("metadata") or {}
            col = nft.get("collection") or {}
            previews = nft.get("previews") or []
            img = meta.get("image") or (previews[-1].get("url") if previews else None)
            sale_val = (((nft.get("sale") or {}).get("price") or {}).get("value"))
            sale_ton = float(sale_val) / 1e9 if sale_val else 2.5
            real_ton = max(0.1, round(sale_ton, 2))
            col_name = col.get("name") or "Getgems Gift"
            title = meta.get("name") or col_name or f"Gift #{nft.get('index') if nft.get('index') is not None else idx + 1}"
            found.append(
                GiftItem(
                    id=nft_addr,
                    title=title,
                    collection_name=col_name,
                    price_ton=real_ton,
                    price_gram=max(10, round(real_ton * GRAM_PER_TON)),
                    image=img,
                    emoji="🎁",
                    url=f"https://getgems.io/nft/{urllib.parse.quote(nft_addr)}",
                )
            )
    except Exception:
        pass

    return found


def fetch_all_gifts() -> List[Dict[str, Any]]:
    """Aggregate deduplicated gifts across all configured source addresses."""
    merged: List[GiftItem] = []
    seen_ids = set()
    for addr in SOURCE_ADDRESSES:
        for item in fetch_gifts_from_address(addr):
            if item.id not in seen_ids:
                seen_ids.add(item.id)
                merged.append(item)
    return [g.to_dict() for g in merged]


if __name__ == "__main__":
    print("Source addresses loaded:", len(SOURCE_ADDRESSES))
    sample = build_custom_nft_gift("Royal Diamond Gift", "Epic")
    print("Sample custom NFT gift:", json.dumps(sample.to_dict(), ensure_ascii=False))
