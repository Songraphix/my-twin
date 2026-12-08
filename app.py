"""
app.py - the web chat for your digital twin (Week 4.1: Streamlit).

Run on your laptop:   streamlit run app.py

Styled in the KraitiveSon brand (Midnight theme). Colours and fonts live in
.streamlit/config.toml; the extra touches are in BRAND_CSS below.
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

# Small round avatars drawn in the brand colours (Ember for the twin, Ink for the visitor).
TWIN_AVATAR = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="20" fill="#ED6C25"/>
<text x="20" y="28" text-anchor="middle" font-family="Georgia, serif" font-style="italic"
 font-size="24" fill="#0F111D">J</text></svg>"""
USER_AVATAR = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="20" fill="#262C3D"/>
<circle cx="20" cy="16" r="6" fill="#8D9AAB"/>
<path d="M9 32c2-6 6-9 11-9s9 3 11 9" fill="#8D9AAB"/></svg>"""

BRAND_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@500&display=swap');

:root {
  --midnight: #0F111D; --navy: #171C2A; --ink: #262C3D; --royal: #0F45DA;
  --electric: #0176FD; --blue400: #4A97FE; --ember: #ED6C25; --sky: #CDE4FF;
  --ivory: #F6F2EA; --slate300: #8D9AAB;
}

/* Quiet chrome: no coloured bar, no footer. */
header[data-testid="stHeader"] { background: transparent; }
footer { display: none; }
.block-container { max-width: 760px; padding-top: 2.5rem; padding-bottom: 5rem; }

/* Hero: the one loud thing on the page. */
.ks-tag {
  display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 13px;
  color: var(--sky); border: 1px solid var(--ink); border-radius: 999px; padding: 4px 12px;
}
.stMarkdown h1.ks-statement, .stMarkdown h1.ks-statement span {
  font-family: 'Instrument Serif', Georgia, serif !important; font-style: italic; font-weight: 400 !important;
  color: var(--ember) !important; font-size: clamp(40px, 7vw, 60px); line-height: 1.02;
  letter-spacing: -0.01em; padding: 0; margin: 16px 0 14px; max-width: 16ch;
}
.ks-statement [data-testid="stHeaderActionElements"] { display: none; }
.ks-intro { color: var(--slate300); font-size: 17px; line-height: 1.55; max-width: 52ch; margin: 0; }
.ks-intro strong { color: var(--ivory); font-weight: 700; }
.ks-intro a, .ks-side a { color: var(--blue400); text-underline-offset: 3px; }
.ks-rule { border: 0; border-top: 1px solid var(--ink); margin: 24px 0 4px; }

/* Starter questions. */
.st-key-starters button {
  background: var(--navy); color: var(--sky); border: 1px solid var(--ink);
  border-radius: 999px; min-height: 48px; justify-content: flex-start; text-align: left;
  transition: border-color .2s ease, color .2s ease;
}
.st-key-starters button:hover { border-color: var(--blue400); color: var(--ivory); }
.st-key-starters button p { font-size: 15px; }

/* Messages: the visitor's in a Royal bubble on the right, the twin's as plain text. */
[data-testid="stChatMessage"] { background: transparent; padding: 0.75rem 0; gap: 0.75rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 17px; line-height: 1.6; }
[data-testid="stChatMessage"]:has(.ks-user) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has(.ks-user) [data-testid="stChatMessageContent"] {
  flex: 0 1 auto; max-width: 85%; margin: 0 0 0 auto !important; background: var(--royal); color: var(--ivory);
  padding: 10px 16px; border-radius: 18px 18px 4px 18px;
}
.ks-user { display: none; }

/* Chat box. */
[data-testid="stChatInput"] > div { border-color: var(--ink); }
[data-testid="stChatInput"] > div:focus-within { border-color: var(--blue400); }

/* Sidebar. */
.ks-side .ks-side-name { font-weight: 700; font-size: 20px; color: var(--ivory); margin: 0; }
.ks-side .ks-side-role { color: var(--sky); font-size: 15px; margin: 2px 0 16px; }
.ks-side p { color: var(--slate300); font-size: 15px; line-height: 1.55; }
.st-key-cta a[kind="primary"], .st-key-cta a[data-testid="stBaseLinkButton-primary"] {
  color: var(--midnight) !important; font-weight: 700;
}
.ks-note { color: var(--slate300); font-size: 13px; line-height: 1.5; }

/* Keyboard focus stays visible everywhere. */
button:focus-visible, a:focus-visible {
  outline: 2px solid var(--blue400) !important; outline-offset: 2px;
}
@media (max-width: 640px) { .block-container { padding-top: 4.5rem; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
"""

st.set_page_config(
    page_title="Talk to Joseph Digba's AI twin | KraitiveSon",
    page_icon=":material/forum:",
    layout="centered",
)
st.markdown(BRAND_CSS, unsafe_allow_html=True)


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

st.markdown(
    '<span class="ks-tag">AI twin</span>'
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
