# WARAY · imagen para publicar la app con HTTPS (Hugging Face Spaces, Render, Railway, Google Cloud Run...).
# La plataforma pone el HTTPS; aquí solo corre el servidor en el puerto $PORT (7860 por defecto, el de HF Spaces).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=7860
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*  && useradd -m -u 1000 waray
WORKDIR /home/waray/app

COPY requirements-servidor.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements-servidor.txt

COPY --chown=waray:waray app ./app
# modelo final (= mejor envío de Kaggle): 18 U-Net + 16 LightGBM, ~320 MB
COPY --chown=waray:waray models/final ./models/final
USER waray

EXPOSE 7860
CMD ["python", "app/servidor.py"]
