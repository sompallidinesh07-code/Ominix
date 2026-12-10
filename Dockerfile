# Omnix — Streamlit app.
#
#   docker build -t omnix .
#   docker run -p 8501:8501 --env-file .env omnix
#
# Firebase sync needs the service account, which cannot come from env vars.
# Mount it when you want cloud storage:
#   -v "$PWD/.streamlit/secrets.toml:/app/.streamlit/secrets.toml:ro"
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Dependencies first so the image layer survives source edits.
COPY requirements.txt requirements-extras.txt ./
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
        "torch==2.15.0+cpu" \
    && pip install --no-cache-dir -r requirements.txt -r requirements-extras.txt

COPY . .

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.getenv('PORT', '8501'); urllib.request.urlopen(f'http://127.0.0.1:{port}/_stcore/health', timeout=3)"

CMD ["sh", "-c", "streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501}"]
