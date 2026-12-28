"""Täglicher Lauf: heutige derStandard-Artikel crawlen und in MySQL importieren."""
import os
import subprocess
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_DIR = os.getenv('PROJECT_DIR', os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
CSV_PATH = os.path.join(PROJECT_DIR, 'data', 'articles_today.csv')


def run_script(*args):
    """Startet ein Skript im Projektordner. Bei einem Fehler schlägt auch der Airflow-Task fehl."""
    result = subprocess.run([sys.executable, *args], cwd=PROJECT_DIR, capture_output=True, text=True)
    print(result.stdout)
    print(result.stderr)
    result.check_returncode()


with DAG(
    'article_crawler',
    description='Artikel von derStandard crawlen und in MySQL importieren',
    # Kurz vor Tagesende (UTC), damit die Artikel des ganzen Tages dabei sind
    schedule='30 23 * * *',
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args={'owner': 'airflow', 'retries': 1, 'retry_delay': timedelta(minutes=5)},
) as dag:
    crawl_task = PythonOperator(
        task_id='crawl_articles',
        python_callable=run_script,
        op_args=['crawler/derstandard.py', 'today', '--csv', CSV_PATH],
    )
    import_task = PythonOperator(
        task_id='import_to_database',
        python_callable=run_script,
        op_args=['database/import_articles.py', CSV_PATH],
    )
    crawl_task >> import_task
