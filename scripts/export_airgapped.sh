#!/usr/bin/env bash
# Construit les 4 images avec un fichier build.yaml donné puis les exporte
# dans une archive autonome prête pour un transfert en environnement Air-Gapped.
set -euo pipefail

BUILD_CONFIG_FILE="${1:-config/build/build.prod.yaml}"
APP_VERSION="${2:-0.1.0}"
OUTPUT_TAR="${3:-relations-platform-${APP_VERSION}-airgapped.tar.gz}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ ! -f "${REPO_ROOT}/${BUILD_CONFIG_FILE}" ]]; then
  echo "Erreur : fichier build introuvable : ${BUILD_CONFIG_FILE}" >&2
  exit 1
fi

echo "==> Build des images avec ${BUILD_CONFIG_FILE} (version ${APP_VERSION})..."
BUILD_CONFIG_FILE="${BUILD_CONFIG_FILE}" APP_VERSION="${APP_VERSION}" \
  docker compose \
  -f "${REPO_ROOT}/deploy/compose/docker-compose.base.yml" \
  build

IMAGES=(
  "relations-platform-db:${APP_VERSION}"
  "relations-platform-embeddings:${APP_VERSION}"
  "relations-platform-backend:${APP_VERSION}"
  "relations-platform-frontend:${APP_VERSION}"
)

echo "==> Export vers ${OUTPUT_TAR}..."
docker save "${IMAGES[@]}" | gzip -c > "${OUTPUT_TAR}"

sha256sum "${OUTPUT_TAR}" > "${OUTPUT_TAR}.sha256"
echo "==> Terminé : ${OUTPUT_TAR} (empreinte dans ${OUTPUT_TAR}.sha256)"
echo "Sur le serveur Air-Gapped :"
echo "  sha256sum -c ${OUTPUT_TAR}.sha256"
echo "  gunzip -c ${OUTPUT_TAR} | docker load"
echo "  RUNTIME_CONFIG_FILE=/chemin/runtime.yaml docker compose -f deploy/compose/docker-compose.base.yml -f deploy/compose/docker-compose.prod.yml -f deploy/compose/docker-compose.airgapped.yml up -d --no-build"
