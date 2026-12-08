"""
app.py - the web chat for your digital twin (Week 4.1: Streamlit).

Run on your laptop:   streamlit run app.py

Styled in the KraitiveSon brand. Light (Ivory theme) is the default; the
"Dark mode" switch repaints it in the Midnight theme. Fonts and the light
colours live in .streamlit/config.toml; both colour sets are in MODES below.
"""

import os

import streamlit as st

from twin import DigitalTwin

EMAIL = "digbajoseph5@gmail.com"
LINKTREE = "https://linktr.ee/kraitiveson"
STARTERS = [
    "Who do you help?",
    "How did you get into design?",
    "What's the biggest project you've done?",
    "How can I work with you?",
]

# Colours for each mode, all from the KS design system.
MODES = {
    "light": {  # Ivory theme
        "bg": "#F6F2EA",       # Ivory
        "side": "#E9E2D4",     # Sand
        "field": "#FFFFFF",    # chat box and plain buttons
        "text": "#0F111D",     # Midnight
        "muted": "#4A5666",    # Slate 700
        "border": "#D6CDBB",
        "link": "#0F45DA",     # Royal
        "tag": "#0F45DA",
        "headline": "#0F45DA", # Royal (Sky is unreadable on Ivory)
        "chip": "#E6F1FF",     # Mist
        "chip_text": "#0F45DA",
        "avatar": "#E9E2D4",
        "avatar_fig": "#627182",
    },
    "dark": {  # Midnight theme
        "bg": "#0F111D",       # Midnight
        "side": "#171C2A",     # Navy
        "field": "#171C2A",
        "text": "#F6F2EA",     # Ivory
        "muted": "#8D9AAB",    # Slate 300
        "border": "#262C3D",   # Ink 800
        "link": "#4A97FE",     # Blue 400
        "tag": "#CDE4FF",      # Sky
        "headline": "#CDE4FF", # Sky
        "chip": "#171C2A",
        "chip_text": "#CDE4FF",
        "avatar": "#262C3D",
        "avatar_fig": "#8D9AAB",
    },
}

BRAND_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@500&display=swap');

:root { --royal: #0F45DA; --ember: #ED6C25; --ivory: #F6F2EA; --midnight: #0F111D; }

/* Page, sidebar and chat bar follow the chosen mode. */
.stApp, header[data-testid="stHeader"], [data-testid="stBottom"] > div { background: var(--bg); }
.stApp { color: var(--text); }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"], [data-testid="stSidebar"] > div { background: var(--side); }
[data-testid="stSidebar"] { border-right: 1px solid var(--border); }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] * { color: var(--muted) !important; }
footer { display: none; }
.block-container { max-width: 760px; padding-top: 2.5rem; padding-bottom: 5rem; }

/* Hero: the one loud thing on the page, in blue. */
.st-key-toprow { align-items: center; }
.ks-tag {
  display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 13px;
  color: var(--tag); border: 1px solid var(--border); border-radius: 999px; padding: 4px 12px;
}
.stMarkdown h1.ks-statement, .stMarkdown h1.ks-statement span {
  font-family: 'Instrument Serif', Georgia, serif !important; font-style: italic; font-weight: 400 !important;
  color: var(--headline) !important; font-size: clamp(40px, 7vw, 60px); line-height: 1.02;
  letter-spacing: -0.01em; padding: 0; margin: 4px 0 14px; max-width: 16ch;
}
.ks-statement [data-testid="stHeaderActionElements"] { display: none; }
.ks-intro { color: var(--text); font-size: 17px; line-height: 1.55; max-width: 52ch; margin: 0; }
.ks-intro strong { color: var(--text); font-weight: 700; }
.ks-intro a, .ks-side a { color: var(--link); text-underline-offset: 3px; }
.stMarkdown hr.ks-rule { border: 0; border-top: 1px solid var(--border) !important; background: none; height: 0; margin: 24px 0 4px; }

/* Dark mode switch. */
.st-key-toprow label p { color: var(--muted); font-size: 14px; }
.st-key-toprow label:has(input:not(:checked)) > div:not([data-testid="stWidgetLabel"]) { background: var(--muted); }

/* Starter questions. */
.st-key-starters .stButton button[kind="secondary"] {
  background: var(--chip); color: var(--chip_text); border: 1px solid var(--border);
  border-radius: 999px; min-height: 48px;
  transition: border-color .2s ease, color .2s ease;
}
.st-key-starters .stButton button[kind="secondary"]:hover { border-color: var(--link); color: var(--text); }
.st-key-starters button p { font-size: 15px; }

/* Messages: the visitor's in a Royal bubble on the right, the twin's as plain text. */
[data-testid="stChatMessage"] { background: transparent; padding: 0.75rem 0; gap: 0.75rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 17px; line-height: 1.6; color: var(--text); }
[data-testid="stChatMessage"] a { color: var(--link); }
[data-testid="stChatMessage"]:has(.ks-user) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has(.ks-user) [data-testid="stChatMessageContent"] {
  flex: 0 1 auto; max-width: 85%; margin: 0 0 0 auto !important; background: var(--royal);
  padding: 10px 16px; border-radius: 18px 18px 4px 18px;
}
[data-testid="stChatMessage"]:has(.ks-user) p { color: var(--ivory); }
.ks-user { display: none; }
[data-testid="stSpinner"], [data-testid="stSpinner"] p { color: var(--muted); }

/* Chat box. */
[data-testid="stChatInput"] > div { background: var(--field); border-color: var(--border); }
[data-testid="stChatInput"] > div:focus-within { border-color: var(--link); }
[data-testid="stChatInput"] textarea { color: var(--text); }
[data-testid="stChatInputSubmitButton"] { background: var(--border); color: var(--muted); }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted); opacity: 1; }

/* Plain buttons (links, new chat). */
.stButton button[kind="secondary"], a[data-testid="stBaseLinkButton-secondary"] {
  background: var(--field); color: var(--text); border-color: var(--border);
}
.stButton button[kind="secondary"]:hover, a[data-testid="stBaseLinkButton-secondary"]:hover {
  border-color: var(--link); color: var(--text);
}

/* Sidebar. */
.ks-side .ks-side-name { font-weight: 700; font-size: 20px; color: var(--text); margin: 0; }
.ks-side .ks-side-role { color: var(--link); font-size: 15px; margin: 2px 0 16px; }
.ks-side p { color: var(--muted); font-size: 15px; line-height: 1.55; }
/* Ember is kept to 5-10% of the page: this button and the twin's avatar. */
.st-key-cta a[data-testid="stBaseLinkButton-primary"] {
  background: var(--ember) !important; border-color: var(--ember) !important;
  color: var(--midnight) !important; font-weight: 700;
}
.ks-note { color: var(--muted); font-size: 13px; line-height: 1.5; }

/* Keyboard focus stays visible everywhere. */
button:focus-visible, a:focus-visible {
  outline: 2px solid var(--link) !important; outline-offset: 2px;
}
@media (max-width: 640px) { .block-container { padding-top: 4.5rem; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
"""


def avatars(c):
    """Small round avatars: Ember with a J for the twin, a plain figure for the visitor."""
    twin = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="20" fill="#ED6C25"/>
<text x="20" y="28" text-anchor="middle" font-family="Georgia, serif" font-style="italic"
 font-size="24" fill="#0F111D">J</text></svg>"""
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
GREETING = (f"Hi, I'm {TWIN_NAME + ', ' if TWIN_NAME else ''}Joseph's AI twin. "
            "Ask me about my work, how I think about brands, or how I got here.")
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": GREETING}]

with st.sidebar:
    st.markdown(
        '<div class="ks-side">'
        '<p class="ks-side-name">Joseph Digba</p>'
        '<p class="ks-side-role">Authority Brand Strategist, KraitiveSon</p>'
        "<p>I help experts build a clear brand around what they know, "
        "so they can help more people and grow their income over time.</p></div>",
        unsafe_allow_html=True,
    )
    with st.container(key="cta"):
        st.link_button("Email me about work", f"mailto:{EMAIL}", type="primary", use_container_width=True)
    st.link_button("See all my links", LINKTREE, use_container_width=True)
    st.markdown(
        f'<p class="ks-note">This is an AI twin. It answers from {len(twin.chunks)} notes I wrote '
        "and can still get things wrong. For anything important, email the real me.</p>",
        unsafe_allow_html=True,
    )
    if st.button("Start a new chat", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

with st.container(key="toprow", horizontal=True, horizontal_alignment="distribute",
                  vertical_alignment="center"):
    st.markdown('<span class="ks-tag">AI twin</span>', unsafe_allow_html=True, width="content")
    st.toggle("Dark mode", key="dark")

st.markdown(
    '<h1 class="ks-statement">Ask me about brands, design and how I got here.</h1>'
    '<p class="ks-intro"><strong>Joseph Digba</strong>, the Authority Brand Strategist behind '
    "KraitiveSon. My twin answers from my own notes, in my words. "
    f'Want to work together? <a href="mailto:{EMAIL}">Email me</a> or '
    f'<a href="{LINKTREE}" target="_blank">see all my links</a>.</p>'
    '<hr class="ks-rule">',
    unsafe_allow_html=True,
)


def show(role, content):
    with st.chat_message(role, avatar=TWIN_AVATAR if role == "assistant" else USER_AVATAR):
        if role == "user":
            st.markdown('<span class="ks-user"></span>', unsafe_allow_html=True)
        st.write(content)


for m in st.session_state.messages:
    show(m["role"], m["content"])

# Starter questions, only before the first message. A click is kept for one
# rerun so the buttons disappear before the answer starts.
pending = st.session_state.pop("pending", None)
if len(st.session_state.messages) == 1 and not pending:
    with st.container(key="starters"):
        for row in range(0, len(STARTERS), 2):  # rows of two, so phones keep the order
            for col, q in zip(st.columns(2), STARTERS[row:row + 2]):
                if col.button(q, key=f"starter-{q}", use_container_width=True):
                    st.session_state.pending = q
                    st.rerun()

question = st.chat_input("Ask me something...") or pending
if question:
    show("user", question)
    with st.chat_message("assistant", avatar=TWIN_AVATAR):
        with st.spinner("Thinking..."):
            # Send earlier turns (minus the greeting) as memory.
            answer = twin.reply(question, history=st.session_state.messages[1:])
        st.write(answer)
    st.session_state.messages += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    if len(st.session_state.messages) == 3:
        st.rerun()  # first question typed in the box: redraw without the starter buttons
