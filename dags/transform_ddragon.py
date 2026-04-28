

from datetime import datetime

from airflow import DAG


with DAG(
    dag_id="transform_ddragon",
    start_date=datetime(2024, 6, 1),
)