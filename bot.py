"""Telegram Bot for Getgems NFT Gifts, Custom NFT Studio & GRAM Roll."""

import json
import os
from typing import Any, Dict
import urllib.parse
import urllib.request

from gifts_service import (
    ADMIN_ID,
    GRAM_PER_TON,
    SOURCE_ADDRESSES,
    SUPABASE_KEY,
    SUPABASE_URL,
    build_custom_nft_gift,
    fetch_all_gifts,
    roll_lucky_gram,
)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://njr11-jl6n3vi18-ioam3rs-projects.vercel.app")
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"


def tg_call(method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"{API_BASE}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def log_to_supabase(table: str, record: Dict[str, Any]) -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    req = urllib.request.Request(
        url,
        data=json.dumps(record).encode("utf-8"),
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        pass


def send_message(chat_id: int | str, text: str, reply_markup: Dict[str, Any] | None = None) -> None:
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    tg_call("sendMessage", payload)


def main_keyboard() -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {
                    "text": "فتح استوديو الهدايا و NFT 💎",
                    "web_app": {"url": WEBAPP_URL},
                }
            ],
            [
                {"text": "عرض الهدايا 🎁", "callback_data": "gifts:list"},
                {"text": "إنشاء هدية NFT ✨", "callback_data": "nft:create_hint"},
            ],
            [
                {"text": "لعبة الحظ GRAM 🎲", "callback_data": "roll:10"},
            ],
        ]
    }


def handle_start(chat_id: int | str, first_name: str = "") -> None:
    greeting = f"أهلاً بك {first_name}! 👋\n" if first_name else "أهلاً بك! 👋\n"
    text = (
        f"{greeting}"
        "منصة Getgems NFT Gifts & GRAM Studio جاهزة.\n"
        "• عرض الهدايا المتاحة من المصادر المحددة\n"
        "• إنشاء هدايا NFT مخصصة بأسعار TON و GRAM\n"
        "• لعبة الحظ والضاعف بعملة GRAM"
    )
    send_message(chat_id, text, reply_markup=main_keyboard())


def handle_gifts_list(chat_id: int | str) -> None:
    send_message(chat_id, "⏳ جاري جلب الهدايا...")
    gifts = fetch_all_gifts()
    if not gifts:
        send_message(
            chat_id,
            "لا توجد هدايا معروضة حالياً. يمكنك فتح الاستوديو لإنشاء هدية NFT جديدة.",
            reply_markup=main_keyboard(),
        )
        return

    lines = [f"🎁 الهدايا المتاحة ({len(gifts)}):\n"]
    for idx, g in enumerate(gifts[:8], start=1):
        lines.append(
            f"{idx}. {g.get('title')} | {g.get('price_ton')} TON ({g.get('price_gram')} GRAM)"
        )
    send_message(chat_id, "\n".join(lines), reply_markup=main_keyboard())


def handle_create_nft_command(chat_id: int | str, args_text: str) -> None:
    # Syntax: /create_nft Name | Quality (Standard, Rare, Epic, Mythic)
    parts = [p.strip() for p in args_text.split("|", 1)]
    title = parts[0] if parts and parts[0] else "Royal Diamond Gift"
    quality = parts[1].capitalize() if len(parts) > 1 and parts[1] else "Standard"
    gift = build_custom_nft_gift(title=title, quality=quality)

    log_to_supabase(
        "minted_gifts",
        {
            "recipient_id": str(chat_id),
            "gift_id": gift.id,
            "gift_title": gift.title,
            "mode": f"BOT_CREATED_NFT_{quality.upper()}",
            "stars_used": gift.price_gram,
            "tx_status": "CREATED_VIA_BOT",
        },
    )

    msg = (
        "✅ تم إنشاء هدية NFT جديدة:\n"
        f"• الاسم: {gift.title}\n"
        f"• الفئة: {gift.collection_name}\n"
        f"• السعر: {gift.price_ton} TON ({gift.price_gram} GRAM)\n"
        f"• الرابط: {gift.url}"
    )
    send_message(chat_id, msg, reply_markup=main_keyboard())


def handle_roll_command(chat_id: int | str, bet_val: float = 10.0) -> None:
    res = roll_lucky_gram(balance=100.0, bet=bet_val)
    if not res.get("ok"):
        send_message(chat_id, f"⚠️ {res.get('error')}", reply_markup=main_keyboard())
        return
    if res.get("won"):
        text = f"🎉 فزت في لعبة الحظ! الرقم: {res.get('roll')} | الربح: +{res.get('delta')} GRAM"
    else:
        text = f"🎲 نتيجة الرمي: {res.get('roll')} | الرهان: {abs(float(res.get('delta', 0)))} GRAM"
    send_message(chat_id, text, reply_markup=main_keyboard())


def handle_web_app_data(chat_id: int | str, raw_data: str) -> None:
    try:
        data = json.loads(raw_data)
    except Exception:
        data = {"raw": raw_data}

    action = data.get("action")
    if action == "gram_gift_purchase":
        title = data.get("giftTitle", "NFT Gift")
        price_ton = data.get("priceTon", 0)
        price_gram = data.get("priceGram", 0)
        send_message(
            chat_id,
            f"✅ تم تأكيد شراء الهدية: {title}\nالسعر: {price_ton} TON ({price_gram} GRAM)",
            reply_markup=main_keyboard(),
        )
    else:
        send_message(chat_id, f"📩 تم استلام بيانات الاستوديو: {raw_data[:300]}", reply_markup=main_keyboard())


def process_update(update: Dict[str, Any]) -> None:
    if "callback_query" in update:
        cq = update["callback_query"]
        cq_id = cq.get("id")
        data = cq.get("data", "")
        msg = cq.get("message") or {}
        chat_id = (msg.get("chat") or {}).get("id") or (cq.get("from") or {}).get("id")
        if cq_id:
            tg_call("answerCallbackQuery", {"callback_query_id": cq_id})
        if not chat_id:
            return
        if data == "gifts:list":
            handle_gifts_list(chat_id)
        elif data == "nft:create_hint":
            send_message(
                chat_id,
                "✨ لإنشاء هدية NFT مباشرة من البوت أرسل:\n/create_nft اسم الهدية | Rare\nأو افتح الاستوديو عبر الزر أدناه.",
                reply_markup=main_keyboard(),
            )
        elif data.startswith("roll:"):
            bet_str = data.split(":", 1)[1]
            try:
                bet_num = float(bet_str)
            except ValueError:
                bet_num = 10.0
            handle_roll_command(chat_id, bet_num)
        return

    message = update.get("message")
    if not message:
        return

    chat_id = (message.get("chat") or {}).get("id")
    if not chat_id:
        return

    web_app_data = message.get("web_app_data")
    if web_app_data and web_app_data.get("data"):
        handle_web_app_data(chat_id, web_app_data["data"])
        return

    text = (message.get("text") or "").strip()
    if not text:
        return

    if text.startswith("/start"):
        first_name = (message.get("from") or {}).get("first_name", "")
        handle_start(chat_id, first_name)
    elif text.startswith("/gifts"):
        handle_gifts_list(chat_id)
    elif text.startswith("/create_nft"):
        args = text[len("/create_nft"):].strip()
        handle_create_nft_command(chat_id, args)
    elif text.startswith("/roll"):
        args = text[len("/roll"):].strip()
        try:
            bet = float(args) if args else 10.0
        except ValueError:
            bet = 10.0
        handle_roll_command(chat_id, bet)
    else:
        handle_start(chat_id)


def run_polling(poll_interval: int = 2) -> None:
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("Set TELEGRAM_BOT_TOKEN environment variable before running bot.py")
        return

    offset = 0
    print(f"Bot polling started. Sources: {len(SOURCE_ADDRESSES)} | Admin: {ADMIN_ID} | 1 TON = {GRAM_PER_TON} GRAM")
    while True:
        res = tg_call("getUpdates", {"offset": offset, "timeout": 25})
        if res.get("ok"):
            for upd in res.get("result") or []:
                offset = int(upd["update_id"]) + 1
                process_update(upd)
        else:
            import time
            time.sleep(poll_interval)


if __name__ == "__main__":
    run_polling()
