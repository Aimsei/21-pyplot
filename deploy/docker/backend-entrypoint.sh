#!/bin/sh
# Point d'entrée conteneur backend :
# - En dev local (AUTO_MIGRATE=true dans docker-compose.dev.yml), applique automatiquement
#   les migrations Alembic au démarrage pour éviter les erreurs sur un volume pgdata existant.
# - Optionnellement (AUTO_SEED_IF_EMPTY=true en dev local), initialise le jeu de démo si la
#   table `users` est vide.
# - En production / Air-Gapped, ces deux variables restent à `false` par défaut afin de
#   garantir des migrations explicites et maîtrisées avant bascule.
set -eu

if [ "${AUTO_MIGRATE:-false}" = "true" ]; then
  echo "[entrypoint] AUTO_MIGRATE=true : exécution de 'alembic upgrade head'..."
  alembic upgrade head
fi

if [ "${AUTO_SEED_IF_EMPTY:-false}" = "true" ]; then
  USER_COUNT="$(
    python - <<'PY'
import asyncio
import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

async def main() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    try:
        async with engine.connect() as conn:
            count = await conn.scalar(text("SELECT count(*) FROM users"))
            print(int(count or 0))
    finally:
        await engine.dispose()

asyncio.run(main())
PY
  )"
  if [ "${USER_COUNT}" = "0" ]; then
    echo "[entrypoint] Base vide détectée (0 utilisateur) : exécution du seed de démonstration..."
    python -m app.cli seed
  fi
fi

exec "$@"
