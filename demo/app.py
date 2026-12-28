import gradio as gr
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


gr.Interface(
    fn=analysieren,
    inputs=gr.Textbox(lines=10, label="Artikel"),
    outputs=[
        gr.Label(num_top_classes=5, label="Wahrscheinlichste Autor:innen"),
        gr.Textbox(label="Hinweis"),
    ],
    title="Wer hat diesen Artikel geschrieben?",
).launch()