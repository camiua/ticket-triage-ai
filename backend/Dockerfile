FROM ghcr.io/astral-sh/uv:0.11.26 AS uv

FROM python:3.12-slim
COPY --from=uv /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend ./backend
# T-1.11: Groq y TF-IDF reutilizan los clientes de ml/src, el prompt y train.csv.
COPY config ./config
COPY ml/__init__.py ./ml/__init__.py
COPY ml/src ./ml/src
COPY ml/prompts ./ml/prompts
COPY ml/data/processed/train.csv ./ml/data/processed/train.csv
COPY ml/data/demo ./ml/data/demo
RUN uv sync --frozen --no-dev

EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
