import gradio as gr
from predict import predict_author

gr.Interface(
    fn=predict_author,
    inputs=gr.Textbox(lines=10, label="Artikel"),
    outputs=gr.Label(num_top_classes=5, label="Wahrscheinlichste Autor:innen"),
).launch()