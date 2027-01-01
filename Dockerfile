FROM python:3.12-slim-bookworm AS app
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir -e ".[dev]"
ENV PYTHONUNBUFFERED=1 FLIGHTOPS_DATA=/data
CMD ["bash"]

# The app plus Airflow, in its own environment so their dependencies can't clash.
FROM app AS airflow
ARG AIRFLOW_VERSION=3.4.1
RUN python -m venv /opt/airflow-venv \
    && /opt/airflow-venv/bin/pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" pytest \
       --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.12.txt"
# Last on the path: tasks must find the app's own python, flightops and dbt first.
ENV PATH="${PATH}:/opt/airflow-venv/bin" \
    AIRFLOW_HOME=/opt/airflow \
    AIRFLOW__CORE__DAGS_FOLDER=/app/orchestration/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=False
CMD ["airflow", "standalone"]
