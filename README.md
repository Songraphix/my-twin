---
title: My Digital Twin
emoji: 🤖
colorFrom: indigo
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# My Digital Twin

An AI twin built in the ATF AI School digital twin course.

- `twin.py` the brain: persona, notes (RAG), memory, guardrails
- `app.py` the web chat (Streamlit)
- `webhook.py` the WhatsApp and Telegram bot (Meta Cloud API, Telegram, or Twilio)
- `persona.md` and `knowledge/` who the twin is and what it knows

## Where it runs (free)

- Web chat: Streamlit Community Cloud, main file `app.py`.
- WhatsApp and Telegram: Render service `my-twin-bot`, from `render.yaml`.
- Web chat on your own domain: Render service `my-twin-web` (same `app.py`), also from `render.yaml`.

Every `git push` to `main` redeploys all of them. Secrets live in each host's settings, never in this repo.

The block at the top of this file is only for Hugging Face Spaces (Docker, needs a paid plan since 2026), with `deploy.sh`, `Dockerfile` and `start.sh`.
