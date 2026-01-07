# Build stage for frontend
FROM node:20-alpine AS frontend-builder

WORKDIR /app/admin-ui

# Copy package files
COPY admin-ui/package*.json ./

# Install dependencies
RUN npm install

# Copy source
COPY admin-ui/ ./

# Build
RUN npm run build


# Python backend
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Copy built frontend
COPY --from=frontend-builder /app/admin-ui/dist ./admin-ui/dist

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Run application
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
