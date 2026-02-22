FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential \
    && pip install --upgrade pip==23.3.2 setuptools==68.2.2 wheel \
    && rm -rf /var/lib/apt/lists/*

COPY inventory/requirements.txt .
# RUN pip install --no-cache-dir setuptools wheel
RUN pip install --no-cache-dir -r requirements.txt

COPY inventory/app ./app
COPY shared ./shared

ENV PYTHONPATH=/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]