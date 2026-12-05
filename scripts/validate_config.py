#!/usr/bin/env python3
"""Audit hors-ligne des fichiers de configuration Build et Runtime contre Pydantic."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config_build import BuildConfig, load_build_config  # noqa: E402
from app.core.config_runtime import RuntimeConfig, load_runtime_config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Valide build.yaml et runtime.yaml.")
    parser.add_argument("--build", type=Path, help="Chemin vers build.yaml")
    parser.add_argument("--runtime", type=Path, help="Chemin vers runtime.yaml")
    parser.add_argument(
        "--export-schemas",
        action="store_true",
        help="Regénère config/build/build.schema.json et config/runtime/runtime.schema.json",
    )
    args = parser.parse_args()

    if args.export_schemas:
        build_schema = ROOT / "config" / "build" / "build.schema.json"
        runtime_schema = ROOT / "config" / "runtime" / "runtime.schema.json"
        build_schema.write_text(
            json.dumps(BuildConfig.model_json_schema(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        runtime_schema.write_text(
            json.dumps(RuntimeConfig.model_json_schema(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"OK: schémas exportés vers {build_schema} et {runtime_schema}")

    if args.build:
        cfg = load_build_config(args.build)
        print(
            f"OK build config ({args.build}): app={cfg.app.name}@{cfg.app.version} "
            f"provider={cfg.embedding.provider} model={cfg.embedding.model_name} "
            f"dim={cfg.embedding.dimension}"
        )

    if args.runtime:
        rcfg = load_runtime_config(args.runtime)
        print(
            f"OK runtime config ({args.runtime}): org={rcfg.organization.name!r} "
            f"auth={rcfg.auth.mode} validation_manager={rcfg.initiatives.manager_validation_required} "
            f"ttl_rgpd={rcfg.compliance.solicitation_nominative_ttl_days}j"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
