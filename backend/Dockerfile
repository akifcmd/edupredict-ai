FROM python:3.12-slim

WORKDIR /srv/edupredict-ai

RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend ./backend
COPY ml ./ml
COPY database ./database

ENV PYTHONPATH=/srv/edupredict-ai:/srv/edupredict-ai/backend

RUN mkdir -p /srv/edupredict-ai/ml/saved_models /srv/edupredict-ai/ml/datasets/uploaded \
    && python -m ml.training.train_models \
    && chmod -R 777 /srv/edupredict-ai/ml

WORKDIR /srv/edupredict-ai/backend

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
