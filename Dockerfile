FROM python:3.11-slim

WORKDIR /app

# Dependencias básicas
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia código
COPY app ./app

# Carpeta para output (gráficos, CSVs, etc)
RUN mkdir -p /app/output

ENV PYTHONPATH=/app

CMD ["python", "-m", "app.main"]
