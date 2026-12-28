import os
import torch
from torch.utils.data import DataLoader
from transformers import BertTokenizer, BertForSequenceClassification
from data_utils import TextDataset, load_articles, split_by_author
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# Gleiche Daten + gleicher Split wie in train.py -> ausgewertet wird NUR das Testset
df_all = load_articles()
_, df, label_encoder = split_by_author(df_all)

# Tokenizer & Modell laden
checkpoint_path = os.getenv("CHECKPOINT_PATH", "./author_classification2/best")
model = BertForSequenceClassification.from_pretrained(checkpoint_path)
tokenizer = BertTokenizer.from_pretrained(checkpoint_path)

# Dataset und DataLoader
dataset = TextDataset(df['content'], df['author_id'], tokenizer)
dataloader = DataLoader(dataset, batch_size=8)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()

all_preds = []

with torch.no_grad():
    for batch in tqdm(dataloader, desc="Predicting"):  # Fortschrittsbalken
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)

        with torch.autocast(device_type=device.type, enabled=device.type == 'cuda'):  # Mixed Precision nur mit GPU
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            preds = torch.argmax(outputs.logits, axis=1)

        all_preds.extend(preds.cpu().tolist())  # Vorhersagen sammeln

# DataFrame mit Ergebnissen
df['predicted'] = all_preds

# Accuracy pro Autor
df['correct'] = (df['author_id'] == df['predicted']).astype(int)
acc_per_author = df.groupby('author_id')['correct'].mean()
article_count = df.groupby('author_id').size()


# 1. Plot: Accuracy vs. Artikelanzahl mit Moving Average
plt.figure(figsize=(10, 6))
plt.scatter(article_count, acc_per_author, s=10, alpha=0.6)

# Trendlinie als Moving Average (sortierte Werte)
sorted_counts = article_count.sort_values()
sorted_acc = acc_per_author[sorted_counts.index]

window = 15
rolling_avg = sorted_acc.rolling(window=window, min_periods=1).mean()
plt.plot(sorted_counts.values, rolling_avg.values, color='red', label='Trend', linewidth=2)

plt.title("Genauigkeit vs. Anzahl der Artikel pro Autor (Testdaten)")
plt.xlabel("Anzahl der Artikel pro Autor im Testdatensatz")
plt.ylabel("Genauigkeit")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "accuracy_vs_article_count.png"), dpi=300)
plt.show()

# 2. Plot: Confusion Matrix für die Autoren mit den meisten Testartikeln
# ≥140 Testartikel entspricht ca. ≥700 Artikeln insgesamt (20 % Testanteil)
MIN_TEST_ARTICLES = 140
author_counts = df['author_id'].value_counts()
valid_authors = author_counts[author_counts >= MIN_TEST_ARTICLES].index
df_filtered = df[df['author_id'].isin(valid_authors)].copy()

# Encoding der Autoren
unique_authors = sorted(df_filtered['author_id'].unique())
encoding_map = {author_id: f"A{i+1}" for i, author_id in enumerate(unique_authors)}
df_filtered['true_encoded'] = df_filtered['author_id'].map(encoding_map)
df_filtered['pred_encoded'] = df_filtered['predicted'].map(encoding_map)

# Vorhersagen außerhalb dieser Autoren haben kein Kürzel und fallen aus der Matrix heraus
df_filtered = df_filtered.dropna(subset=['true_encoded', 'pred_encoded'])

# Confusion Matrix
cm = confusion_matrix(
    df_filtered['true_encoded'],
    df_filtered['pred_encoded'],
    labels=list(encoding_map.values()),
    normalize='true'
)

# Plot
plt.figure(figsize=(12, 10))
sns.heatmap(
    cm,
    cmap="rocket",
    cbar=True,
    square=True,
    xticklabels=list(encoding_map.values()),
    yticklabels=list(encoding_map.values()),
    vmin=0, vmax=1  # Farblegende geht von 0 (schlecht) bis 1 (perfekt)
)

plt.xlabel("Vorhergesagter Autor", fontsize=10)
plt.ylabel("Tatsächlicher Autor", fontsize=10)
plt.xticks(rotation=90, fontsize=6)
plt.yticks(rotation=0, fontsize=6)
plt.title(f"Normierte Confusion Matrix (Autoren ≥ {MIN_TEST_ARTICLES} Testartikel)", fontsize=12)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "normalized_confusion_matrix.png"), dpi=300)
plt.show()

# 3. Plot: Accuracy je Autor (gleiche Autoren wie in der Confusion Matrix)
df_filtered = df[df['author_id'].isin(valid_authors)].copy()
accuracy_per_author = (
    df_filtered.groupby('author_id')['correct']
    .mean()
    .reset_index(name='accuracy')
)

# Namen über den LabelEncoder holen: author_id ist der Klassen-Index des Modells, NICHT authors.id aus der DB
accuracy_with_names = accuracy_per_author.copy()
accuracy_with_names['name'] = label_encoder.inverse_transform(accuracy_with_names['author_id'])
accuracy_with_names = accuracy_with_names.sort_values("name")

print(f"Test-Accuracy gesamt: {df['correct'].mean():.3f} ({len(df)} Testartikel, {df['author_id'].nunique()} Autoren)")

# Dynamische Schriftgröße
num_authors = len(accuracy_with_names)
fontsize = 8 if num_authors > 80 else 7 if num_authors > 40 else 9

# Plot
plt.figure(figsize=(16, 6))
plt.bar(accuracy_with_names['name'], accuracy_with_names['accuracy'], color="mediumseagreen")
plt.xticks(rotation=90, fontsize=fontsize)
plt.yticks(fontsize=8)
plt.ylim(0, 1.05)
plt.xlabel("Autor", fontsize=10)
plt.ylabel("Accuracy", fontsize=10)
plt.title(f"Accuracy pro Autor (≥ {MIN_TEST_ARTICLES} Testartikel)", fontsize=12)
plt.grid(axis='y', linestyle='--', alpha=0.5)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "accuracy_per_author_named_barchart.png"), dpi=300)
plt.show()
