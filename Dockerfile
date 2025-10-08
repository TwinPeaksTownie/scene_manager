FROM python:3.10-slim

WORKDIR /app
# Force rebuild - consolidated app.py version

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all application code
COPY . .

# Expose primary port (gameboy_hub merged into scene_server)
EXPOSE 7860

# Start all services via app.py
CMD ["python", "app.py"]