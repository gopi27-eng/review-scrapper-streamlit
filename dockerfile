# Assuming your base image is suitable (e.g., python:3.10-slim or similar)
# If you didn't provide a Dockerfile, this is a standard template for a Python Streamlit app.

# Use a stable Debian-based Python image
FROM python:3.10-slim

# Set the working directory
WORKDIR /app

# --- START: CRITICAL FIX FOR SELENIUM BROWSER BINARY (The most robust version) ---
# Install the minimal required dependencies for headless browser execution.
# This ensures that all necessary shared libraries for Chromium are present.
RUN apt-get update && apt-get install -y \
    wget \
    unzip \
    # Key dependencies for running headless mode:
    libnss3 \
    libxss1 \
    libatk-bridge2.0-0 \
    libgtk-3-0 \
    libasound2 \
    libgbm-dev \
    # Install the Chromium browser package
    chromium \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
    
# Set environment variable to point to the Chromium binary location
# This is crucial for Selenium/Chromedriver to find the browser executable.
ENV CHROME_BIN=/usr/bin/chromium
# --- END: CRITICAL FIX ---


# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Expose the Streamlit port
EXPOSE 8501

# Command to run the Streamlit application
CMD ["streamlit", "run", "app.py"]
