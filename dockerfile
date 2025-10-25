# 1. Base Image: Use a lightweight official Python image
# Python 3.11 is modern and stable
FROM python:3.11-slim

# 2. Set Environment Variables
# Ensures Python output is sent directly to the terminal/logs (good for debugging)
ENV PYTHONUNBUFFERED 1
# Set the port the Streamlit application will listen on (Default Streamlit port)
ENV STREAMLIT_SERVER_PORT=8501
ENV PORT=8501

# 3. Set Working Directory inside the container
WORKDIR /app

# 4. Copy and Install Dependencies
# Copy only requirements.txt first. This step is cached, speeding up future builds.
COPY requirements.txt /app/

# --- START: Added Step to Install System Build Tools AND Chromium Dependencies ---
# This single layer installs C-compilers (for psycopg2) AND Chromium (for Selenium)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    # Dependencies for psycopg2 (PostgreSQL C extensions)
    build-essential \
    libpq-dev \
    # Dependencies for Selenium/Chromium Driver to fix Status 127 error
    chromium \
    libnss3 \
    libxss1 \
    libappindicator3-1 \
    fonts-liberation && \
    # Critical: Cleanup to keep image size small
    rm -rf /var/lib/apt/lists/*
# --- END: Added System Build Tools AND Chromium Dependencies ---

# Install all necessary Python packages (Streamlit, scikit-learn, etc.)
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy Application Code
# Copy the rest of the project files (src/, .env, main_app.py, etc.) into the container
COPY . /app/

# 6. Expose Port
# Inform Docker that the container will listen on the Streamlit default port
EXPOSE 8501

# 7. Startup Command
# This command is executed when the container starts.
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.enableCORS", "false"]
