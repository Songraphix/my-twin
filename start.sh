#!/bin/sh
# Hugging Face sends traffic to port 7860.
PORT="${PORT:-7860}"
if [ "$MODE" = "whatsapp" ]; then
  echo "Starting WhatsApp webhook on port $PORT"
  # one worker so every message shares the same chat memory
  exec gunicorn webhook:app --bind "0.0.0.0:$PORT" --workers 1 --threads 4 --timeout 30
else
  echo "Starting web chat on port $PORT"
  exec streamlit run app.py --server.port "$PORT" --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false
fi
