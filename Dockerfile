FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS app
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DOCKSUNO_MODE=cloud DOCKSUNO_STATIC_DIR=/app/frontend/dist
COPY backend/ /app/backend/
RUN pip install --no-cache-dir uv==0.13.7 && uv sync --project /app/backend --frozen --no-dev --no-editable
ENV PATH="/app/backend/.venv/bin:$PATH"
COPY --from=ui /ui/dist /app/frontend/dist
RUN useradd --create-home --uid 10001 docksuno
USER docksuno
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn docksuno.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
