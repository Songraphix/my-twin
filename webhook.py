"""
webhook.py - your digital twin on WhatsApp and Telegram (Week 4.4).

One small server, three doors. Use whichever you set up:

  /webhook    WhatsApp through Twilio (the course's way)
              You -> Twilio -> POST /webhook -> twin.py -> Groq -> reply in the response
  /whatsapp   WhatsApp through Meta's own Cloud API (no Twilio)
              You -> Meta -> POST /whatsapp -> twin.py -> Groq -> Meta's send API
  /telegram   Telegram bot
              You -> Telegram -> POST /telegram -> twin.py -> Groq -> Telegram's send API

All three share the same brain, guardrails, rate limit and per-person memory.

Run on your laptop:   python webhook.py        (then: ngrok http 5000)
"""

import hashlib
import hmac
import os
import re
import threading
import time
from collections import defaultdict, deque

import requests
from flask import Flask, abort, request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from twin import DigitalTwin, TwinError, read_image, with_image

app = Flask(__name__)
twin = DigitalTwin()

# Memory per person (in RAM, so it resets when the server restarts).
# Keys look like "twilio:whatsapp:+233...", "meta:233...", "telegram:12345".
conversations = defaultdict(list)     # person -> list of {'role','content'}
last_seen = {}                        # person -> timestamp
recent_messages = defaultdict(deque)  # person -> timestamps, for rate limiting
seen_ids = deque(maxlen=500)          # message ids already handled (Meta and Telegram can resend)
lock = threading.Lock()

RATE_LIMIT = 10           # messages...
RATE_WINDOW = 60          # ...per 60 seconds per person
FORGET_AFTER = 24 * 3600  # forget a chat after a day of silence
RESET_WORDS = ("reset", "restart", "new chat", "/reset")


def setting(name, default=""):
    """Read a setting from the environment, ignoring stray spaces or line
    breaks that sneak in when you paste a key into Render or Streamlit."""
    return (os.getenv(name) or default).strip()


def format_for_mobile(text, limit=1000):
    """Week 4.4 mobile rules: no markdown symbols, no walls of text."""
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)        # headings
    text = re.sub(r"\*\*(.+?)\*\*", r"*\1*", text)                 # **bold** -> WhatsApp *bold*
    text = re.sub(r"^\s*[-•]\s+", "• ", text, flags=re.MULTILINE)  # tidy bullets
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    return text


def is_rate_limited(person):
    now = time.time()
    q = recent_messages[person]
    while q and q[0] < now - RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


def forget_old_chats():
    cutoff = time.time() - FORGET_AFTER
    for person in [p for p, t in last_seen.items() if t < cutoff]:
        conversations.pop(person, None)
        last_seen.pop(person, None)


def already_handled(message_id):
    """True if we've seen this id before. Meta and Telegram resend when they're unsure."""
    if not message_id:
        return False
    with lock:
        if message_id in seen_ids:
            return True
        seen_ids.append(message_id)
        return False


def answer_for(person, text, has_media=False, channel="whatsapp", image=None):
    """The shared logic for every door: rate limit, media, reset, memory, twin.

    image is the photo's bytes when someone sends a picture or screenshot.
    """
    with lock:
        forget_old_chats()
        last_seen[person] = time.time()
        limited = is_rate_limited(person)
    if limited:
        return "You're sending messages quickly 🙂 Give me a minute, then try again."
    if image:
        try:
            text = with_image(text, read_image(image))
        except TwinError as e:
            return f"Sorry, I couldn't read that image. ({e})"
    elif has_media and not text:
        return "I can read text and images for now. Please type your question or send a photo."
    if text.lower() in RESET_WORDS:
        conversations.pop(person, None)
        return "Fresh start. What would you like to ask?"
    history = list(conversations[person])
    answer = twin.reply(text, history=history, channel=channel)
    history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
    conversations[person] = history[-20:]  # keep memory small
    return answer


MAX_IMAGE_BYTES = 8 * 1024 * 1024


def download(url, headers=None, auth=None):
    """Fetch a photo someone sent. Returns the bytes, or None if it fails or is too big."""
    if not url:
        return None
    try:
        r = requests.get(url, headers=headers, auth=auth if auth and all(auth) else None, timeout=15)
    except requests.RequestException as e:
        print(f"Image download failed: {e.__class__.__name__}", flush=True)
        return None
    if r.status_code >= 400 or len(r.content) > MAX_IMAGE_BYTES:
        print(f"Image download failed ({r.status_code}, {len(r.content)} bytes)", flush=True)
        return None
    return r.content


def run_in_background(fn, *args):
    """Meta and Telegram want a quick 200 OK; the twin replies a moment later."""
    threading.Thread(target=fn, args=args, daemon=True).start()


@app.route("/")
def home():
    doors = ["Twilio: POST /webhook"]
    if setting("WHATSAPP_TOKEN"):
        doors.append("Meta WhatsApp: /whatsapp")
    if setting("TELEGRAM_BOT_TOKEN"):
        doors.append("Telegram: /telegram")
    return "Digital twin webhook is running. " + " | ".join(doors)


# ---------------------------------------------------------------------------
# Door 1: WhatsApp through Twilio
# ---------------------------------------------------------------------------
def request_is_from_twilio():
    """Check Twilio's signature so strangers can't post fake messages to your bot.

    PUBLIC_URL must be the exact webhook URL you pasted into Twilio,
    for example https://yourname-my-twin-whatsapp.hf.space/webhook
    """
    token = setting("TWILIO_AUTH_TOKEN")
    public_url = setting("PUBLIC_URL")
    if not token or not public_url:
        return True  # not configured yet (fine for a first local test)
    validator = RequestValidator(token)
    return validator.validate(public_url, request.form, request.headers.get("X-Twilio-Signature", ""))


@app.route("/webhook", methods=["POST"])
def twilio_webhook():
    if not request_is_from_twilio():
        abort(403)
    person = "twilio:" + request.form.get("From", "")
    text = request.form.get("Body", "").strip()
    has_media = int(request.form.get("NumMedia", 0) or 0) > 0
    image = None
    if has_media and request.form.get("MediaContentType0", "").startswith("image/"):
        image = download(request.form.get("MediaUrl0", ""),
                         auth=(setting("TWILIO_ACCOUNT_SID"), setting("TWILIO_AUTH_TOKEN")))
    answer = answer_for(person, text, has_media, image=image)
    reply = MessagingResponse()
    reply.message(format_for_mobile(answer))
    return str(reply), 200, {"Content-Type": "application/xml"}


# ---------------------------------------------------------------------------
# Door 2: WhatsApp through Meta's Cloud API
#   WHATSAPP_TOKEN            access token (temporary for tests, system user token for real)
#   WHATSAPP_PHONE_NUMBER_ID  from WhatsApp > API Setup in your Meta app
#   WHATSAPP_VERIFY_TOKEN     any long random word you choose; paste the same in Meta
#   META_APP_SECRET           App settings > Basic > App secret (checks messages are from Meta)
#   GRAPH_API_VERSION         optional, default v26.0
# ---------------------------------------------------------------------------
def graph_url(path):
    return f"https://graph.facebook.com/{setting('GRAPH_API_VERSION', 'v26.0')}/{path}"


def request_is_from_meta():
    secret = setting("META_APP_SECRET")
    if not secret:
        return True  # not configured yet (fine for a first test)
    expected = "sha256=" + hmac.new(secret.encode(), request.get_data(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, request.headers.get("X-Hub-Signature-256", ""))


def send_whatsapp(to, text):
    r = requests.post(
        graph_url(f"{setting('WHATSAPP_PHONE_NUMBER_ID', '')}/messages"),
        headers={"Authorization": f"Bearer {setting('WHATSAPP_TOKEN', '')}"},
        json={"messaging_product": "whatsapp", "to": to, "type": "text",
              "text": {"body": format_for_mobile(text)}},
        timeout=15,
    )
    if r.status_code >= 400:
        # Shows up in the Space logs. Common: 401 = token expired, 131030 = number not in your test list.
        print(f"WhatsApp send failed ({r.status_code}): {r.text[:300]}", flush=True)


def whatsapp_image(media_id):
    """Meta sends an id; ask for the file's link, then download it with the same token."""
    auth = {"Authorization": f"Bearer {setting('WHATSAPP_TOKEN', '')}"}
    try:
        info = requests.get(graph_url(media_id), headers=auth, timeout=15).json()
    except (requests.RequestException, ValueError):
        return None
    return download(info.get("url", ""), headers=auth)


def handle_whatsapp(sender, text, has_media, media_id=None):
    image = whatsapp_image(media_id) if media_id else None
    send_whatsapp(sender, answer_for("meta:" + sender, text, has_media, image=image))


@app.route("/whatsapp", methods=["GET"])
def whatsapp_verify():
    """Meta calls this once when you click 'Verify and save' on the webhook."""
    expected = setting("WHATSAPP_VERIFY_TOKEN")
    if (expected and request.args.get("hub.mode") == "subscribe"
            and hmac.compare_digest(request.args.get("hub.verify_token", ""), expected)):
        return request.args.get("hub.challenge", ""), 200
    abort(403)


@app.route("/whatsapp", methods=["POST"])
def whatsapp_incoming():
    if not request_is_from_meta():
        abort(403)
    data = request.get_json(silent=True) or {}
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            # Delivery and read receipts also arrive here, with no "messages": skip them.
            for msg in change.get("value", {}).get("messages", []):
                if already_handled(msg.get("id")):
                    continue
                kind = msg.get("type")
                if kind == "text":
                    text, media_id = (msg.get("text") or {}).get("body", "").strip(), None
                elif kind == "image":  # a photo, with an optional caption
                    text = (msg["image"].get("caption") or "").strip()
                    media_id = msg["image"].get("id")
                else:
                    text, media_id = "", None
                run_in_background(handle_whatsapp, msg.get("from", ""), text, kind != "text", media_id)
    return "OK", 200


# ---------------------------------------------------------------------------
# Door 3: Telegram
#   TELEGRAM_BOT_TOKEN   from @BotFather
#   TELEGRAM_SECRET      any long random word; give it to Telegram as secret_token in setWebhook
# ---------------------------------------------------------------------------
def send_telegram(chat_id, text):
    r = requests.post(
        f"https://api.telegram.org/bot{setting('TELEGRAM_BOT_TOKEN', '')}/sendMessage",
        json={"chat_id": chat_id, "text": format_for_mobile(text, limit=3500)},
        timeout=15,
    )
    if r.status_code >= 400:
        print(f"Telegram send failed ({r.status_code}): {r.text[:300]}", flush=True)


def telegram_image(file_id):
    """Telegram sends a file id; ask where the file is, then download it."""
    token = setting("TELEGRAM_BOT_TOKEN", "")
    try:
        info = requests.get(f"https://api.telegram.org/bot{token}/getFile",
                            params={"file_id": file_id}, timeout=15).json()
    except (requests.RequestException, ValueError):
        return None
    path = (info.get("result") or {}).get("file_path")
    return download(f"https://api.telegram.org/file/bot{token}/{path}") if path else None


def send_typing(chat_id):
    requests.post(f"https://api.telegram.org/bot{setting('TELEGRAM_BOT_TOKEN', '')}/sendChatAction",
                  json={"chat_id": chat_id, "action": "typing"}, timeout=10)


def handle_telegram(chat_id, text, has_media, file_id=None):
    if text == "/start":
        name = setting("TWIN_NAME", "my digital twin")
        send_telegram(chat_id, f"Hi! I'm {name}, an AI twin. Ask me about my work, branding or my story. "
                               "You can send me a photo or screenshot too.")
        return
    image = None
    if file_id:
        try:
            send_typing(chat_id)  # reading an image takes a few seconds
        except requests.RequestException:
            pass
        image = telegram_image(file_id)
    send_telegram(chat_id, answer_for(f"telegram:{chat_id}", text, has_media, channel="telegram", image=image))


@app.route("/telegram", methods=["POST"])
def telegram_incoming():
    secret = setting("TELEGRAM_SECRET")
    if secret and not hmac.compare_digest(request.headers.get("X-Telegram-Bot-Api-Secret-Token", ""), secret):
        abort(403)
    update = request.get_json(silent=True) or {}
    msg = update.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    if chat_id is not None and not already_handled(f"tg{update.get('update_id')}"):
        text = (msg.get("text") or msg.get("caption") or "").strip()
        file_id = None
        if msg.get("photo"):  # Telegram sends a few sizes; the last is the biggest
            file_id = msg["photo"][-1].get("file_id")
        elif (msg.get("document") or {}).get("mime_type", "").startswith("image/"):
            file_id = msg["document"].get("file_id")  # a screenshot sent "as a file"
        has_media = bool(file_id) or not text
        run_in_background(handle_telegram, chat_id, text, has_media, file_id)
    return "OK", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
