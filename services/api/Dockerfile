FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt

COPY core ./core
COPY server ./server
COPY app/configs ./app/configs
COPY app/assets/data ./app/assets/data

EXPOSE 8090

# Strictly 1 worker: active game rounds (_RUNS) are kept in process memory.
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8090", "--workers", "1"]
