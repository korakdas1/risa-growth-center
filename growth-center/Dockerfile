# Growth Center container. The SQLite workspaces live in /data: mount a persistent disk/volume there,
# or every restart starts from the seed again. One process only (SQLite + an in-process lock).
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GC_DATA_DIR=/data GC_ISOLATE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /data
# shortcut: runs as root because Railway/Render mount volumes root-owned; switch to a non-root user with a chown'd volume if your host allows it
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
