import os
import time
import threading
import requests
from flask import Flask, send_from_directory, jsonify

app = Flask(__name__, static_folder=".")

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")
API = f"https://api.telegram.org/bot{TOKEN}" if TOKEN else None

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/health")
def health():
    return jsonify(ok=True, bot_configured=bool(TOKEN))

def telegram_call(method, payload=None, timeout=40):
    response = requests.post(f"{API}/{method}", json=payload or {}, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(data.get("description", "Telegram API error"))
    return data["result"]

def bot_loop():
    offset = None
    while True:
        try:
            updates = telegram_call("getUpdates", {"timeout": 25, "offset": offset}, timeout=35)
            for update in updates:
                offset = update["update_id"] + 1
                msg = update.get("message") or update.get("edited_message")
                if not msg or not msg.get("text"):
                    continue
                text = msg["text"].strip()
                if text.startswith("/start") or text.startswith("/rose"):
                    chat_id = msg["chat"]["id"]
                    if not SITE_URL:
                        reply = "Бот почти готов. Владелец должен добавить SITE_URL в настройках хостинга."
                        telegram_call("sendMessage", {"chat_id": chat_id, "text": reply})
                        continue
                    keyboard = {"inline_keyboard": [[{"text": "🌹 Открыть", "url": SITE_URL}]]}
                    telegram_call("sendMessage", {
                        "chat_id": chat_id,
                        "text": "Смотри, что есть для тебя 💗\\n\\nЯ кое-что приготовил...",
                        "reply_markup": keyboard
                    })
        except Exception as exc:
            print("Bot polling error:", exc, flush=True)
            time.sleep(4)

if __name__ == "__main__":
    if TOKEN:
        threading.Thread(target=bot_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
else:
    if TOKEN:
        threading.Thread(target=bot_loop, daemon=True).start()
