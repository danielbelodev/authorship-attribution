# Tracing Linguistic Fingerprints: AI-Based Authorship Attribution

Kann ein Sprachmodell erkennen, **wer** einen Zeitungsartikel geschrieben hat?

Für unsere Diplomarbeit haben wir rund 200.000 Artikel von [derStandard.at](https://www.derstandard.at) gesammelt und ein deutsches BERT-Modell darauf trainiert, die Autorin oder den Autor eines Textes vorherzusagen.

Diplomarbeit an der HTL Hallein (Wirtschaftsingenieure – Betriebsinformatik), 2024/25, bewertet mit **Sehr gut**.
Team: Daniel Belogrivov und Leon Weber

## Ergebnis

**65,1 % Test-Accuracy** nach drei Epochen (53,0 % → 61,3 % → 65,1 %).

| | |
|---|---|
| Modell | `bert-base-german-cased`, Fine-Tuning für Sequence Classification |
| Daten | ca. 212.000 Artikel-Autor-Paare, nur Autor:innen mit mindestens 10 Artikeln |
| Split | 80/20 pro Autor:in, kein Artikel ist gleichzeitig in Training und Test |
| Training | 3 Epochen, Learning Rate 5e-5, Batch Size 8, Mixed Precision, ca. 5,5 h auf einer GPU |

Der vollständige Trainingslauf steht in [`notebooks/training_original.ipynb`](notebooks/training_original.ipynb).

### Je mehr Artikel, desto besser

![Accuracy pro Autor:in im Verhältnis zur Artikelanzahl](results/accuracy_vs_article_count.png)

Mit vielen Artikeln pro Person wird die Erkennung stabiler, bei wenigen schwankt sie stark.
Die Grafik stammt aus der Diplomarbeit und wurde **über alle Artikel inklusive Trainingsdaten** berechnet, obwohl „Testdaten“ darübersteht. Die Werte sind daher höher als auf dem Testset allein.

### Was man über die 65,1 % wissen muss

Viele Artikel enden mit einer Signatur wie „(Name, 21.8.2024)“. Beim ursprünglichen Training war sie noch im Text, das Modell konnte den Namen also teilweise ablesen, statt den Stil zu lernen. `model/data_utils.py` entfernt die Signatur inzwischen, ein neues Training damit steht noch aus.

## Aufbau

```
derStandard-Sitemaps → Crawler → CSV → MySQL → BERT-Training → Auswertung
                       └── täglich mit Airflow ──┘
```

```
├── crawler/derstandard.py          Artikel sammeln (Archiv oder nur heute)
├── database/
│   ├── schema.sql                  MySQL-Schema (Artikel, Autor:innen, n:m-Zuordnung)
│   └── import_articles.py          CSV → MySQL
├── airflow/dags/                   täglicher Lauf: crawlen und importieren
├── model/
│   ├── data_utils.py               Daten laden, Signatur entfernen, Train/Test-Split
│   ├── train.py                    Fine-Tuning
│   ├── evaluate.py                 Auswertung auf dem Testset und Grafiken
│   └── experiments/                Vorhersage für lange Texte in mehreren Abschnitten
├── notebooks/                      Original-Notebook mit Trainings-Output
└── results/                        Grafiken aus der Diplomarbeit
```

**Technik:** Python, PyTorch, Hugging Face Transformers, scikit-learn, MySQL, SQLAlchemy, Apache Airflow, BeautifulSoup

## Selbst ausführen

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Datenbank anlegen und Zugangsdaten setzen
mysql -u root -p < database/schema.sql
export DB_URL="mysql+mysqlconnector://root:PASSWORT@localhost:3306/diplomarbeit"

# Artikel sammeln und importieren
python crawler/derstandard.py archive --start-year 2013
python database/import_articles.py data/articles.csv

# Trainieren und auswerten (GPU empfohlen)
cd model
python train.py
python evaluate.py
```

Artikel und trainiertes Modell sind nicht im Repository: Das Urheberrecht an den Texten liegt bei derStandard, und das Modell ist zu groß für Git.

## Nächste Schritte

- Ohne Signatur neu trainieren und die Accuracy vergleichen
- Vergleich mit einer einfachen Baseline (Character-n-Grams + Logistic Regression)
- Lange Artikel in mehrere Abschnitte teilen, statt nach 512 Tokens abzuschneiden
