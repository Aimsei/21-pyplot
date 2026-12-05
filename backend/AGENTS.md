# Backend
- Commandes : `uv run pytest`, `uv run ruff check .`, `uv run mypy app`
- Nouvelle migration : `uv run alembic revision --autogenerate -m "..."`
- Une table touchant le vectoriel doit préciser sa colonne d'embedding
(`public_embedding` ou `private_embedding`) ; jamais les deux dans une même
requête.
- Toute nouvelle route API vit dans `app/api/` et ne contient que la validation
d'entrée et l'appel à un module ; le test d'ACL correspondant est obligatoire.