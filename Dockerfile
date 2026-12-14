FROM python:3.12.12-slim-bookworm

WORKDIR /opt/chiller
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 chiller
COPY app app
COPY migrations migrations
COPY scripts scripts
COPY tests tests
COPY alembic.ini .
USER chiller
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
