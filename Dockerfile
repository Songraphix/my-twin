# One image, two jobs. The MODE variable picks which one:
#   MODE=web       -> Streamlit chat page (default)
#   MODE=whatsapp  -> Flask webhook for Twilio
FROM python:3.11-slim

# Hugging Face runs containers as user 1000
RUN useradd -m -u 1000 user
USER user
ENV PATH=/home/user/.local/bin:$PATH
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user . .

EXPOSE 7860
CMD ["sh", "start.sh"]
