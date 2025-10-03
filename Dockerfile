FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all application code
COPY . .

# Expose all service ports
EXPOSE 7860 7861 7862 7863

# Start all services
CMD ["sh", "-c", "python scene_server.py & python gameboy_hub.py & python agents/claude_agent.py & python agents/laura_agent.py & wait"]
