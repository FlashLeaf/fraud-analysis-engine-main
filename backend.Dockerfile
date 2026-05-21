FROM python:3.10-slim

WORKDIR /app
ENV PYTHONPATH=/app

COPY requirements.txt .

RUN apt-get update && apt-get install -y libpq-dev gcc && \
    pip install --default-timeout=100 --no-cache-dir -r requirements.txt && \
    apt-get purge -y gcc && apt-get autoremove -y

COPY . .

CMD ["uvicorn", "src.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
