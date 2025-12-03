FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Install minimal system packages required to build some Python packages
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential libsqlite3-dev && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies (production)
# Use a slim requirements file to avoid bundling dev/test packages into the image
COPY requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

# Copy application source (including the internal SQLite DB)
COPY . /app

# Expose the port the Flask app runs on
EXPOSE 5000

# Run the Flask application
ENV FLASK_ENV=production
CMD ["python3", "app.py"]
