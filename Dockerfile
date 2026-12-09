FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install CA certificates for TiDB Cloud TLS, Mailtrap STARTTLS, and Cloudinary HTTPS
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy application source
COPY . /app

# Render injects $PORT (default 10000); local Docker defaults to 80
EXPOSE 10000

CMD ["python", "-u", "server.py"]
