# Airflow-DAG

`dags/article_crawler_dag.py` läuft täglich um 23:30 UTC und hat zwei Schritte:

1. **crawl_articles** lädt die Artikel des Tages und hängt sie an `data/articles_today.csv` an.
2. **import_to_database** importiert neue Artikel in MySQL. Schon vorhandene URLs werden übersprungen.

## Einrichten

1. Airflow (ab 2.4) nach der [offiziellen Anleitung](https://airflow.apache.org/docs/apache-airflow/stable/installation/index.html) installieren.
2. In derselben Umgebung die Pakete aus dem Abschnitt „Crawler & Datenbank“ in `requirements.txt` installieren. Verlangt Airflow eine ältere SQLAlchemy-Version, braucht das Projekt eine eigene Umgebung.
3. Datenbank mit `database/schema.sql` anlegen und `DB_URL` setzen (siehe `.env.example`).
4. Airflow auf den DAG-Ordner zeigen lassen:

   ```bash
   export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)/airflow/dags"
   ```

Liegt der DAG in einem anderen Ordner, muss `PROJECT_DIR` auf den Projektordner zeigen.
