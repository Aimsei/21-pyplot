# Image dédiée au moteur d'embeddings local (100 % offline au runtime).
# Tout téléchargement de modèle open-weights s'effectue EXCLUSIVEMENT durant `docker build`.
FROM python:3.12-slim

ARG BUILD_CONFIG_FILE=config/build/build.yaml

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    BUILD_CONFIG_PATH=/app/config/build.yaml

WORKDIR /app

# Copie de la configuration BUILD figée dans l'image
COPY ${BUILD_CONFIG_FILE} /app/config/build.yaml
COPY backend/embeddings_server/ /app/

# Installation conditionnelle selon `embedding.provider` dans build.yaml
RUN pip install --upgrade pip \
    && pip install fastapi>=0.115.0 uvicorn>=0.32.0 pydantic>=2.10.0 pyyaml>=6.0.2 \
    && PROVIDER=$(python -c "import yaml; print(yaml.safe_load(open('/app/config/build.yaml'))['embedding']['provider'])") \
    && DEVICE=$(python -c "import yaml; print(yaml.safe_load(open('/app/config/build.yaml'))['embedding']['device'])") \
    && CACHE_DIR=$(python -c "import yaml; print(yaml.safe_load(open('/app/config/build.yaml'))['embedding']['cache_dir'])") \
    && mkdir -p "${CACHE_DIR}" \
    && if [ "${PROVIDER}" = "fastembed" ]; then \
         pip install "fastembed>=0.4.2"; \
       elif [ "${PROVIDER}" = "sentence_transformers" ]; then \
         if [ "${DEVICE}" = "cpu" ]; then \
           pip install --index-url https://download.pytorch.org/whl/cpu torch \
           && pip install "sentence-transformers>=3.3.0"; \
         else \
           pip install "sentence-transformers>=3.3.0"; \
         fi; \
       elif [ "${PROVIDER}" = "hash_local" ]; then \
         echo "Using zero-download hash_local embedding provider"; \
       else \
         echo "Unsupported embedding provider: ${PROVIDER}" >&2 && exit 1; \
       fi

RUN CACHE_DIR=$(python -c "import yaml; print(yaml.safe_load(open('/app/config/build.yaml'))['embedding']['cache_dir'])") \
    && python /app/prefetch_model.py \
    && useradd --create-home --shell /usr/sbin/nologin --uid 10001 appuser \
    && chown -R appuser:appuser /app "${CACHE_DIR}"

# Verrouillage strict hors-ligne au runtime (Air-Gapped ready)
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HOME=/models \
    FASTEMBED_CACHE_PATH=/models \
    SENTENCE_TRANSFORMERS_HOME=/models

USER appuser

EXPOSE 8001

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3)"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
