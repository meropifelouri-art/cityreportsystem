FROM python:3.12-slim

# Working directory inside the container.
WORKDIR /app

# Install the system dependency that the mariadb Python library needs.
RUN apt-get update && apt-get install -y libmariadb-dev gcc && rm -rf /var/lib/apt/lists/*

# Install the libraries first 
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy all code into the container.
COPY . ./

# Ports used by the apps (Flask 5000, Streamlit 8501).
EXPOSE 5000
EXPOSE 8501