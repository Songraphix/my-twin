"""
set_telegram.py - point your Telegram bot at your twin's server, in one command.

1. Put these two lines in your .env (same values as in Render > Environment):
       TELEGRAM_BOT_TOKEN=123456789:AA...
       TELEGRAM_SECRET=your-secret-word
2. Run:   .venv/bin/python set_telegram.py

It never prints your token. Optional: SERVER_URL in .env if your Render
address is not https://my-twin-bot.onrender.com
"""

import os
import re
import sys
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
secret = (os.getenv("TELEGRAM_SECRET") or "").strip()
server = (os.getenv("SERVER_URL") or "https://my-twin-bot.onrender.com").strip().rstrip("/")


def stop(message):
    print("Problem:", message)
    sys.exit(1)


if not re.fullmatch(r"\d+:[A-Za-z0-9_-]{30,}", token):
    stop("TELEGRAM_BOT_TOKEN in .env is missing or doesn't look like a BotFather token (123456789:AA...).")
if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", secret):
    stop("TELEGRAM_SECRET in .env is missing, or has characters Telegram refuses. "
         "Use only letters, numbers, _ and -. Make one with:\n"
         "  python3 -c \"import secrets; print(secrets.token_urlsafe(24))\"\n"
         "and put the same value in Render > Environment.")

api = f"https://api.telegram.org/bot{token}"

me = requests.get(f"{api}/getMe", timeout=15).json()
if not me.get("ok"):
    stop(f"Telegram rejected the bot token ({me.get('description')}). Copy it again from @BotFather.")
print(f"Bot: @{me['result']['username']}")

r = requests.post(f"{api}/setWebhook", timeout=15, data={
    "url": f"{server}/telegram",
    "secret_token": secret,
    "allowed_updates": '["message"]',
}).json()
print("setWebhook:", "OK" if r.get("ok") else "FAILED", "-", r.get("description"))
if not r.get("ok"):
    sys.exit(1)

info = requests.get(f"{api}/getWebhookInfo", timeout=15).json().get("result", {})
print("Webhook URL:", info.get("url") or "(empty)")
if info.get("last_error_message"):
    print("Last error:", info["last_error_message"])
print(f"\nNow open https://t.me/{me['result']['username']} and press Start.")
print("Make sure TELEGRAM_SECRET in Render is exactly the same as in your .env.")
