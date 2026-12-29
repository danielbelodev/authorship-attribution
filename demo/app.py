import os

import gradio as gr
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

from predict import predict_author

GRENZE = 0.3  # darunter gilt das Ergebnis als unsicher


def analysieren(text):
    if not text.strip():
        return {}, "Bitte zuerst einen Artikel einfügen."

    ergebnis = predict_author(text)
    if max(ergebnis.values()) < GRENZE:
        hinweis = "Das Modell ist unsicher. Vielleicht kennt es die Person oder das Thema nicht."
    else:
        hinweis = "Das Modell ist sich recht sicher, kann aber trotzdem falschliegen."
    return ergebnis, hinweis


# 1. Schnittstelle für andere Programme
app = FastAPI(title="Autorenerkennung")


class Artikel(BaseModel):
    text: str


@app.post("/predict")
def predict(artikel: Artikel):
    ergebnis, hinweis = analysieren(artikel.text)
    top5 = sorted(ergebnis.items(), key=lambda paar: paar[1], reverse=True)[:5]
    return {
        "autoren": [{"name": name, "wahrscheinlichkeit": round(wert, 3)} for name, wert in top5],
        "hinweis": hinweis,
    }


# 2. Webseite für Menschen
webseite = gr.Interface(
    fn=analysieren,
    inputs=gr.Textbox(lines=10, label="Artikel"),
    outputs=[
        gr.Label(num_top_classes=5, label="Wahrscheinlichste Autor:innen"),
        gr.Textbox(label="Hinweis"),
    ],
    title="Wer hat diesen Artikel geschrieben?",
)
app = gr.mount_gradio_app(app, webseite, path="/")

if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=7860)