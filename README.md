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
- `sources.txt` your own pages on the web: what to read weekly and where live search may look
- `sync_site.py` reads those pages into `knowledge/website.md` (GitHub Actions runs it every Monday)

## What it can do beyond your notes

- **Your website, kept fresh.** `sync_site.py` reads the `site:` pages in `sources.txt` (the whole sitemap if there is one) into `knowledge/website.md`. The `Sync website` workflow runs it every Monday at 06:00 UTC, or by hand from the Actions tab, and commits only when the text changed. That push redeploys the twin.
- **Live search of your own pages.** With `TAVILY_API_KEY` set, the model may call `search_my_pages` when the notes don't cover a question (a new video, post or event). Only results whose link starts with a `search:` line in `sources.txt` are used, and the twin shares the link. No key, no search.
- **Your latest YouTube videos.** The `youtube_feed:` line in `sources.txt` (your channel id) lets the model call `latest_youtube_videos`, which reads YouTube's free channel feed live, with dates. No key needed. Web search can't be relied on for this: small channels barely show up in it.
- **Logs.** Every search prints `[search] 'query': N results, M from your own pages` and every feed read prints `[youtube] N videos` in the Render or Streamlit logs.
- **Images.** People can add a photo or screenshot: the paperclip in the web chat, or a photo on Telegram or WhatsApp. A Groq vision model (`VISION_MODEL`, default `qwen/qwen3.8-27b`) describes it, and the twin answers in your voice. Free tier: about 1,000 images a day, but only 3 to 4 a minute.

## Where it runs (free)

- Web chat: Streamlit Community Cloud, main file `app.py`.
- WhatsApp and Telegram: Render service `my-twin-bot`, from `render.yaml`.
- Web chat on your own domain: Render service `my-twin-web` (same `app.py`), also from `render.yaml`.

Every `git push` to `main` redeploys all of them. Secrets live in each host's settings, never in this repo.

The block at the top of this file is only for Hugging Face Spaces (Docker, needs a paid plan since 2026), with `deploy.sh`, `Dockerfile` and `start.sh`.
