FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV SUPPORTFLOW_DB_PATH=/app/data/supportflow.db

COPY pyproject.toml ./
COPY backend ./backend
COPY knowledge_base ./knowledge_base

RUN pip install --no-cache-dir fastapi "uvicorn[standard]" pydantic httpx httpx2 python-dotenv "mistralai>=3.14.0" google-genai

RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
