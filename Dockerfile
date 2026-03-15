# Dockerfile for FastAPI Backend
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for any C-based builds if needed (like PyMuPDF)
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python requirements
COPY requirements.txt .
# Install uvicorn explicitly since it's used in startup
RUN pip install --no-cache-dir -r requirements.txt

# Copy all files
COPY . .

# Create the data directory for SQLite
RUN mkdir -p /app/data

# Environment Defaults for Production
ENV DECK_DB_PATH=/app/data/deck_engine.db
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Command to run FastAPI
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
