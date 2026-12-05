#!/usr/bin/env bash
# ============================================================
# Script d'export Air-Gapped — construit et exporte les images
# ============================================================
# Usage: ./scripts/export_airgapped.sh [version]
# ============================================================
# Construit les 4 images Docker, les scanne, et les exporte
# dans une archive .tar prête à transférer sur réseau déconnecté.
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
VERSION="${1:-latest}"
OUTPUT_DIR="$REPO_ROOT/dist"
ARCHIVE_NAME="expert-finder-airgapped-${VERSION}.tar"

mkdir -p "$OUTPUT_DIR"

echo "=== Export Air-Gapped v${VERSION} ==="
echo ""

# 1. Build des 4 images
echo "--- Build des images ---"
docker build -f "$REPO_ROOT/deploy/docker/Dockerfile.db" -t "expert-finder/db:${VERSION}" "$REPO_ROOT"
docker build -f "$REPO_ROOT/deploy/docker/Dockerfile.embeddings" -t "expert-finder/embeddings:${VERSION}" "$REPO_ROOT"
docker build -f "$REPO_ROOT/deploy/docker/Dockerfile.backend" -t "expert-finder/backend:${VERSION}" "$REPO_ROOT"
docker build -f "$REPO_ROOT/deploy/docker/Dockerfile.frontend" -t "expert-finder/frontend:${VERSION}" "$REPO_ROOT"

echo "OK: Images buildées"

# 2. Scan de vulnérabilités (si trivy disponible)
echo ""
echo "--- Scan de vulnérabilités ---"
if command -v trivy &> /dev/null; then
    for img in db embeddings backend frontend; do
        echo "Scan: expert-finder/${img}:${VERSION}"
        trivy image --severity HIGH,CRITICAL "expert-finder/${img}:${VERSION}" || true
    done
else
    echo "ATTENTION: trivy non installé, scan ignoré"
fi

# 3. Export en archive tar
echo ""
echo "--- Export de l'archive ---"
docker save \
    "expert-finder/db:${VERSION}" \
    "expert-finder/embeddings:${VERSION}" \
    "expert-finder/backend:${VERSION}" \
    "expert-finder/frontend:${VERSION}" \
    -o "$OUTPUT_DIR/$ARCHIVE_NAME"

SIZE=$(du -h "$OUTPUT_DIR/$ARCHIVE_NAME" | cut -f1)
echo "OK: Archive créée: $OUTPUT_DIR/$ARCHIVE_NAME ($SIZE)"

echo ""
echo "=== Transfert air-gapped ==="
echo "1. Transférer $ARCHIVE_NAME sur le serveur client (réseau déconnecté)"
echo "2. Sur le serveur: docker load -i $ARCHIVE_NAME"
echo "3. Copier la config runtime dans /opt/expert-finder/config/"
echo "4. docker compose -f deploy/compose/docker-compose.airgapped.yml up -d"
