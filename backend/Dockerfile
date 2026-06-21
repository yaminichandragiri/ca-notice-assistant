FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (required for some PDF/OCR libs later)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create uploads directory
RUN mkdir -p /app/uploads

COPY . /app/backend

# The app is imported as `backend.main`, so our PYTHONPATH needs to include /app
ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
