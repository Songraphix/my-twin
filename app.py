"""
app.py - the web chat for your digital twin (Week 4.1: Streamlit).

Run on your laptop:   streamlit run app.py
"""

import os

import streamlit as st

from twin import DigitalTwin

st.set_page_config(page_title="My Digital Twin", page_icon="🤖", layout="centered")


@st.cache_resource  # load the persona and notes once, not on every rerun (Week 4.2)
def get_twin():
    return DigitalTwin()


twin = get_twin()
TWIN_NAME = os.getenv("TWIN_NAME", "my digital twin")

# Optional lock: set APP_PASSWORD in your secrets to keep the web chat private.
password = os.getenv("APP_PASSWORD", "")
if password and not st.session_state.get("unlocked"):
    st.title("🔒 Private twin")
    if st.text_input("Password", type="password") == password:
        st.session_state.unlocked = True
        st.rerun()
    st.stop()

# Session state: the chat history survives Streamlit's top-to-bottom reruns.
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": f"Hi, I'm {TWIN_NAME}. Ask me anything about my work."}
    ]

with st.sidebar:
    st.header("About")
    st.write(f"An AI twin. It answers from {len(twin.chunks)} notes and can still make mistakes.")
    st.metric("Messages", len(st.session_state.messages))
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

st.title(f"🤖 Chat with {TWIN_NAME}")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

if question := st.chat_input("Type your message..."):
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            # Send earlier turns (minus the greeting) as memory.
            answer = twin.reply(question, history=st.session_state.messages[1:])
        st.write(answer)
    st.session_state.messages += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
