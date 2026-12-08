"""
app.py - the web chat for your digital twin (Week 4.1: Streamlit).

Run on your laptop:   streamlit run app.py

Styled in the KraitiveSon blues. Light (white with Sky glows) is the default;
the "Dark mode" switch repaints it in Midnight. Fonts and the base light colours
live in .streamlit/config.toml; both colour sets are in MODES below.

Before the first message the page shows a centred hero (the orb, a headline and
starter questions). Once the chat starts, the hero folds away so the
conversation gets the room.

People can add a photo or screenshot with the paperclip in the chat box; a
vision model reads it (twin.read_image) and the twin answers in Joseph's voice.
"""

import base64
import os
from pathlib import Path

import streamlit as st

from twin import DigitalTwin, TwinError, _as_jpeg, read_image, with_image

EMAIL = "joseph@sonstudeos.com"
LINKTREE = "https://linktr.ee/kraitiveson"
STARTERS = [  # (question, icon)
    ("Who do you help?", ":material/groups:"),
    ("How did you get into design?", ":material/brush:"),
    ("What's the biggest project you've done?", ":material/workspace_premium:"),
    ("How can I work with you?", ":material/handshake:"),
]
IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]

# Colours for each mode, from the KS palette (Midnight, Navy, Royal, Electric,
# Blue 400, Sky, Mist, Ivory, Slate). Orange (Ember) is only on the email button
# and the word "brands" in the hero headline.
MODES = {
    "light": {
        "bg": "#FFFFFF",
        "glow1": "rgba(205, 228, 255, 0.85)",   # Sky
        "glow2": "rgba(230, 241, 255, 0.95)",   # Mist
        "side": "#F7FAFF",
        "text": "#0F111D",                      # Midnight
        "muted": "#4A5666",                     # Slate 700
        "border": "#DCE6F5",
        "accent": "#0F45DA",                    # Royal: links, italic line
        "glass": "rgba(255, 255, 255, 0.72)",
        "bar": "rgba(255, 255, 255, 0.92)",
        "glass_border": "rgba(15, 69, 218, 0.14)",
        "shadow": "rgba(15, 69, 218, 0.14)",
        "icon": "#0F45DA",
        "avatar": "#E6F1FF",
        "avatar_fig": "#4A97FE",
        "photo_bg": "radial-gradient(90% 75% at 50% 30%, #FFFFFF 0%, #CDE4FF 45%, #4A97FE 100%)",
    },
    "dark": {
        "bg": "#0F111D",                        # Midnight
        "glow1": "rgba(1, 118, 253, 0.28)",     # Electric
        "glow2": "rgba(15, 69, 218, 0.22)",     # Royal
        "side": "#141826",
        "text": "#F6F2EA",                      # Ivory
        "muted": "#8D9AAB",                     # Slate 300
        "border": "#262C3D",                    # Ink 800
        "accent": "#CDE4FF",                    # Sky
        "glass": "rgba(23, 28, 42, 0.72)",      # Navy
        "bar": "rgba(15, 17, 29, 0.92)",
        "glass_border": "rgba(205, 228, 255, 0.14)",
        "shadow": "rgba(1, 118, 253, 0.28)",
        "icon": "#4A97FE",
        "avatar": "#262C3D",
        "avatar_fig": "#8D9AAB",
        "photo_bg": "radial-gradient(90% 75% at 50% 30%, #4A97FE 0%, #0F45DA 50%, #171C2A 100%)",
    },
}

BRAND_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&display=swap');

:root { --royal: #0F45DA; --electric: #0176FD; --blue400: #4A97FE; --sky: #CDE4FF;
        --ember: #ED6C25; --ivory: #F6F2EA; --midnight: #0F111D; }

/* Page: soft blue light coming in from the top corners. */
.stApp {
  background:
    radial-gradient(55% 45% at 85% -5%, var(--glow1), transparent 70%),
    radial-gradient(45% 40% at 5% 10%, var(--glow2), transparent 70%),
    var(--bg);
  background-attachment: fixed;
  color: var(--text);
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stBottom"] > div { background: linear-gradient(to top, var(--bg) 70%, transparent); }
footer { display: none; }
.block-container { max-width: 780px; padding-top: 3.5rem; padding-bottom: 6rem; }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] * { color: var(--muted) !important; }

/* The orb: the twin's face. Soft blue light swirling inside a glass ball. */
.ks-orb { position: relative; border-radius: 50%; flex: none; overflow: hidden; background: #0F45DA; }
.ks-orb::before {
  content: ""; position: absolute; inset: -20%; border-radius: 50%;
  background:
    radial-gradient(circle at 30% 28%, rgba(255,255,255,.95) 0, rgba(255,255,255,0) 18%),
    radial-gradient(circle at 72% 30%, rgba(74,151,254,.95) 0, rgba(74,151,254,0) 38%),
    radial-gradient(circle at 25% 72%, rgba(1,118,253,.95) 0, rgba(1,118,253,0) 40%),
    radial-gradient(circle at 70% 78%, rgba(205,228,255,.9) 0, rgba(205,228,255,0) 30%),
    radial-gradient(circle at 50% 50%, #0176FD 0, #0F45DA 70%);
  animation: ks-swirl 16s linear infinite;
}
.ks-orb::after {
  content: ""; position: absolute; inset: 0; border-radius: 50%;
  box-shadow: inset -6px -8px 16px rgba(15,17,29,.45), inset 3px 4px 10px rgba(255,255,255,.55);
}
.ks-orb-big {
  width: 112px; height: 112px; margin: 28px auto 26px; overflow: visible;
  box-shadow: 0 0 60px 8px rgba(1,118,253,.35), 0 0 140px 30px rgba(74,151,254,.18);
  animation: ks-breathe 7s ease-in-out infinite;
}
.ks-orb-big::before { inset: 0; }
.ks-orb-big::after { box-shadow: inset -12px -16px 30px rgba(15,17,29,.45), inset 6px 8px 18px rgba(255,255,255,.55); }
@keyframes ks-swirl { to { transform: rotate(360deg); } }
@keyframes ks-breathe {
  0%, 100% { box-shadow: 0 0 60px 8px rgba(1,118,253,.35), 0 0 140px 30px rgba(74,151,254,.18); }
  50% { box-shadow: 0 0 76px 12px rgba(1,118,253,.45), 0 0 170px 40px rgba(74,151,254,.24); }
}

/* Top bar: brand on the left, dark mode switch on the right. It sticks just
   below Streamlit's own header strip, where Cloud puts the owner toolbar
   (Share, GitHub...). Under that strip the switch could not be clicked. */
[data-testid="stLayoutWrapper"]:has(> .st-key-topbar) {
  position: sticky; top: 3.75rem; z-index: 100; margin-bottom: 1.25rem;
}
.st-key-topbar {
  align-items: center; padding: 8px 12px; border-radius: 999px; background: var(--bar);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
}
.ks-brand { display: flex; align-items: center; gap: 12px; }
.ks-brand .ks-orb { width: 36px; height: 36px; }
.ks-face {
  width: 40px; height: 40px; border-radius: 50%; object-fit: cover; flex: none;
  background: var(--photo_bg); box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--blue400);
}
.ks-brand-name { font-weight: 700; font-size: 17px; color: var(--text); line-height: 1.2; margin: 0; }
.ks-brand-sub { font-size: 13px; color: var(--muted); line-height: 1.2; margin: 0; }
.st-key-topbar label p { color: var(--muted); font-size: 14px; }
.st-key-topbar label:has(input:not(:checked)) > div:not([data-testid="stWidgetLabel"]) { background: var(--muted); }

/* Hero (empty state only). */
.ks-hero { text-align: center; }
.ks-hello { color: var(--muted); font-size: 16px; margin: 0 0 6px; }
.stMarkdown h1.ks-headline, .stMarkdown h1.ks-headline span {
  font-family: 'Instrument Serif', Georgia, serif !important; font-weight: 400 !important;
  color: var(--text) !important; font-size: clamp(38px, 6.5vw, 56px); line-height: 1.05;
  letter-spacing: -0.01em; padding: 0; margin: 0 auto 14px; text-align: center;
}
.ks-headline em { font-style: italic; color: var(--accent); }
.stMarkdown h1.ks-headline span.ks-hot { color: var(--ember) !important; }
.ks-headline [data-testid="stHeaderActionElements"] { display: none; }
.ks-intro { color: var(--muted); font-size: 16px; line-height: 1.55; max-width: 46ch; margin: 0 auto 26px; }
.ks-intro a, .ks-side a { color: var(--accent); text-underline-offset: 3px; }

/* Starter questions: glass chips. */
.st-key-starters { justify-content: center; }
.st-key-starters .stButton button[kind="secondary"] {
  background: var(--glass); color: var(--text); border: 1px solid var(--glass_border);
  border-radius: 999px; min-height: 46px; padding: 0 18px;
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  box-shadow: 0 4px 18px var(--shadow);
  transition: border-color .2s ease, transform .2s ease, box-shadow .2s ease;
}
.st-key-starters .stButton button[kind="secondary"]:hover {
  border-color: var(--blue400); color: var(--text); transform: translateY(-1px);
  box-shadow: 0 6px 24px var(--shadow);
}
.st-key-starters .stButton button p { font-size: 15px; }
.st-key-starters .stButton button [data-testid="stIconMaterial"] { color: var(--icon); }

/* Messages: the visitor's in a blue gradient bubble on the right, the twin's as plain text. */
[data-testid="stChatMessage"] { background: transparent; padding: 0.75rem 0; gap: 0.85rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 17px; line-height: 1.6; color: var(--text); }
[data-testid="stChatMessage"] a { color: var(--accent); }
[data-testid="stChatMessage"]:has(.ks-user) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has(.ks-user) [data-testid="stChatMessageContent"] {
  flex: 0 1 auto; max-width: 85%; margin: 0 0 0 auto !important;
  background: linear-gradient(135deg, var(--electric), var(--royal));
  padding: 10px 18px; border-radius: 20px 20px 6px 20px;
  box-shadow: 0 6px 22px rgba(1,118,253,.25);
}
[data-testid="stChatMessage"]:has(.ks-user) p { color: #FFFFFF; }
.ks-user { display: none; }
[data-testid="stSpinner"], [data-testid="stSpinner"] p { color: var(--muted); }

/* Chat box: a glass pill with a glowing send button. */
[data-testid="stChatInput"] > div {
  background: var(--glass); border: 1px solid var(--glass_border) !important; border-radius: 28px;
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  box-shadow: 0 10px 40px var(--shadow); padding-left: 8px;
}
[data-testid="stChatInput"] > div:focus-within { border-color: var(--blue400) !important; }
[data-testid="stChatInput"] textarea { color: var(--text); font-size: 16px; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted); opacity: 1; }
[data-testid="stChatInputSubmitButton"] {
  background: linear-gradient(135deg, var(--blue400), var(--royal)) !important; color: #FFFFFF !important;
  border-radius: 50% !important; box-shadow: 0 0 18px rgba(1,118,253,.45);
}
[data-testid="stChatInputSubmitButton"]:disabled { opacity: .55; box-shadow: none; }
[data-testid="stChatInputSubmitButton"] * { color: #FFFFFF !important; }

/* Sidebar. */
[data-testid="stSidebar"], [data-testid="stSidebar"] > div { background: var(--side); }
[data-testid="stSidebar"] { border-right: 1px solid var(--border); }
.stButton button[kind="secondary"], a[data-testid="stBaseLinkButton-secondary"] {
  background: var(--glass); color: var(--text); border: 1px solid var(--border); border-radius: 999px;
}
a[data-testid="stBaseLinkButton-secondary"] *, .stButton button[kind="secondary"] * { color: var(--text) !important; }
a[data-testid="stBaseLinkButton-secondary"] [data-testid="stIconMaterial"],
.stButton button[kind="secondary"] [data-testid="stIconMaterial"] { color: var(--icon) !important; }
.stButton button[kind="secondary"]:hover, a[data-testid="stBaseLinkButton-secondary"]:hover {
  border-color: var(--blue400); color: var(--text);
}
.ks-photo {
  aspect-ratio: 1 / 1; border-radius: 24px; overflow: hidden; margin: 14px 0 4px;
  background: var(--photo_bg); box-shadow: 0 10px 30px var(--shadow);
}
.ks-photo img { width: 100%; height: 100%; object-fit: cover; object-position: center 15%; display: block; }
.ks-side .ks-side-name { font-weight: 700; font-size: 20px; color: var(--text); margin: 8px 0 0; }
.ks-side .ks-side-role { color: var(--accent); font-size: 15px; margin: 2px 0 14px; }
.ks-side p { color: var(--muted); font-size: 15px; line-height: 1.55; }
/* Orange stays under 10% of the page: only this button. */
.st-key-cta a[data-testid="stBaseLinkButton-primary"] {
  background: var(--ember) !important; border-color: var(--ember) !important; border-radius: 999px;
  color: var(--midnight) !important; font-weight: 700; box-shadow: 0 6px 20px rgba(237,108,37,.28);
}
.ks-note { color: var(--muted); font-size: 13px; line-height: 1.5; }

/* Keyboard focus stays visible everywhere. */
button:focus-visible, a:focus-visible { outline: 2px solid var(--blue400) !important; outline-offset: 2px; }
@media (max-height: 820px) and (min-width: 641px) {
  .ks-orb-big { width: 80px; height: 80px; margin: 6px auto 16px; }
  .ks-intro { margin-bottom: 18px; }
}
@media (max-width: 640px) {
  .block-container { padding-top: 3.5rem; }
  .ks-orb-big { display: none; }
  .ks-hello { margin-top: 12px; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-topbar) { margin-bottom: .5rem; }
  .ks-intro { margin-bottom: 18px; }
  .st-key-starters .stButton button[kind="secondary"] { min-height: 42px; }
  .ks-brand-sub { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
</style>
"""


ASSETS = Path(__file__).parent / "assets"


@st.cache_data
def photo_uri(name="joseph.webp"):
    """Joseph's portrait (background removed) as an inline image.
    joseph.webp: head and shoulders for the sidebar; joseph-face.webp: face for the top bar."""
    path = ASSETS / name
    if not path.exists():
        return ""
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode()


def avatars(c):
    """The twin's avatar is a small orb; the visitor gets a plain figure."""
    twin = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<defs>
 <radialGradient id="o" cx="35%" cy="30%" r="75%">
  <stop offset="0" stop-color="#FFFFFF"/><stop offset=".18" stop-color="#CDE4FF"/>
  <stop offset=".45" stop-color="#4A97FE"/><stop offset=".75" stop-color="#0176FD"/>
  <stop offset="1" stop-color="#0F45DA"/>
 </radialGradient>
</defs>
<circle cx="20" cy="20" r="19" fill="url(#o)"/></svg>"""
    user = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="20" fill="{c['avatar']}"/>
<circle cx="20" cy="16" r="6" fill="{c['avatar_fig']}"/>
<path d="M9 32c2-6 6-9 11-9s9 3 11 9" fill="{c['avatar_fig']}"/></svg>"""
    return twin, user


st.set_page_config(
    page_title="Talk to Joseph Digba's AI twin | KraitiveSon",
    page_icon=":material/forum:",
    layout="centered",
)

# The switch further down keeps its value in session_state, so read it first.
colours = MODES["dark" if st.session_state.get("dark") else "light"]
mode_vars = "".join(f"--{k}: {v};" for k, v in colours.items())
st.markdown(f"<style>:root {{ {mode_vars} }}</style>" + BRAND_CSS, unsafe_allow_html=True)
TWIN_AVATAR, USER_AVATAR = avatars(colours)


@st.cache_resource  # load the persona and notes once, not on every rerun (Week 4.2)
def get_twin():
    return DigitalTwin()


twin = get_twin()
TWIN_NAME = os.getenv("TWIN_NAME", "").strip()

# Optional lock: set APP_PASSWORD in your secrets to keep the web chat private.
password = os.getenv("APP_PASSWORD", "")
if password and not st.session_state.get("unlocked"):
    st.title("This twin is private")
    if st.text_input("Password", type="password") == password:
        st.session_state.unlocked = True
        st.rerun()
    st.stop()

# Session state: the chat history survives Streamlit's top-to-bottom reruns.
# The greeting stays first in the history; the hero says it on screen.
GREETING = (f"Hi, I'm {TWIN_NAME + ', ' if TWIN_NAME else ''}Joseph's AI twin. "
            "Ask me about my work, how I think about brands, or how I got here.")
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": GREETING}]

with st.sidebar:
    if st.button("New chat", icon=":material/edit_square:", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()
    photo = photo_uri()
    st.markdown(
        '<div class="ks-side">'
        + (f'<div class="ks-photo"><img src="{photo}" alt="Joseph Digba, smiling, in a navy '
           'KraitiveSon sweatshirt"></div>' if photo else "")
        + '<p class="ks-side-name">Joseph Digba</p>'
        '<p class="ks-side-role">Authority Brand Strategist, KraitiveSon</p>'
        "<p>I help experts build a clear brand around what they know, "
        "so they can help more people and grow their income over time.</p></div>",
        unsafe_allow_html=True,
    )
    with st.container(key="cta"):
        st.link_button("Email me about work", f"mailto:{EMAIL}", type="primary",
                       icon=":material/mail:", use_container_width=True)
    st.link_button("See all my links", LINKTREE, icon=":material/link:", use_container_width=True)
    st.markdown(
        f'<p class="ks-note">This is an AI twin. It answers from {len(twin.chunks)} notes I wrote '
        "and can still get things wrong. For anything important, email the real me.</p>",
        unsafe_allow_html=True,
    )

with st.container(key="topbar", horizontal=True, horizontal_alignment="distribute",
                  vertical_alignment="center"):
    face = (f'<img class="ks-face" src="{photo_uri("joseph-face.webp")}" alt="">'
            if photo_uri("joseph-face.webp")
            else '<div class="ks-orb" aria-hidden="true"></div>')
    st.markdown(
        f'<div class="ks-brand">{face}<div>'
        '<p class="ks-brand-name">Joseph Digba</p>'
        '<p class="ks-brand-sub">AI twin of the Authority Brand Strategist</p></div></div>',
        unsafe_allow_html=True, width="content",
    )
    st.toggle("Dark mode", key="dark")

pending = st.session_state.pop("pending", None)
fresh = len(st.session_state.messages) == 1 and not pending

if fresh:
    # Empty state: orb, headline, starter questions.
    hello = f"Hi, I'm {TWIN_NAME}, Joseph's AI twin." if TWIN_NAME else "Hi, I'm Joseph's AI twin."
    st.markdown(
        '<div class="ks-hero"><div class="ks-orb ks-orb-big" aria-hidden="true"></div>'
        f'<p class="ks-hello">{hello}</p>'
        '<h1 class="ks-headline">Ask me about <span class="ks-hot">brands</span>,<br><em>design and my story.</em></h1>'
        '<p class="ks-intro">I answer from my own notes, in my words. '
        f'Want to work together? <a href="mailto:{EMAIL}">Email me</a> or '
        f'<a href="{LINKTREE}" target="_blank">see all my links</a>.</p></div>',
        unsafe_allow_html=True,
    )
    with st.container(key="starters", horizontal=True, horizontal_alignment="center", gap="small"):
        for q, icon in STARTERS:
            if st.button(q, icon=icon, key=f"starter-{q}", width="content"):
                st.session_state.pending = q
                st.rerun()


def show(m):
    with st.chat_message(m["role"], avatar=TWIN_AVATAR if m["role"] == "assistant" else USER_AVATAR):
        if m["role"] == "user":
            st.markdown('<span class="ks-user"></span>', unsafe_allow_html=True)
            if m.get("image"):
                st.image(m["image"], width=220)
        text = m.get("text", m["content"])  # an image message shows what was typed, not the description
        if text:
            st.write(text)


for m in st.session_state.messages[1:]:  # the greeting is in the hero
    show(m)

value = st.chat_input("Ask me anything, or add an image...", accept_file=True,
                      file_type=IMAGE_TYPES, max_upload_size=8)
if value:
    question = {"text": (value.text or "").strip(),
                "image": value.files[0].getvalue() if value.files else None}
elif pending:
    question = pending if isinstance(pending, dict) else {"text": pending, "image": None}
else:
    question = None

if question and (question["text"] or question["image"]):
    if fresh:
        st.session_state.pending = question
        st.rerun()  # typed into the empty page: fold the hero away first
    text, image = question["text"], question["image"]
    thumb = None
    if image:
        try:
            thumb = _as_jpeg(image, longest=640)  # small copy to show in the chat
        except TwinError:
            pass
    show({"role": "user", "content": text, "text": text, "image": thumb})
    with st.chat_message("assistant", avatar=TWIN_AVATAR):
        with st.spinner("Looking at your image..." if image else "Thinking..."):
            ask = text
            answer = None
            if image:
                try:
                    ask = with_image(text, read_image(image))
                except TwinError as e:
                    answer = f"Sorry, I couldn't read that image. ({e})"
            if answer is None:
                # Send earlier turns (minus the greeting) as memory: role and words only.
                history = [{"role": m["role"], "content": m["content"]}
                           for m in st.session_state.messages[1:]]
                answer = twin.reply(ask, history=history)
        st.write(answer)
    st.session_state.messages += [
        {"role": "user", "content": ask, "text": text, "image": thumb},
        {"role": "assistant", "content": answer},
    ]
