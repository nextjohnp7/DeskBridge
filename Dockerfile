# DeskBridge Dockerfile
#
# Build:
#   docker build -t deskbridge .
#
# Run CLI:
#   docker run --rm deskbridge python deskbridge.py wrappers
#
# Run CLI-Hub:
#   docker run -p 5000:5000 deskbridge python hub/run_production.py

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create logs and reports directories
RUN mkdir -p logs reports

# Default command
CMD ["python", "deskbridge.py", "wrappers"]
