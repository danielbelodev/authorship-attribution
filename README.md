# Tracing Linguistic Fingerprints: AI-Based Authorship Attribution

Kann ein Sprachmodell erkennen, **wer** einen Zeitungsartikel geschrieben hat?

Für unsere Diplomarbeit haben wir rund 200.000 Artikel von [derStandard.at](https://www.derstandard.at) gesammelt und ein deutsches BERT-Modell darauf trainiert, die Autorin oder den Autor eines Textes vorherzusagen.

Diplomarbeit an der HTL Hallein (Wirtschaftsingenieure – Betriebsinformatik), 2024/25, bewertet mit **Sehr gut**.
Team: Daniel Belogrivov und Leon Weber

## Ergebnis

**60,2 % Test-Accuracy** nach drei Epochen (46,9 % → 56,0 % → 60,2 %).

In der Diplomarbeit waren es 65,1 %. Damals standen die Namen der Autor:innen aber teilweise noch im Text. Nach der Abgabe habe ich das behoben und neu trainiert.

| | |
|---|---|
| Modell | `bert-base-german-cased`, Fine-Tuning für Sequence Classification |
| Daten | ca. 216.000 Artikel-Autor-Paare, nur Autor:innen mit mindestens 10 Artikeln |
| Split | 80/20 pro Autor:in, kein Artikel ist gleichzeitig in Training und Test |
| Training | 3 Epochen, Learning Rate 5e-5, Batch Size 8, Mixed Precision, ca. 2,3 h auf einer RTX 4070 Super |

Der ursprüngliche Trainingslauf aus der Diplomarbeit (65,1 %) steht in [`notebooks/training_original.ipynb`](notebooks/training_original.ipynb).

### Je mehr Artikel, desto besser

![Accuracy pro Autor:in im Verhältnis zur Artikelanzahl](results/accuracy_vs_article_count.png)

Mit vielen Artikeln pro Person wird die Erkennung stabiler, bei wenigen schwankt sie stark. Ab etwa 300 Testartikeln pendelt sich der Trend bei rund 75 % ein. Ausgewertet wurden nur Testdaten.

### Was man über die 60,2 % wissen muss

Viele Artikel enden mit einer Signatur wie „(Name, 21.8.2024)“. `model/data_utils.py` entfernt sie vor dem Training, damit das Modell den Namen nicht ablesen kann. In einzelnen Texten kann ein Name trotzdem noch vorkommen. Außerdem lernt das Modell vermutlich nicht nur den Stil, sondern auch typische Themen.

## Aufbau

```
derStandard-Sitemaps → Crawler → CSV → MySQL → BERT-Training → Auswertung → Demo
                       └───── täglich ─────┘
                             (Airflow)
```

```
├── crawler/derstandard.py          Artikel sammeln (Archiv oder nur heute)
├── database/
│   ├── schema.sql                  MySQL-Schema (Artikel, Autor:innen, n:m-Zuordnung)
│   ├── filter_csv.py               Artikel ohne Autor:in weglassen
│   └── import_articles.py          CSV → MySQL
├── airflow/dags/                   täglicher Lauf: crawlen und importieren
├── model/
│   ├── data_utils.py               Daten laden, Signatur entfernen, Train/Test-Split
│   ├── train.py                    Fine-Tuning
│   ├── evaluate.py                 Auswertung auf dem Testset und Grafiken
│   └── experiments/                Vorhersage für lange Texte in mehreren Abschnitten
├── demo/
│   ├── app.py                      Webseite (Gradio) und Schnittstelle (FastAPI)
│   ├── predict.py                  Modell laden und Autor:innen vorhersagen
│   └── requirements.txt            Pakete für den Container
├── Dockerfile                      Demo als Container
├── notebooks/                      Original-Notebook mit Trainings-Output
└── results/                        Grafiken der Auswertung
```

**Technik:** Python, PyTorch, Hugging Face Transformers, scikit-learn, MySQL, SQLAlchemy, Apache Airflow, BeautifulSoup, Gradio, FastAPI, Docker

## Selbst ausführen

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Datenbank anlegen und Zugangsdaten setzen
mysql -u root -p < database/schema.sql
export DB_URL="mysql+mysqlconnector://root:PASSWORT@localhost:3306/diplomarbeit?charset=utf8mb4&collation=utf8mb4_unicode_ci"

# Artikel sammeln, filtern und importieren
python crawler/derstandard.py archive --start-year 2013
python database/filter_csv.py
python database/import_articles.py data/articles_mit_autor.csv

# Trainieren und auswerten (GPU empfohlen)
cd model
python train.py
python evaluate.py
```

Artikel und trainiertes Modell sind nicht im Repository: Das Urheberrecht an den Texten liegt bei derStandard, und das Modell ist zu groß für Git.

## Demo

Webseite und Schnittstelle, die zu einem Artikel die fünf wahrscheinlichsten Autor:innen anzeigen. Bei niedrigen Werten weist die Demo darauf hin, dass das Modell unsicher ist.

Voraussetzung ist ein trainiertes Modell unter `model/author_classification2/best` (siehe oben). Dann im Hauptordner:

```bash
docker build -t autorenerkennung .
docker run --rm -p 127.0.0.1:7860:7860 -v "$PWD/model/author_classification2/best:/app/model/author_classification2/best:ro" autorenerkennung
```

- Webseite: http://127.0.0.1:7860
- Schnittstelle: http://127.0.0.1:7860/docs

## Nächste Schritte

- Vergleich mit einer einfachen Baseline (Character-n-Grams + Logistic Regression)
- Lange Artikel in mehrere Abschnitte teilen, statt nach 512 Tokens abzuschneiden
