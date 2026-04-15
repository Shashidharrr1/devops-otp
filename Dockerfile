# Use official Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies (needed for some Python libraries)
RUN apt-get update && apt-get install -y \
    gcc \
    libmariadb-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose the port Flask runs on
EXPOSE 5001

# Set environment variables for Flask
ENV FLASK_APP=python/app.py
ENV PYTHONUNBUFFERED=1

# Run the app using gunicorn for production
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "python.app:app"]
