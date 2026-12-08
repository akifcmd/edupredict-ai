FROM python:3.12-slim

WORKDIR /srv/edupredict-ai

RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend ./backend
COPY ml ./ml
COPY database ./database

ENV PYTHONPATH=/srv/edupredict-ai:/srv/edupredict-ai/backend
WORKDIR /srv/edupredict-ai/backend

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
