#!/usr/bin/env python3
"""
TradingView -> Telegram webhook relay.

TradingView's alert "URL Webhook" POSTs the alert message as a raw text
body. Telegram's Bot API needs chat_id + text in its own request format,
so this tiny Flask app sits in between: TradingView posts here, this
forwards to Telegram's sendMessage endpoint.

Setup:
  1. Create a bot via @BotFather on Telegram -> get BOT_TOKEN.
  2. Message your bot once, then get your CHAT_ID via @userinfobot
     (or GET https://api.telegram.org/bot<TOKEN>/getUpdates after
     messaging the bot).
  3. Set the environment variables below (BOT_TOKEN, CHAT_ID, RELAY_SECRET).
  4. Run this app (locally, on a VPS, or deploy to Render/Railway/Fly.io).
  5. In TradingView's alert dialog -> Notifications -> URL Webhook, set:
       https://<your-deployed-host>/webhook/<RELAY_SECRET>

RELAY_SECRET is a path segment you make up yourself. It stops randoms
who guess your URL from spamming your Telegram chat -- TradingView's
free plan can't send custom auth headers, so a secret path is the
simplest guard available.
"""
import os
import logging

from flask import Flask, request, jsonify
import requests

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("tv-telegram-relay")

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")
RELAY_SECRET = os.environ.get("RELAY_SECRET", "")

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


@app.get("/health")
def health():
    return jsonify(status="ok", configured=bool(BOT_TOKEN and CHAT_ID))


@app.post("/webhook/<secret>")
def webhook(secret):
    if not RELAY_SECRET or secret != RELAY_SECRET:
        log.warning("Rejected webhook call with bad secret")
        return jsonify(error="forbidden"), 403

    if not BOT_TOKEN or not CHAT_ID:
        log.error("BOT_TOKEN / CHAT_ID not configured")
        return jsonify(error="relay not configured"), 500

    raw = request.get_data(as_text=True) or ""
    text = raw.strip()

    if not text:
        json_body = request.get_json(silent=True)
        if json_body:
            text = json_body.get("message") or json_body.get("text") or str(json_body)

    if not text:
        text = "(alert TradingView terpicu, tapi pesannya kosong)"

    if len(text) > 3900:
        text = text[:3900] + "\n... (dipotong)"

    resp = requests.post(
        TELEGRAM_API.format(token=BOT_TOKEN),
        json={"chat_id": CHAT_ID, "text": f"📈 TradingView Alert\n\n{text}"},
        timeout=10,
    )

    if not resp.ok:
        log.error("Telegram API error %s: %s", resp.status_code, resp.text)
        return jsonify(error="telegram send failed", detail=resp.text), 502

    log.info("Forwarded alert to Telegram: %s", text[:80])
    return jsonify(ok=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8787))
    if not (BOT_TOKEN and CHAT_ID and RELAY_SECRET):
        log.warning(
            "BOT_TOKEN, CHAT_ID or RELAY_SECRET is not set. "
            "Set them as environment variables before going live."
        )
    app.run(host="0.0.0.0", port=port)
