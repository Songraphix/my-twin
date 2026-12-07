#!/bin/sh
# deploy.sh - push this folder to one or more Hugging Face Spaces.
#
#   ./deploy.sh YOUR-USERNAME/my-twin-web YOUR-USERNAME/my-twin-whatsapp
#
# It copies the code into a fresh clone of each Space (never your .env),
# commits, and pushes. The Space rebuilds itself after every push.
# The first push asks for your Hugging Face username and an access token
# with "write" permission (huggingface.co/settings/tokens) as the password.
set -e

if [ $# -eq 0 ]; then
  echo "Usage: ./deploy.sh USERNAME/SPACE-NAME [USERNAME/OTHER-SPACE ...]"
  exit 1
fi

SRC="$(cd "$(dirname "$0")" && pwd)"
BASE="${HF_GIT_BASE:-https://huggingface.co/spaces}"
MESSAGE="${DEPLOY_MESSAGE:-Update twin}"

for SPACE in "$@"; do
  echo ""
  echo "==> Deploying to $SPACE"
  WORK="$(mktemp -d)"
  git clone --quiet "$BASE/$SPACE" "$WORK/space"
  # Copy everything except secrets, caches and git data.
  rsync -a --delete \
    --exclude ".git" --exclude ".env" --exclude ".venv" --exclude "venv" \
    --exclude "__pycache__" --exclude ".DS_Store" --exclude ".streamlit/secrets.toml" \
    "$SRC/" "$WORK/space/"
  cd "$WORK/space"
  git add -A
  if git diff --cached --quiet; then
    echo "    No changes for $SPACE"
  else
    git commit --quiet -m "$MESSAGE"
    git push --quiet
    echo "    Pushed. Watch it build: https://huggingface.co/spaces/$SPACE?logs=build"
  fi
  cd "$SRC"
  rm -rf "$WORK"
done
