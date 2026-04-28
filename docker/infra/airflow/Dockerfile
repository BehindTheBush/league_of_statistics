# Dockerfile para Apache Airflow 3
# ==================================
FROM apache/airflow:3.0.1-python3.11

USER root

# Instalar dependências do sistema
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        curl \
        default-jre-headless \
    && apt-get autoremove -yqq --purge \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# Instalar providers e dependências Python
# Nota: pyproject.toml copiado do contexto de build (docker-compose)
COPY pyproject.toml /tmp/pyproject.toml
RUN pip install --no-cache-dir /tmp/
