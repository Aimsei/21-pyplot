"""Pré-télécharge et vérifie le modèle d'embedding exclusivement lors du `docker build`."""

from __future__ import annotations

import os
from pathlib import Path

from providers import build_provider


def main() -> None:
    cfg_path = Path(os.environ.get("BUILD_CONFIG_PATH", "/app/config/build.yaml"))
    provider = build_provider(cfg_path, allow_download=True)
    sample = provider.embed(["Vérification de la dimension du modèle embarqué."], "passage")
    print(
        f"Modèle prêt dans l'image : provider={provider.provider_name} "
        f"model={provider.model_name} dim={len(sample[0])}"
    )


if __name__ == "__main__":
    main()
