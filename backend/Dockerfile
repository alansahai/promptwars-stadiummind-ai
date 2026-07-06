# --- Build stage: install dependencies into a clean layer -------------------
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# --- Runtime stage: minimal image, non-root user -----------------------------
FROM python:3.11-slim
WORKDIR /app

RUN addgroup --system stadiummind && adduser --system --ingroup stadiummind stadiummind
COPY --from=builder /install /usr/local
COPY app ./app

USER stadiummind
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
