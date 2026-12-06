# Image du serveur applicatif Python (FastAPI + Alembic + CLI conformité RGPD)
FROM python:3.12-slim

ARG BUILD_CONFIG_FILE=config/build/build.yaml

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    BUILD_CONFIG_PATH=/app/config/build.yaml \
    RUNTIME_CONFIG_PATH=/app/config/runtime.yaml \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /usr/local/bin/

WORKDIR /app

# Dépendances Python résolues et figées à la phase BUILD
COPY backend/pyproject.toml backend/uv.lock /app/
RUN uv sync --frozen --no-dev --no-install-project

# Configuration BUILD figée dans l'image (la config RUNTIME est montée en volume :ro)
RUN mkdir -p /app/config
COPY ${BUILD_CONFIG_FILE} /app/config/build.yaml

# Code applicatif, migrations et entrypoint
COPY backend/alembic.ini /app/alembic.ini
COPY backend/app /app/app
COPY deploy/docker/backend-entrypoint.sh /app/entrypoint.sh

# Optionnel : pilotes connecteurs lourds activés uniquement via build.yaml
RUN LDAP_ENABLED=$(/app/.venv/bin/python -c "import yaml; print(yaml.safe_load(open('/app/config/build.yaml'))['connectors_build']['enable_ldap_driver'])") \
    && if [ "${LDAP_ENABLED}" = "True" ]; then \
         uv pip install --python /app/.venv/bin/python ldap3; \
       fi \
    && chmod +x /app/entrypoint.sh \
    && useradd --create-home --shell /usr/sbin/nologin --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

ENV PATH="/app/.venv/bin:${PATH}"

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=3)"

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
