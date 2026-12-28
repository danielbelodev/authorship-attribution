import sys
from pathlib import Path

import numpy as np
import torch
from transformers import BertForSequenceClassification, BertTokenizer

MODEL_ORDNER = Path(__file__).resolve().parent.parent / "model"
sys.path.append(str(MODEL_ORDNER))
from data_utils import strip_signature

# Wird nur einmal beim Start geladen
PFAD = MODEL_ORDNER / "author_classification2" / "best"
tokenizer = BertTokenizer.from_pretrained(PFAD)
model = BertForSequenceClassification.from_pretrained(PFAD)
model.eval()
namen = np.load(PFAD / "classes.npy", allow_pickle=True)


def predict_author(text):
    text = strip_signature(text)
    eingabe = tokenizer(text, truncation=True, max_length=512, return_tensors="pt")
    with torch.no_grad():
        logits = model(**eingabe).logits[0]
    werte = torch.softmax(logits, dim=0).tolist()
    return dict(zip(namen, werte))