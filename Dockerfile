FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Runtime libraries commonly required by ML and database packages.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install project dependencies.
COPY pyproject.toml ./
COPY requirements.txt* ./

RUN python -m pip install --upgrade pip && \
    if [ -f requirements.txt ]; then \
        pip install -r requirements.txt; \
    else \
        pip install .; \
    fi

# Copy application source and configuration.
COPY . .

# Create a non-root runtime user.
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/logs /app/data /app/artifacts && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000 8501

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]