FROM python:3.13-slim
WORKDIR /app

# PyTorch nur für CPU, das spart mehrere GB
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY demo/requirements.txt demo/requirements.txt
RUN pip install --no-cache-dir -r demo/requirements.txt

COPY model/data_utils.py model/data_utils.py
COPY demo/ demo/

# Im Container muss der Server von außen erreichbar sein
ENV HOST=0.0.0.0
EXPOSE 7860
CMD ["python", "demo/app.py"]