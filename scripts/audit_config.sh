#!/usr/bin/env bash
# ============================================================
# Script d'audit de configuration — vérifie build + runtime
# ============================================================
# Usage: ./scripts/audit_config.sh [chemin_config_runtime]
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"

RUNTIME_CONFIG="${1:-$REPO_ROOT/config/runtime/runtime.example.yaml}"
BUILD_CONFIG="$REPO_ROOT/config/build/build.example.yaml"

echo "=== Audit de configuration Expert Finder ==="
echo ""

# 1. Vérifier que les fichiers existent
for f in "$RUNTIME_CONFIG" "$BUILD_CONFIG"; do
    if [ ! -f "$f" ]; then
        echo "ERREUR: Fichier introuvable: $f"
        exit 1
    fi
    echo "OK: $f existe"
done

# 2. Valider le schéma JSON du runtime avec python
python3 -c "
import json, yaml, sys
from jsonschema import validate

with open('$RUNTIME_CONFIG') as f:
    runtime = yaml.safe_load(f)
with open('$REPO_ROOT/config/runtime/runtime.schema.json') as f:
    schema = json.load(f)

try:
    validate(instance=runtime, schema=schema)
    print('OK: Configuration runtime valide selon le schéma')
except Exception as e:
    print(f'ERREUR: Configuration runtime invalide: {e}')
    sys.exit(1)
"

# 3. Valider le schéma JSON du build
python3 -c "
import json, yaml, sys
from jsonschema import validate

with open('$BUILD_CONFIG') as f:
    build = yaml.safe_load(f)
with open('$REPO_ROOT/config/build/build.schema.json') as f:
    schema = json.load(f)

try:
    validate(instance=build, schema=schema)
    print('OK: Configuration build valide selon le schéma')
except Exception as e:
    print(f'ERREUR: Configuration build invalide: {e}')
    sys.exit(1)
"

# 4. Vérifier qu'aucun secret n'est en clair dans les configs
echo ""
echo "--- Scan des secrets potentiels ---"
if grep -riE '(password|secret|token|api_key)\s*[:=]\s*[^$\{]' "$RUNTIME_CONFIG" "$BUILD_CONFIG" 2>/dev/null; then
    echo "ATTENTION: Secrets potentiels détectés en clair dans les configs!"
    exit 1
else
    echo "OK: Aucun secret en clair détecté"
fi

echo ""
echo "=== Audit terminé avec succès ==="
