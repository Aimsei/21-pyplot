#!/usr/bin/env bash
# ============================================================
# Script d'audit de configuration Apix — vérifie build + runtime
# ============================================================
# Usage: ./scripts/audit_config.sh [chemin_config_runtime] [chemin_config_build]
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"

RUNTIME_CONFIG="${1:-$REPO_ROOT/config/runtime/runtime.example.yaml}"
BUILD_CONFIG="${2:-$REPO_ROOT/config/build/build.example.yaml}"

echo "=== Audit de configuration Apix ==="
echo "Build   : $BUILD_CONFIG"
echo "Runtime : $RUNTIME_CONFIG"
echo ""

# 1. Vérifier que les fichiers existent
for f in "$RUNTIME_CONFIG" "$BUILD_CONFIG"; do
    if [ ! -f "$f" ]; then
        echo "ERREUR: Fichier introuvable: $f" >&2
        exit 1
    fi
    echo "OK: $f existe"
done

# Sélectionner l'interpréteur Python du backend
if [ -x "$REPO_ROOT/backend/.venv/bin/python" ]; then
    PYTHON_CMD=("$REPO_ROOT/backend/.venv/bin/python")
elif command -v uv >/dev/null 2>&1; then
    PYTHON_CMD=(uv run --directory "$REPO_ROOT/backend" python)
else
    echo "ERREUR: Environnement backend introuvable (exécutez 'make install-backend')." >&2
    exit 1
fi

# 2. Valider strictement build.yaml et runtime.yaml via Pydantic v2
echo ""
echo "--- Validation Pydantic v2 (build + runtime) ---"
"${PYTHON_CMD[@]}" "$REPO_ROOT/scripts/validate_config.py" \
    --build "$BUILD_CONFIG" \
    --runtime "$RUNTIME_CONFIG"

# 3. Garde-fou bloquant : refuser auth.mode == dev_local en profil prod / airgapped
echo ""
echo "--- Vérification de cohérence sécurité (profil vs authentification) ---"
"${PYTHON_CMD[@]}" - "$BUILD_CONFIG" "$RUNTIME_CONFIG" <<'PY'
import sys
from pathlib import Path
import yaml

build_path, runtime_path = Path(sys.argv[1]), Path(sys.argv[2])
build_data = yaml.safe_load(build_path.read_text(encoding="utf-8"))
runtime_data = yaml.safe_load(runtime_path.read_text(encoding="utf-8"))

profile = build_data.get("app", {}).get("environment_profile")
auth_mode = runtime_data.get("auth", {}).get("mode")
offline = build_data.get("embedding", {}).get("offline_at_runtime", True)

if profile in ("prod", "airgapped") and auth_mode == "dev_local":
    print(
        f"ERREUR BLOQUANTE: auth.mode='dev_local' est interdit pour le profil "
        f"environment_profile='{profile}' (utilisez auth.mode='oidc').",
        file=sys.stderr,
    )
    sys.exit(1)

if profile == "airgapped" and not offline:
    print(
        "ERREUR BLOQUANTE: embedding.offline_at_runtime doit être true en profil 'airgapped'.",
        file=sys.stderr,
    )
    sys.exit(1)

print(f"OK: Cohérence sécurité validée (profile={profile}, auth.mode={auth_mode})")
PY

# 4. Vérifier qu'aucun secret n'est codé en clair dans les configs (hors commentaires et null)
echo ""
echo "--- Scan des secrets potentiels ---"
if grep -rniE '^[[:space:]]*[^#]*\b(password|client_secret|secret_key|private_key|api_key|access_token)\b[[:space:]]*:[[:space:]]*[^[:space:]#]' \
    "$RUNTIME_CONFIG" "$BUILD_CONFIG" | grep -viE ':[[:space:]]*(null|~|""|'\'''\'')[[:space:]]*(#.*)?$' ; then
    echo "ERREUR BLOQUANTE: Secrets potentiels détectés en clair dans les configs!" >&2
    exit 1
else
    echo "OK: Aucun secret en clair détecté"
fi

echo ""
echo "=== Audit terminé avec succès ==="
