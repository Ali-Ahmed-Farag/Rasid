FROM python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    HOME=/tmp \
    HF_HOME=/models \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    OMP_THREAD_LIMIT=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr=5.5.0-1+b1 \
        tesseract-ocr-ara=1:4.1.0-2 \
        tesseract-ocr-eng=1:4.1.0-2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.lock.txt ./

RUN python -m pip install --no-cache-dir \
        -r requirements-runtime.lock.txt \
    && python -m pip check

COPY rasid_ai/ ./rasid_ai/
COPY prompts/ ./prompts/
COPY openapi.yaml ./
COPY drafts/1.1.0-draft/openapi.yaml ./drafts/1.1.0-draft/

USER 10001:10001

EXPOSE 8000

CMD ["python", "-B", "-m", "rasid_ai"]
